"""AST-based test suite analyzer for discovering existing tests and regression targets."""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class TestFileSummary:
    """Summary of a single pytest test file."""

    relative_path: str
    test_count: int
    test_names: list[str] = field(default_factory=list)
    imported_modules: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


class TestAnalyzer:
    """Inspects pytest files without loading the entire suite into memory."""

    def analyze_file(self, test_file: Path, repo_root: Path) -> TestFileSummary:
        rel = test_file.relative_to(repo_root).as_posix()
        source = test_file.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(test_file))

        test_names: list[str] = []
        imported: set[str] = set()

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                test_names.append(node.name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)

        return TestFileSummary(
            relative_path=rel,
            test_count=len(test_names),
            test_names=test_names[:50],  # cap for prompt compactness
            imported_modules=sorted(imported),
        )

    def analyze_directory(self, tests_root: Path, repo_root: Path) -> list[TestFileSummary]:
        if not tests_root.is_dir():
            return []
        results: list[TestFileSummary] = []
        for test_file in sorted(tests_root.rglob("test_*.py")):
            results.append(self.analyze_file(test_file, repo_root))
        return results

    @staticmethod
    def find_relevant_test_files(
        test_files: list[TestFileSummary],
        target_modules: list[str],
        limit: int = 5,
    ) -> list[str]:
        """Select existing test files relevant to the given Click source modules."""
        keywords = {
            Path(m).stem.lower()
            for m in target_modules
            if Path(m).stem not in ("__init__",)
        }
        scored: list[tuple[int, str]] = []
        for tf in test_files:
            score = 0
            lower_path = tf.relative_path.lower()
            for kw in keywords:
                if kw in lower_path:
                    score += 3
                if any(kw in imp.lower() for imp in tf.imported_modules):
                    score += 1
            if score > 0:
                scored.append((score, tf.relative_path))
        scored.sort(key=lambda item: (-item[0], item[1]))
        selected = [path for _, path in scored[:limit]]
        if not selected and test_files:
            selected = [tf.relative_path for tf in test_files[:min(3, len(test_files))]]
        return selected
