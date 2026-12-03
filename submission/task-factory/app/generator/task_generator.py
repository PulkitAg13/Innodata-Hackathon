"""Generates full structured TaskSpec objects from discovered feature candidates."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

from app.analyzer.feature_discovery import FeatureCandidate
from app.analyzer.repository_analyzer import RepositoryAnalysis
from app.llm.client import LLMClient
from app.llm.prompts import SYSTEM_ARCHITECT, task_spec_prompt


@dataclass
class TaskSpec:
    """Complete specification for a generated coding task."""

    task_id: str
    title: str
    feature_objective: str
    requirements: list[str] = field(default_factory=list)
    expected_behavior: list[str] = field(default_factory=list)
    acceptance_criteria: list[str] = field(default_factory=list)
    edge_cases: list[str] = field(default_factory=list)
    target_modules: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    implementation_guidance: str = ""
    distinctiveness_note: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class TaskGenerator:
    """Expands FeatureCandidates into full TaskSpecs via LLM."""

    def __init__(self, llm_client: LLMClient) -> None:
        self.llm = llm_client

    def generate_task(
        self,
        candidate: FeatureCandidate,
        analysis: RepositoryAnalysis,
        index: int,
    ) -> TaskSpec:
        task_id = f"task_{index:03d}"
        payload = self.llm.complete_json(
            stage=f"task_spec_{task_id}",
            system_prompt=SYSTEM_ARCHITECT,
            user_prompt=task_spec_prompt(
                json.dumps(candidate.to_dict(), indent=2),
                analysis.compact_context(),
                task_id,
            ),
            required_keys=(
                "title",
                "feature_objective",
                "requirements",
                "expected_behavior",
                "acceptance_criteria",
            ),
        )

        return TaskSpec(
            task_id=task_id,
            title=str(payload["title"]),
            feature_objective=str(payload["feature_objective"]),
            requirements=[str(r) for r in payload.get("requirements", [])],
            expected_behavior=[str(b) for b in payload.get("expected_behavior", [])],
            acceptance_criteria=[str(a) for a in payload.get("acceptance_criteria", [])],
            edge_cases=[str(e) for e in payload.get("edge_cases", [])],
            target_modules=[str(m) for m in payload.get("target_modules", candidate.target_modules)],
            constraints=[str(c) for c in payload.get("constraints", [])],
            implementation_guidance=str(payload.get("implementation_guidance", "")),
            distinctiveness_note=candidate.distinctiveness,
        )
