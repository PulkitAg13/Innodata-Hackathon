"""Subprocess adapter for Harbor 0.25.x CLI commands."""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class HarborCommandResult:
    """Captured output from a Harbor CLI invocation."""

    command: list[str]
    returncode: int
    stdout: str
    stderr: str
    duration_sec: float


class HarborAdapter:
    """Wraps Harbor 0.25.x CLI (`lint`, `run`) and Docker availability checks."""

    def __init__(self, harbor_bin: Path | None = None) -> None:
        if harbor_bin is not None and harbor_bin.is_file():
            self.harbor_cmd = str(harbor_bin)
        else:
            self.harbor_cmd = shutil.which("harbor") or "harbor"

    def is_harbor_available(self) -> bool:
        proc = subprocess.run(
            [self.harbor_cmd, "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.returncode == 0

    @staticmethod
    def is_docker_available() -> bool:
        if not shutil.which("docker"):
            return False
        proc = subprocess.run(
            ["docker", "info"],
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.returncode == 0

    def lint(self, task_dir: Path) -> HarborCommandResult:
        """Run `harbor lint <task_dir>` (does not require Docker)."""
        cmd = [self.harbor_cmd, "lint", str(task_dir)]
        start = time.perf_counter()
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        return HarborCommandResult(
            command=cmd,
            returncode=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            duration_sec=time.perf_counter() - start,
        )

    def run_agent(
        self,
        task_dir: Path,
        agent: str,
        output_dir: Path,
    ) -> HarborCommandResult:
        """Run `harbor run -p <task_dir> -a <agent> -k 1 -o <out_dir> --no-delete -y`."""
        output_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            self.harbor_cmd,
            "run",
            "-p",
            str(task_dir),
            "-a",
            agent,
            "-k",
            "1",
            "-o",
            str(output_dir),
            "--no-delete",
            "-y",
        ]
        start = time.perf_counter()
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        return HarborCommandResult(
            command=cmd,
            returncode=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            duration_sec=time.perf_counter() - start,
        )

    @staticmethod
    def extract_reward(output_dir: Path) -> float | None:
        """Search Harbor job output directory for reward.txt or result.json."""
        for reward_file in output_dir.rglob("reward.txt"):
            try:
                return float(reward_file.read_text(encoding="utf-8").strip())
            except ValueError:
                continue
        for result_file in output_dir.rglob("result.json"):
            try:
                data = json.loads(result_file.read_text(encoding="utf-8"))
                if isinstance(data, dict) and "reward" in data:
                    return float(data["reward"])
            except Exception:
                continue
        return None
