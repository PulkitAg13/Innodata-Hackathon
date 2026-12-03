"""Generates self-contained instruction.md files without leaking solutions or hidden tests."""

from __future__ import annotations

from app.generator.task_generator import TaskSpec


class InstructionGenerator:
    """Renders a clean, developer-ready instruction.md for a TaskSpec."""

    @staticmethod
    def render(spec: TaskSpec, repo_url: str, base_commit: str) -> str:
        sections: list[str] = [
            f"# {spec.title}",
            "",
            f"**Task ID:** `{spec.task_id}`  ",
            f"**Target Repository:** `{repo_url}` (`{base_commit}`)",
            "",
            "## Feature Objective",
            "",
            spec.feature_objective,
            "",
            "## Requirements",
            "",
        ]
        for req in spec.requirements:
            sections.append(f"- {req}")

        sections.extend(["", "## Expected Behavior", ""])
        for beh in spec.expected_behavior:
            sections.append(f"- {beh}")

        sections.extend(["", "## Acceptance Criteria", ""])
        for crit in spec.acceptance_criteria:
            sections.append(f"- {crit}")

        if spec.edge_cases:
            sections.extend(["", "## Edge Cases & Error Handling", ""])
            for edge in spec.edge_cases:
                sections.append(f"- {edge}")

        if spec.target_modules:
            sections.extend(["", "## Relevant Source Modules", ""])
            for mod in spec.target_modules:
                sections.append(f"- `{mod}`")

        if spec.constraints:
            sections.extend(["", "## Constraints", ""])
            for con in spec.constraints:
                sections.append(f"- {con}")

        if spec.implementation_guidance:
            sections.extend(["", "## Implementation Guidance", "", spec.implementation_guidance])

        sections.append("")
        return "\n".join(sections)
