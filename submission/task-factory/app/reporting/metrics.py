"""Metrics collection for pipeline runs."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class PipelineMetrics:
    """Aggregated run metrics across all pipeline stages."""

    repo_url: str
    base_commit: str
    num_tasks_requested: int
    num_tasks_generated: int = 0
    num_tasks_packaged: int = 0
    num_tasks_validated: int = 0
    total_duration_sec: float = 0.0
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    stage_timings: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
