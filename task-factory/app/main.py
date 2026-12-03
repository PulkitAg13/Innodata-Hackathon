"""Main pipeline orchestrator and CLI for the Coding Task Factory."""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from pathlib import Path

from app.analyzer.feature_discovery import FeatureCandidate, FeatureDiscoveryEngine
from app.analyzer.repository_analyzer import RepositoryAnalysis, RepositoryAnalyzer
from app.config import DEFAULT_BASE_COMMIT, FactoryConfig
from app.generator.instruction_generator import InstructionGenerator
from app.generator.solution_generator import GeneratedSolution, SolutionGenerator
from app.generator.task_generator import TaskGenerator, TaskSpec
from app.generator.task_quality import TaskQualityChecker
from app.generator.test_generator import GeneratedTests, TestGenerator
from app.git.repository import GitRepository
from app.harbor.harbor_adapter import HarborAdapter
from app.harbor.package_builder import HarborPackageBuilder
from app.harbor.validator import HarborValidator, TaskValidationResult
from app.llm.client import LLMClient
from app.reporting.metrics import PipelineMetrics
from app.reporting.report_generator import ReportGenerator

logger = logging.getLogger("task_factory")


def _configure_logging(logs_dir: Path) -> None:
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "task_factory.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file, encoding="utf-8"),
        ],
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="task-factory",
        description="Automated AI Coding Task Factory targeting Click + Harbor 0.25.x",
    )
    parser.add_argument(
        "--repository",
        type=Path,
        default=None,
        help="Path to the target Git repository (default: ../upstream/click)",
    )
    parser.add_argument(
        "--num-tasks",
        type=int,
        default=5,
        help="Number of distinct coding tasks to generate (default: 5)",
    )
    parser.add_argument(
        "--base-commit",
        type=str,
        default=DEFAULT_BASE_COMMIT,
        help=f"Mandatory baseline commit SHA (default: {DEFAULT_BASE_COMMIT})",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory for generated task packages and artifacts",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Verify repository, run static analysis, and check config without calling LLM or Docker",
    )
    parser.add_argument("--analyze-only", action="store_true", help="Run repository analysis only")
    parser.add_argument("--generate-only", action="store_true", help="Generate specs, tests, and solutions without packaging")
    parser.add_argument("--package-only", action="store_true", help="Package previously generated tasks for Harbor")
    parser.add_argument("--validate", action="store_true", help="Run Harbor lint + NOP/Oracle validation on packaged tasks")
    parser.add_argument("--resume", action="store_true", help="Reuse cached intermediate artifacts in output-dir")
    return parser


