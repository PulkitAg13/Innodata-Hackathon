"""Tests for RepositoryAnalyzer, CodeAnalyzer, TestAnalyzer, and FeatureDiscoveryEngine."""

from __future__ import annotations

from pathlib import Path

from app.analyzer.feature_discovery import FeatureCandidate, FeatureDiscoveryEngine
from app.analyzer.repository_analyzer import RepositoryAnalyzer
from app.config import DEFAULT_BASE_COMMIT


def test_repository_analyzer_against_click_baseline() -> None:
    repo_root = Path(__file__).resolve().parents[2] / "upstream" / "click"
    analyzer = RepositoryAnalyzer(repo_root, expected_commit=DEFAULT_BASE_COMMIT)
    analysis = analyzer.analyze()

    assert analysis.repo_name == "click"
    assert analysis.commit_sha == DEFAULT_BASE_COMMIT
    assert analysis.version == "8.5.1"
    assert len(analysis.modules) >= 10
    assert len(analysis.test_files) >= 20
    compact = analysis.compact_context()
    assert "src/click/core.py" in compact


def test_feature_discovery_novelty_and_deduplication() -> None:
    baseline_symbols = {"Command", "Group", "Option", "echo", "secho"}
    candidates = [
        FeatureCandidate(
            title="Duplicate Command",
            summary="Already exists",
            target_modules=["src/click/core.py"],
            new_symbols=["Command"],  # already in baseline!
            novelty_rationale="none",
            distinctiveness="none",
            complexity_score=3,
        ),
        FeatureCandidate(
            title="Option Group Mutual Exclusion",
            summary="Add mutually exclusive option groups.",
            target_modules=["src/click/core.py"],
            new_symbols=["MutuallyExclusiveGroup"],
            novelty_rationale="Not in Click 8.5.1",
            distinctiveness="Parameter validation",
            complexity_score=3,
        ),
        FeatureCandidate(
            title="Option Group Mutual Exclusion",  # duplicate title
            summary="Duplicate",
            target_modules=["src/click/core.py"],
            new_symbols=["MutuallyExclusiveGroup"],
            novelty_rationale="Not in Click 8.5.1",
            distinctiveness="Parameter validation",
            complexity_score=3,
        ),
        FeatureCandidate(
            title="JSON Schema Help Exporter",
            summary="Export command tree as JSON Schema.",
            target_modules=["src/click/formatting.py"],
            new_symbols=["export_json_schema"],
            novelty_rationale="Not in Click 8.5.1",
            distinctiveness="Introspection export",
            complexity_score=4,
        ),
    ]

    selected = FeatureDiscoveryEngine.deduplicate_and_select(candidates, baseline_symbols, num_tasks=2)
    assert len(selected) == 2
    assert selected[0].title == "Option Group Mutual Exclusion"
    assert selected[1].title == "JSON Schema Help Exporter"
    assert all(c.verified_absent_from_baseline for c in selected)
