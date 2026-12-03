"""NOP and Oracle validation runner for packaged Harbor tasks."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

from app.harbor.harbor_adapter import HarborAdapter


@dataclass
class TaskValidationResult:
    """Validation record for a single packaged task."""

    task_id: str
    task_dir: str
    lint_passed: bool = False
    lint_output: str = ""
    nop_status: str = "not_run"  # passed | failed | skipped_no_docker | error
    nop_reward: float | None = None
    nop_duration_sec: float = 0.0
    oracle_status: str = "not_run"  # passed | failed | skipped_no_docker | error
    oracle_reward: float | None = None
    oracle_duration_sec: float = 0.0
    errors: list[str] = field(default_factory=list)

    @property
    def fully_validated(self) -> bool:
        return (
            self.lint_passed
            and self.nop_status == "passed"
            and self.nop_reward == 0.0
            and self.oracle_status == "passed"
            and self.oracle_reward == 1.0
        )

    def to_dict(self) -> dict:
        data = asdict(self)
        data["fully_validated"] = self.fully_validated
        return data


class HarborValidator:
    """Validates Harbor packages with `harbor lint` and sequential NOP/Oracle runs."""

    def __init__(self, adapter: HarborAdapter) -> None:
        self.adapter = adapter

    def validate_task(self, task_dir: Path, runs_root: Path) -> TaskValidationResult:
        task_id = task_dir.name
        result = TaskValidationResult(task_id=task_id, task_dir=str(task_dir))

        if not self.adapter.is_harbor_available():
            result.errors.append("Harbor CLI is not available.")
            result.nop_status = "error"
            result.oracle_status = "error"
            return result

        lint_res = self.adapter.lint(task_dir)
        result.lint_passed = lint_res.returncode == 0
        result.lint_output = (lint_res.stdout + "\n" + lint_res.stderr).strip()
        if not result.lint_passed:
            result.errors.append(f"harbor lint failed (exit {lint_res.returncode})")

        if not self.adapter.is_docker_available():
            msg = "Docker is not installed or daemon is not running; NOP/Oracle execution skipped."
            result.nop_status = "skipped_no_docker"
            result.oracle_status = "skipped_no_docker"
            result.errors.append(msg)
            return result

        # Sequential NOP run (expected reward = 0.0)
        nop_out = runs_root / task_id / "nop"
        nop_res = self.adapter.run_agent(task_dir, "nop", nop_out)
        result.nop_duration_sec = nop_res.duration_sec
        result.nop_reward = self.adapter.extract_reward(nop_out)
        if nop_res.returncode == 0 and result.nop_reward == 0.0:
            result.nop_status = "passed"
        else:
            result.nop_status = "failed"
            result.errors.append(
                f"NOP validation failed (exit={nop_res.returncode}, reward={result.nop_reward})"
            )

        # Sequential Oracle run (expected reward = 1.0)
        oracle_out = runs_root / task_id / "oracle"
        oracle_res = self.adapter.run_agent(task_dir, "oracle", oracle_out)
        result.oracle_duration_sec = oracle_res.duration_sec
        result.oracle_reward = self.adapter.extract_reward(oracle_out)
        if oracle_res.returncode == 0 and result.oracle_reward == 1.0:
            result.oracle_status = "passed"
        else:
            result.oracle_status = "failed"
            result.errors.append(
                f"Oracle validation failed (exit={oracle_res.returncode}, reward={result.oracle_reward})"
            )

        return result