def run_pipeline(args: argparse.Namespace) -> int:
    cfg = FactoryConfig.from_env(
        repository_path=args.repository,
        base_commit=args.base_commit,
        num_tasks=args.num_tasks,
        output_dir=args.output_dir,
        dry_run=args.dry_run,
    )
    cfg.ensure_directories()
    _configure_logging(cfg.logs_dir)

    start_time = time.perf_counter()
    metrics = PipelineMetrics(
        repo_url=cfg.repository_url,
        base_commit=cfg.base_commit,
        num_tasks_requested=cfg.num_tasks,
    )

    artifacts_dir = cfg.output_dir / "artifacts"
    packages_dir = cfg.output_dir / "tasks"
    worktrees_dir = cfg.output_dir / "worktrees"
    validation_runs_dir = cfg.output_dir / "validation_runs"
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    packages_dir.mkdir(parents=True, exist_ok=True)

    # Stage 1: Repository Analysis (always verifies baseline SHA)
    t0 = time.perf_counter()
    analyzer = RepositoryAnalyzer(cfg.repository_path, expected_commit=cfg.base_commit)
    analysis_path = artifacts_dir / "repository_analysis.json"
    analysis: RepositoryAnalysis = analyzer.analyze()
    analysis.save(analysis_path)
    metrics.stage_timings["analysis"] = round(time.perf_counter() - t0, 3)
    logger.info(
        "Analyzed %s (%s): %d modules, %d test files",
        analysis.repo_name,
        analysis.commit_sha[:12],
        len(analysis.modules),
        len(analysis.test_files),
    )

    if args.analyze_only or args.dry_run:
        logger.info("Dry-run / analyze-only complete. Analysis saved to %s", analysis_path)
        if not cfg.llm.is_configured:
            logger.warning(
                "LLM credentials not configured (%s). Set them in task-factory/.env before full generation.",
                ", ".join(cfg.llm.missing_fields()),
            )
        metrics.total_duration_sec = round(time.perf_counter() - start_time, 3)
        ReportGenerator.write_reports(
            reports_dir=cfg.reports_dir,
            metrics=metrics,
            tasks_summary=[],
            validations=[],
        )
        return 0

    llm_client = LLMClient(cfg.llm)
    git_repo = GitRepository(cfg.repository_path)
    package_builder = HarborPackageBuilder()

    specs: list[TaskSpec] = []
    tests_map: dict[str, GeneratedTests] = {}
    solutions_map: dict[str, GeneratedSolution] = {}

    if not args.package_only and not (args.validate and not args.generate_only and (packages_dir / "task_001").is_dir()):
        # Ensure LLM is configured before running generation stages
        llm_client.ensure_ready()

        # Stage 2: Feature Discovery
        t0 = time.perf_counter()
        candidates_path = artifacts_dir / "feature_candidates.json"
        discovery_path = artifacts_dir / "selected_features.json"
        if args.resume and discovery_path.is_file():
            raw = json.loads(discovery_path.read_text(encoding="utf-8"))
            pool = [FeatureCandidate(**item) for item in raw]
        else:
            discovery = FeatureDiscoveryEngine(llm_client)
            discovery.discover(analysis, num_tasks=cfg.num_tasks)
            candidates_path.write_text(
                json.dumps([c.to_dict() for c in discovery.last_all_candidates], indent=2),
                encoding="utf-8",
            )
            pool = discovery.last_ranked_pool
        metrics.stage_timings["feature_discovery"] = round(time.perf_counter() - t0, 3)

        # Stage 3-5: Task Spec, Tests, and Reference Solution (sequential for 3.81 GB RAM)
        task_gen = TaskGenerator(llm_client)
        test_gen = TestGenerator(llm_client)
        sol_gen = SolutionGenerator(llm_client, git_repo)

        # Load any already-verified tasks when --resume is set
        selected_candidates: list[FeatureCandidate] = []
        if args.resume:
            for idx in range(1, cfg.num_tasks + 1):
                tid = f"task_{idx:03d}"
                sp = artifacts_dir / f"{tid}_spec.json"
                tp = artifacts_dir / f"{tid}_tests.json"
                solp = artifacts_dir / f"{tid}_solution.json"
                if sp.is_file() and tp.is_file() and solp.is_file():
                    specs.append(TaskSpec(**json.loads(sp.read_text(encoding="utf-8"))))
                    tests_map[tid] = GeneratedTests(**json.loads(tp.read_text(encoding="utf-8")))
                    solutions_map[tid] = GeneratedSolution(**json.loads(solp.read_text(encoding="utf-8")))

        existing_titles = {s.title.lower() for s in specs}
        pool_idx = 0
        while len(specs) < cfg.num_tasks and pool_idx < len(pool):
            cand = pool[pool_idx]
            pool_idx += 1
            if cand.title.lower() in existing_titles:
                continue
            idx = len(specs) + 1
            task_id = f"task_{idx:03d}"
            spec_path = artifacts_dir / f"{task_id}_spec.json"
            tests_path = artifacts_dir / f"{task_id}_tests.json"
            sol_path = artifacts_dir / f"{task_id}_solution.json"

            try:
                spec = task_gen.generate_task(cand, analysis, idx)
                spec_q = TaskQualityChecker.check_spec(spec)
                if not spec_q.passed:
                    raise RuntimeError(f"{task_id} spec failed quality check: {spec_q.issues}")

                instr = InstructionGenerator.render(spec, cfg.repository_url, cfg.base_commit)
                instr_q = TaskQualityChecker.check_instruction(instr)
                if not instr_q.passed:
                    raise RuntimeError(f"{task_id} instruction failed quality check: {instr_q.issues}")

                gen_tests = test_gen.generate(spec, analysis, cfg.repository_path)
                if cfg.click_python is not None:
                    with git_repo.isolated_worktree(worktrees_dir / f"base_{task_id}", cfg.base_commit) as wt:
                        test_gen.verify_on_baseline(wt, cfg.click_python, gen_tests)

                # Retry solution generation up to 3 times with error feedback
                last_sol_err = ""
                gen_sol = None
                for attempt in range(1, 4):
                    try:
                        gen_sol = sol_gen.generate(
                            spec,
                            gen_tests,
                            cfg.base_commit,
                            worktrees_dir,
                            python_exe=cfg.click_python,
                            previous_error=last_sol_err,
                        )
                        break
                    except Exception as exc:
                        last_sol_err = str(exc)
                        logger.warning("Solution attempt %d/3 failed for %s: %s", attempt, task_id, exc)
                if gen_sol is None:
                    raise RuntimeError(f"Solution failed after retries: {last_sol_err}")
            except Exception as exc:
                logger.warning("Rejecting candidate '%s': %s", cand.title, exc)
                continue

            spec_path.write_text(json.dumps(spec.to_dict(), indent=2), encoding="utf-8")
            tests_path.write_text(json.dumps(gen_tests.to_dict(), indent=2), encoding="utf-8")
            sol_path.write_text(json.dumps(gen_sol.to_dict(), indent=2), encoding="utf-8")

            selected_candidates.append(cand)
            existing_titles.add(spec.title.lower())
            specs.append(spec)
            tests_map[task_id] = gen_tests
            solutions_map[task_id] = gen_sol

        if len(specs) < cfg.num_tasks:
            raise RuntimeError(
                f"Only {len(specs)}/{cfg.num_tasks} tasks passed all verification checks."
            )
        discovery_path.write_text(
            json.dumps([c.to_dict() for c in selected_candidates], indent=2),
            encoding="utf-8",
        )
        metrics.num_tasks_generated = len(specs)
    else:
        # Load cached artifacts for --package-only or --validate
        for spec_file in sorted(artifacts_dir.glob("task_*_spec.json")):
            spec = TaskSpec(**json.loads(spec_file.read_text(encoding="utf-8")))
            tid = spec.task_id
            tests_file = artifacts_dir / f"{tid}_tests.json"
            sol_file = artifacts_dir / f"{tid}_solution.json"
            if tests_file.is_file() and sol_file.is_file():
                specs.append(spec)
                tests_map[tid] = GeneratedTests(**json.loads(tests_file.read_text(encoding="utf-8")))
                solutions_map[tid] = GeneratedSolution(**json.loads(sol_file.read_text(encoding="utf-8")))

    # Stage 6: Harbor Package Building
    packaged_dirs: list[Path] = []
    if not args.generate_only:
        for spec in specs:
            pkg_dir = package_builder.build(
                output_root=packages_dir,
                spec=spec,
                tests=tests_map[spec.task_id],
                solution=solutions_map[spec.task_id],
                repo_url=cfg.repository_url,
                base_commit=cfg.base_commit,
                license_name=cfg.license_name,
            )
            packaged_dirs.append(pkg_dir)
        metrics.num_tasks_packaged = len(packaged_dirs)

    # Stage 7: Harbor Validation (if full run or --validate)
    validations: list[TaskValidationResult] = []
    if args.validate or (not args.generate_only and not args.package_only):
        adapter = HarborAdapter(cfg.harbor_bin)
        validator = HarborValidator(adapter)
        target_dirs = packaged_dirs or sorted(p for p in packages_dir.iterdir() if p.is_dir())
        for pkg_dir in target_dirs:
            val_res = validator.validate_task(pkg_dir, validation_runs_dir)
            validations.append(val_res)
        metrics.num_tasks_validated = sum(1 for v in validations if v.fully_validated)

    # Stage 8: Reporting
    metrics.llm_calls = llm_client.usage.calls
    metrics.prompt_tokens = llm_client.usage.prompt_tokens
    metrics.completion_tokens = llm_client.usage.completion_tokens
    metrics.estimated_cost_usd = llm_client.usage.estimated_cost_usd
    metrics.total_duration_sec = round(time.perf_counter() - start_time, 3)

    json_rep, md_rep = ReportGenerator.write_reports(
        reports_dir=cfg.reports_dir,
        metrics=metrics,
        tasks_summary=[s.to_dict() for s in specs],
        validations=validations,
    )
    ReportGenerator.write_verification_reports(
        reports_dir=cfg.reports_dir,
        tests_map={k: v.to_dict() for k, v in tests_map.items()},
        solutions_map={k: v.to_dict() for k, v in solutions_map.items()},
    )
    logger.info("Reports written to %s and %s", json_rep, md_rep)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run_pipeline(args)
    except Exception as exc:
        logger.error("Pipeline failed: %s", exc)
        return 1
