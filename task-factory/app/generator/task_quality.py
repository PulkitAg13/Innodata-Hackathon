"""Quality checks for generated tasks, instructions, and tests."""

from __future__ import annotations

import ast
from dataclasses import dataclass, field

from app.generator.task_generator import TaskSpec


@dataclass
class QualityCheckResult:
    """Outcome of static task quality checks."""

    passed: bool
    issues: list[str] = field(default_factory=list)


class TaskQualityChecker:
    """Validates generated task specifications, instructions, and test syntax."""

    FORBIDDEN_SPOILER_MARKERS = (
        "solution.patch",
        "solve.sh",
        "test_feature.py",
        "/tests/",
        "/solution/",
    )

    @classmethod
    def check_spec(cls, spec: TaskSpec) -> QualityCheckResult:
        issues: list[str] = []
        if not spec.title.strip():
            issues.append("Task title is empty.")
        if len(spec.requirements) < 2:
            issues.append("Task must define at least 2 concrete requirements.")
        if len(spec.acceptance_criteria) < 2:
            issues.append("Task must define at least 2 acceptance criteria.")
        if not spec.target_modules:
            issues.append("Task must reference at least 1 target source module.")
        return QualityCheckResult(passed=not issues, issues=issues)

    @classmethod
    def check_instruction(cls, instruction_md: str) -> QualityCheckResult:
        issues: list[str] = []
        if len(instruction_md.strip()) < 200:
            issues.append("instruction.md is too short to be self-contained.")
        lower = instruction_md.lower()
        for marker in cls.FORBIDDEN_SPOILER_MARKERS:
            if marker in lower:
                issues.append(f"instruction.md leaks internal marker: {marker}")
        return QualityCheckResult(passed=not issues, issues=issues)

    @staticmethod
    def check_test_syntax(test_code: str) -> QualityCheckResult:
        issues: list[str] = []
        if not test_code.strip():
            return QualityCheckResult(passed=False, issues=["Generated test code is empty."])
        try:
            tree = ast.parse(test_code)
        except SyntaxError as exc:
            return QualityCheckResult(passed=False, issues=[f"Test syntax error: {exc}"])

        test_funcs = [
            n.name
            for n in ast.walk(tree)
            if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
        ]
        if not test_funcs:
            issues.append("Test file contains no `test_*` functions.")
        return QualityCheckResult(passed=not issues, issues=issues)
