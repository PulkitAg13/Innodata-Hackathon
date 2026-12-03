"""Generates JSON and Markdown reports for task generation and validation."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.harbor.validator import TaskValidationResult
from app.reporting.metrics import PipelineMetrics


class ReportGenerator:
    """Writes structured run reports and validation evidence."""

    @staticmethod
    def write_reports(
        *,
        reports_dir: Path,
        metrics: PipelineMetrics,
        tasks_summary: list[dict],
        validations: list[TaskValidationResult],
    ) -> tuple[Path, Path]:
        reports_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        payload = {
            "generated_at": timestamp,
            "metrics": metrics.to_dict(),
            "tasks": tasks_summary,
            "validations": [v.to_dict() for v in validations],
        }
        json_path = reports_dir / "pipeline_report.json"
        json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        lines = [
            "# Coding Task Factory — Pipeline & Validation Report",
            "",
            f"- **Generated At:** {timestamp}",
            f"- **Repository:** `{metrics.repo_url}`",
            f"- **Base Commit:** `{metrics.base_commit}`",
            f"- **Tasks Requested / Generated / Packaged / Validated:** "
            f"{metrics.num_tasks_requested} / {metrics.num_tasks_generated} / "
            f"{metrics.num_tasks_packaged} / {metrics.num_tasks_validated}",
            f"- **Total Duration:** {metrics.total_duration_sec:.2f}s",
            f"- **LLM Calls:** {metrics.llm_calls} "
            f"(tokens: {metrics.prompt_tokens} in / {metrics.completion_tokens} out, "
            f"est. cost: ${metrics.estimated_cost_usd:.4f})",
            "",
            "## Task Summary",
            "",
            "| Task ID | Title | Lint | NOP | Oracle |",
            "|---|---|---|---|---|",
        ]

        val_map = {v.task_id: v for v in validations}
        for t in tasks_summary:
            tid = t.get("task_id", "unknown")
            title = t.get("title", "")
            v = val_map.get(tid)
            if v:
                lint_str = "PASS" if v.lint_passed else "FAIL"
                nop_str = f"{v.nop_status} ({v.nop_reward})" if v.nop_reward is not None else v.nop_status
                oracle_str = (
                    f"{v.oracle_status} ({v.oracle_reward})"
                    if v.oracle_reward is not None
                    else v.oracle_status
                )
            else:
                lint_str = nop_str = oracle_str = "not_run"
            lines.append(f"| `{tid}` | {title} | {lint_str} | {nop_str} | {oracle_str} |")

        lines.append("")
        md_path = reports_dir / "task_generation_report.md"
        md_path.write_text("\n".join(lines), encoding="utf-8")

        task_gen_json = reports_dir / "task_generation_report.json"
        task_gen_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return task_gen_json, md_path

    @staticmethod
    def write_verification_reports(
        *,
        reports_dir: Path,
        tests_map: dict[str, dict],
        solutions_map: dict[str, dict],
    ) -> None:
        reports_dir.mkdir(parents=True, exist_ok=True)
        test_report = {
            tid: {
                "fail_to_pass_count": len(t.get("fail_to_pass", [])),
                "pass_to_pass_files": t.get("pass_to_pass", []),
                "baseline_feature_failed": t.get("baseline_feature_failed", False),
                "baseline_regression_passed": t.get("baseline_regression_passed", False),
                "baseline_feature_summary": t.get("baseline_feature_summary", ""),
                "baseline_regression_summary": t.get("baseline_regression_summary", ""),
            }
            for tid, t in sorted(tests_map.items())
        }
        (reports_dir / "test_verification_report.json").write_text(
            json.dumps(test_report, indent=2), encoding="utf-8"
        )

        patch_report = {
            tid: {
                "modified_files": s.get("modified_files", []),
                "patch_bytes": len(s.get("patch_text", "").encode("utf-8")),
                "patch_applies_cleanly": s.get("patch_applies_cleanly", False),
                "feature_tests_passed": s.get("feature_tests_passed", False),
                "regression_tests_passed": s.get("regression_tests_passed", False),
                "solution_feature_summary": s.get("solution_feature_summary", ""),
                "solution_regression_summary": s.get("solution_regression_summary", ""),
            }
            for tid, s in sorted(solutions_map.items())
        }
        (reports_dir / "patch_verification_report.json").write_text(
            json.dumps(patch_report, indent=2), encoding="utf-8"
        )
