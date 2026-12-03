"""Generates feature tests, regression test mappings, and baseline/post-patch verification."""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

from app.analyzer.repository_analyzer import RepositoryAnalysis
from app.analyzer.test_analyzer import TestAnalyzer
from app.generator.task_generator import TaskSpec
from app.generator.task_quality import TaskQualityChecker
from app.llm.client import LLMClient
from app.llm.prompts import SYSTEM_ARCHITECT, test_generation_prompt


@dataclass
class GeneratedTests:
    """Generated feature tests, regression test paths, and F2P/P2P metadata."""

    task_id: str
    feature_test_filename: str
    feature_test_code: str
    fail_to_pass: list[str] = field(default_factory=list)
    pass_to_pass: list[str] = field(default_factory=list)
    baseline_feature_failed: bool = False
    baseline_regression_passed: bool = False
    baseline_feature_summary: str = ""
    baseline_regression_summary: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def read_relevant_sources(repo_path: Path, target_modules: list[str], max_lines: int = 350) -> str:
    """Read bounded excerpts of target modules to keep memory and prompt size small."""
    chunks: list[str] = []
    for rel in target_modules:
        path = (repo_path / rel).resolve()
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        excerpt = "\n".join(lines[:max_lines])
        chunks.append(f"=== {rel} (first {min(len(lines), max_lines)}/{len(lines)} lines) ===\n{excerpt}")
    return "\n\n".join(chunks)


def run_pytest_in_worktree(
    worktree_path: Path,
    python_exe: Path,
    test_targets: list[str],
) -> subprocess.CompletedProcess[str]:
    """Run pytest against a worktree using its src/ directory on PYTHONPATH."""
    env = os.environ.copy()
    src_dir = str((worktree_path / "src").resolve())
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{existing_pp}" if existing_pp else src_dir

    return subprocess.run(
        [str(python_exe), "-m", "pytest", "-q", *test_targets],
        cwd=str(worktree_path),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )


class TestGenerator:
    """Generates and validates feature + regression tests for each TaskSpec."""

    def __init__(self, llm_client: LLMClient) -> None:
        self.llm = llm_client

    def generate(
        self,
        spec: TaskSpec,
        analysis: RepositoryAnalysis,
        repo_path: Path,
    ) -> GeneratedTests:
        relevant_code = read_relevant_sources(repo_path, spec.target_modules)
        payload = self.llm.complete_json(
            stage=f"test_gen_{spec.task_id}",
            system_prompt=SYSTEM_ARCHITECT,
            user_prompt=test_generation_prompt(json.dumps(spec.to_dict(), indent=2), relevant_code),
            required_keys=("test_code",),
        )

        test_code = str(payload["test_code"])
        quality = TaskQualityChecker.check_test_syntax(test_code)
        if not quality.passed:
            raise RuntimeError(f"Generated tests for {spec.task_id} failed syntax check: {quality.issues}")

        test_names = [str(n) for n in payload.get("test_names", [])]
        fail_to_pass = [f"tests/test_feature.py::{name}" for name in test_names] or ["tests/test_feature.py"]
        pass_to_pass = TestAnalyzer.find_relevant_test_files(
            analysis.test_files, spec.target_modules, limit=5
        )

        return GeneratedTests(
            task_id=spec.task_id,
            feature_test_filename="test_feature.py",
            feature_test_code=test_code,
            fail_to_pass=fail_to_pass,
            pass_to_pass=pass_to_pass,
        )

    @staticmethod
    def verify_on_baseline(
        worktree_path: Path,
        python_exe: Path,
        generated: GeneratedTests,
    ) -> None:
        """Verify feature tests fail on baseline and regression tests pass."""
        feature_path = worktree_path / "tests" / generated.feature_test_filename
        feature_path.write_text(generated.feature_test_code, encoding="utf-8")

        feat_proc = run_pytest_in_worktree(
            worktree_path, python_exe, [f"tests/{generated.feature_test_filename}"]
        )
        generated.baseline_feature_failed = feat_proc.returncode != 0
        generated.baseline_feature_summary = (
            feat_proc.stdout.strip().splitlines()[-1] if feat_proc.stdout.strip() else ""
        )
        if not generated.baseline_feature_failed:
            raise RuntimeError(
                f"Feature tests for {generated.task_id} unexpectedly passed on unmodified baseline!"
            )

        if generated.pass_to_pass:
            reg_proc = run_pytest_in_worktree(worktree_path, python_exe, generated.pass_to_pass)
            generated.baseline_regression_passed = reg_proc.returncode == 0
            generated.baseline_regression_summary = (
                reg_proc.stdout.strip().splitlines()[-1] if reg_proc.stdout.strip() else ""
            )
            if not generated.baseline_regression_passed:
                raise RuntimeError(
                    f"Baseline regression tests failed for {generated.task_id}: {reg_proc.stdout}\n{reg_proc.stderr}"
                )
        else:
            generated.baseline_regression_passed = True
            generated.baseline_regression_summary = "no regression files selected"
