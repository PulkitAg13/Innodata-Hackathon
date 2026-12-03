"""Generates reference implementations in isolated Git worktrees and produces verified patches."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from app.generator.task_generator import TaskSpec
from app.generator.test_generator import (
    GeneratedTests,
    read_relevant_sources,
    run_pytest_in_worktree,
)
from app.git.patch_manager import PatchManager
from app.git.repository import GitRepository
from app.llm.client import LLMClient
from app.llm.prompts import SYSTEM_ARCHITECT, solution_generation_prompt


@dataclass
class GeneratedSolution:
    """Reference solution patch and verification status."""

    task_id: str
    summary: str
    patch_text: str
    modified_files: list[str]
    feature_tests_passed: bool = False
    regression_tests_passed: bool = False
    patch_applies_cleanly: bool = False
    solution_feature_summary: str = ""
    solution_regression_summary: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class SolutionGenerator:
    """Generates, applies, tests, and diffs reference solutions in isolated worktrees."""

    def __init__(self, llm_client: LLMClient, git_repo: GitRepository) -> None:
        self.llm = llm_client
        self.git = git_repo

    def generate(
        self,
        spec: TaskSpec,
        tests: GeneratedTests,
        base_commit: str,
        worktree_root: Path,
        python_exe: Path | None = None,
        previous_error: str = "",
    ) -> GeneratedSolution:
        """Generate reference implementation, test in isolated worktree, and verify patch."""
        relevant_code = read_relevant_sources(self.git.repo_path, spec.target_modules, max_lines=4000)
        payload = self.llm.complete_json(
            stage=f"solution_gen_{spec.task_id}",
            system_prompt=SYSTEM_ARCHITECT,
            user_prompt=solution_generation_prompt(
                json.dumps(spec.to_dict(), indent=2),
                tests.feature_test_code,
                relevant_code,
                previous_error=previous_error,
            ),
        )

        edits = payload.get("edits", []) if isinstance(payload, dict) else []
        files = payload.get("new_files", []) or payload.get("files", [])
        if not edits and not files:
            raise RuntimeError(f"LLM returned neither 'edits' nor 'files' for {spec.task_id}.")

        wt_dir = worktree_root / f"wt_{spec.task_id}"
        modified_paths: list[str] = []

        with self.git.isolated_worktree(wt_dir, base_commit) as wt:
            for edit_obj in edits:
                rel_path = str(edit_obj["path"]).lstrip("/\\")
                target = (wt / rel_path).resolve()
                if not str(target).startswith(str(wt.resolve())) or not target.is_file():
                    raise RuntimeError(f"Invalid edit target path: {rel_path}")
                text = target.read_text(encoding="utf-8", errors="replace")
                old_text = str(edit_obj["old_text"])
                new_text = str(edit_obj["new_text"])
                if old_text not in text:
                    raise RuntimeError(
                        f"Edit old_text not found verbatim in {rel_path} for {spec.task_id}."
                    )
                target.write_text(text.replace(old_text, new_text, 1), encoding="utf-8")
                if rel_path not in modified_paths:
                    modified_paths.append(rel_path)

            for file_obj in files:
                rel_path = str(file_obj["path"]).lstrip("/\\")
                target = (wt / rel_path).resolve()
                if not str(target).startswith(str(wt.resolve())):
                    raise RuntimeError(f"Unsafe path returned by LLM: {rel_path}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(str(file_obj["content"]), encoding="utf-8")
                if rel_path not in modified_paths:
                    modified_paths.append(rel_path)

            patch_text = PatchManager.generate_diff(wt)
            if not patch_text.strip():
                raise RuntimeError(f"Reference solution for {spec.task_id} produced an empty diff.")

            feature_passed = False
            reg_passed = False
            sol_feat_summary = ""
            sol_reg_summary = ""
            if python_exe is not None:
                feat_file = wt / "tests" / tests.feature_test_filename
                feat_file.write_text(tests.feature_test_code, encoding="utf-8")

                feat_proc = run_pytest_in_worktree(
                    wt, python_exe, [f"tests/{tests.feature_test_filename}"]
                )
                feature_passed = feat_proc.returncode == 0
                sol_feat_summary = (
                    feat_proc.stdout.strip().splitlines()[-1] if feat_proc.stdout.strip() else ""
                )
                if not feature_passed:
                    raise RuntimeError(
                        f"Feature tests failed after applying reference solution for {spec.task_id}:\n"
                        f"{feat_proc.stdout}\n{feat_proc.stderr}"
                    )

                if tests.pass_to_pass:
                    reg_proc = run_pytest_in_worktree(wt, python_exe, tests.pass_to_pass)
                    reg_passed = reg_proc.returncode == 0
                    sol_reg_summary = (
                        reg_proc.stdout.strip().splitlines()[-1] if reg_proc.stdout.strip() else ""
                    )
                    if not reg_passed:
                        raise RuntimeError(
                            f"Regression tests failed after applying reference solution for {spec.task_id}:\n"
                            f"{reg_proc.stdout}\n{reg_proc.stderr}"
                        )
                else:
                    reg_passed = True

        # Verify patch applies cleanly to a fresh baseline worktree
        check_wt_dir = worktree_root / f"wt_check_{spec.task_id}"
        with self.git.isolated_worktree(check_wt_dir, base_commit) as check_wt:
            PatchManager.apply_patch(check_wt, patch_text, check_only=True)
            applies_cleanly = True

        return GeneratedSolution(
            task_id=spec.task_id,
            summary=str(payload.get("summary", "")),
            patch_text=patch_text,
            modified_files=modified_paths,
            feature_tests_passed=feature_passed,
            regression_tests_passed=reg_passed,
            patch_applies_cleanly=applies_cleanly,
            solution_feature_summary=sol_feat_summary,
            solution_regression_summary=sol_reg_summary,
        )
