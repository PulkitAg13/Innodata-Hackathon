"""Builds Harbor 0.25.x compliant task packages."""

from __future__ import annotations

import json
from pathlib import Path

from app.generator.instruction_generator import InstructionGenerator
from app.generator.solution_generator import GeneratedSolution
from app.generator.task_generator import TaskSpec
from app.generator.test_generator import GeneratedTests


class HarborPackageBuilder:
    """Assembles task_XXX/ directories matching Harbor 0.25.0 schema_version 1.4."""

    @staticmethod
    def _write_lf(path: Path, content: str) -> None:
        """Write text with LF line endings for Linux container compatibility."""
        path.parent.mkdir(parents=True, exist_ok=True)
        normalized = content.replace("\r\n", "\n")
        with path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(normalized)

    @staticmethod
    def render_task_toml(
        spec: TaskSpec,
        repo_url: str,
        base_commit: str,
        license_name: str,
    ) -> str:
        safe_title = spec.title.replace('"', '\\"')
        return (
            'schema_version = "1.4"\n\n'
            "[metadata]\n"
            f'task_id = "{spec.task_id}"\n'
            f'title = "{safe_title}"\n'
            f'repository_url = "{repo_url}"\n'
            f'base_commit = "{base_commit}"\n'
            f'license = "{license_name}"\n'
            'category = "software_engineering"\n'
            'difficulty = "medium"\n'
            'tags = ["python", "click", "cli"]\n\n'
            "[verifier]\n"
            'environment_mode = "separate"\n'
            "timeout_sec = 900.0\n\n"
            "[agent]\n"
            "timeout_sec = 900.0\n\n"
            "[environment]\n"
            "build_timeout_sec = 600.0\n"
        )

    @staticmethod
    def render_dockerfile(repo_url: str, base_commit: str) -> str:
        return (
            "FROM python:3.12-slim\n\n"
            "RUN apt-get update && apt-get install -y --no-install-recommends git \\\n"
            "    && rm -rf /var/lib/apt/lists/*\n\n"
            "WORKDIR /app\n"
            f"RUN git clone {repo_url} /app && \\\n"
            f"    git checkout --detach {base_commit}\n\n"
            "RUN pip install --no-cache-dir -e . pytest==9.2.0\n"
        )

    @staticmethod
    def render_solve_sh() -> str:
        return (
            "#!/bin/bash\n"
            "set -euo pipefail\n\n"
            "cd /app\n"
            "git apply /solution/solution.patch\n"
        )

    @staticmethod
    def render_test_sh(regression_tests: list[str]) -> str:
        reg_args = " ".join(regression_tests)
        pytest_targets = f"/app/tests/test_feature.py {reg_args}".strip()
        return (
            "#!/bin/bash\n"
            "set -u\n\n"
            "cd /app\n"
            "mkdir -p /logs/verifier\n"
            "cp /tests/test_feature.py /app/tests/test_feature.py\n\n"
            f"if pytest {pytest_targets} -rA; then\n"
            "  echo 1 > /logs/verifier/reward.txt\n"
            "else\n"
            "  echo 0 > /logs/verifier/reward.txt\n"
            "fi\n"
        )

    def build(
        self,
        *,
        output_root: Path,
        spec: TaskSpec,
        tests: GeneratedTests,
        solution: GeneratedSolution,
        repo_url: str,
        base_commit: str,
        license_name: str,
    ) -> Path:
        """Write a complete Harbor 0.25.0 task directory and return its path."""
        task_dir = output_root / spec.task_id
        task_dir.mkdir(parents=True, exist_ok=True)

        # 1. instruction.md (self-contained, no spoilers)
        instruction_md = InstructionGenerator.render(spec, repo_url, base_commit)
        self._write_lf(task_dir / "instruction.md", instruction_md)

        # 2. task.toml
        self._write_lf(
            task_dir / "task.toml",
            self.render_task_toml(spec, repo_url, base_commit, license_name),
        )

        # 3. environment/Dockerfile
        self._write_lf(
            task_dir / "environment" / "Dockerfile",
            self.render_dockerfile(repo_url, base_commit),
        )

        # 4. solution/ (Oracle interface)
        self._write_lf(task_dir / "solution" / "solve.sh", self.render_solve_sh())
        self._write_lf(task_dir / "solution" / "solution.patch", solution.patch_text)

        # 5. tests/ (Evaluator interface)
        self._write_lf(task_dir / "tests" / "test.sh", self.render_test_sh(tests.pass_to_pass))
        self._write_lf(task_dir / "tests" / tests.feature_test_filename, tests.feature_test_code)
        self._write_lf(
            task_dir / "tests" / "fail_to_pass.json",
            json.dumps(tests.fail_to_pass, indent=2) + "\n",
        )
        self._write_lf(
            task_dir / "tests" / "pass_to_pass.json",
            json.dumps(tests.pass_to_pass, indent=2) + "\n",
        )

        return task_dir
