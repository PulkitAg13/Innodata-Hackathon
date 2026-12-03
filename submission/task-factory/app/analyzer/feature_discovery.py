"""LLM-assisted feature discovery, baseline novelty checking, deduplication, and ranking."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from app.analyzer.repository_analyzer import RepositoryAnalysis
from app.llm.client import LLMClient
from app.llm.prompts import SYSTEM_ARCHITECT, feature_discovery_prompt


@dataclass
class FeatureCandidate:
    """A candidate new feature discovered from repository analysis."""

    title: str
    summary: str
    target_modules: list[str]
    new_symbols: list[str]
    novelty_rationale: str
    distinctiveness: str
    complexity_score: int = 3
    verified_absent_from_baseline: bool = False
    selection_reason: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class FeatureDiscoveryEngine:
    """Discovers, verifies novelty, deduplicates, and selects top feature candidates."""

    def __init__(self, llm_client: LLMClient) -> None:
        self.llm = llm_client
        self.last_all_candidates: list[FeatureCandidate] = []
        self.last_ranked_pool: list[FeatureCandidate] = []

    @staticmethod
    def collect_baseline_symbols(analysis: RepositoryAnalysis) -> set[str]:
        """Collect all existing class, function, method, and export names in the baseline."""
        symbols: set[str] = set()
        for mod in analysis.modules:
            symbols.update(mod.exports)
            for fn in mod.functions:
                symbols.add(fn.name)
            for cls in mod.classes:
                symbols.add(cls.name)
                for m in cls.methods:
                    symbols.add(m.name)
        return symbols

    @classmethod
    def check_novelty_against_baseline(
        cls, candidate: FeatureCandidate, baseline_symbols: set[str]
    ) -> bool:
        """Return True if candidate proposes at least one symbol absent from baseline."""
        if not candidate.new_symbols:
            return False
        novel = [sym for sym in candidate.new_symbols if sym not in baseline_symbols]
        return len(novel) > 0

    @staticmethod
    def deduplicate_and_select(
        candidates: list[FeatureCandidate],
        baseline_symbols: set[str],
        num_tasks: int,
    ) -> list[FeatureCandidate]:
        """Filter out duplicates or non-novel candidates and select the top N."""
        seen_titles: set[str] = set()
        seen_symbols: set[str] = set()
        accepted: list[FeatureCandidate] = []

        # Prefer complexity_score 3-4 first, then others
        ranked = sorted(
            candidates,
            key=lambda c: (abs(c.complexity_score - 3.5), -len(c.new_symbols)),
        )

        for cand in ranked:
            norm_title = " ".join(cand.title.lower().split())
            if norm_title in seen_titles:
                continue

            cand_syms = {s.lower() for s in cand.new_symbols}
            if cand_syms and cand_syms.issubset(seen_symbols):
                continue

            cand.verified_absent_from_baseline = FeatureDiscoveryEngine.check_novelty_against_baseline(
                cand, baseline_symbols
            )
            if not cand.verified_absent_from_baseline:
                continue

            seen_titles.add(norm_title)
            seen_symbols.update(cand_syms)
            cand.selection_reason = (
                f"Candidate rank {len(accepted) + 1}: distinct title & symbols, "
                f"complexity={cand.complexity_score}, verified absent from baseline."
            )
            accepted.append(cand)
            if len(accepted) >= num_tasks:
                break

        return accepted

    def discover(self, analysis: RepositoryAnalysis, num_tasks: int = 5) -> list[FeatureCandidate]:
        """Generate >= 10 candidates via LLM, verify novelty, deduplicate, and rank."""
        candidate_count = max(num_tasks * 2 + 2, 12)
        payload = self.llm.complete_json(
            stage="feature_discovery",
            system_prompt=SYSTEM_ARCHITECT,
            user_prompt=feature_discovery_prompt(analysis.compact_context(), candidate_count),
            required_keys=("candidates",),
        )

        raw_candidates = payload.get("candidates", [])
        candidates = [
            FeatureCandidate(
                title=str(item["title"]),
                summary=str(item["summary"]),
                target_modules=[str(m) for m in item.get("target_modules", [])],
                new_symbols=[str(s) for s in item.get("new_symbols", [])],
                novelty_rationale=str(item.get("novelty_rationale", "")),
                distinctiveness=str(item.get("distinctiveness", "")),
                complexity_score=int(item.get("complexity_score", 3)),
            )
            for item in raw_candidates
        ]
        self.last_all_candidates = candidates

        baseline_symbols = self.collect_baseline_symbols(analysis)
        # Keep full valid pool so main.py can promote backups if a candidate fails verification
        pool = self.deduplicate_and_select(candidates, baseline_symbols, len(candidates))
        self.last_ranked_pool = pool
        selected = pool[:num_tasks]
        if len(selected) < num_tasks:
            raise RuntimeError(
                f"Feature discovery produced only {len(selected)} valid distinct novel features "
                f"(needed {num_tasks})."
            )
        return selected
