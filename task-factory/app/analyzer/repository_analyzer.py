"""Top-level repository analyzer producing structured metadata for downstream stages."""

from __future__ import annotations

import json
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path

from app.analyzer.code_analyzer import CodeAnalyzer, ModuleSummary
from app.analyzer.test_analyzer import TestAnalyzer, TestFileSummary
from app.git.repository import GitRepository


@dataclass
class RepositoryAnalysis:
    """Structured summary of the target repository at a verified commit."""

    repo_name: str
    repo_url: str
    commit_sha: str
    version: str
    license_name: str
    requires_python: str
    readme_excerpt: str
    modules: list[ModuleSummary] = field(default_factory=list)
    test_files: list[TestFileSummary] = field(default_factory=list)
    existing_capabilities: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "repo_name": self.repo_name,
            "repo_url": self.repo_url,
            "commit_sha": self.commit_sha,
            "version": self.version,
            "license_name": self.license_name,
            "requires_python": self.requires_python,
            "readme_excerpt": self.readme_excerpt,
            "modules": [m.to_dict() for m in self.modules],
            "test_files": [t.to_dict() for t in self.test_files],
            "existing_capabilities": self.existing_capabilities,
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    def compact_context(self) -> str:
        """Render a token-efficient summary suitable for LLM prompts."""
        lines = [
            f"Repository: {self.repo_name} v{self.version} (commit {self.commit_sha[:12]})",
            f"Python: {self.requires_python} | License: {self.license_name}",
            "",
            "Source Modules:",
        ]
        for mod in self.modules:
            pub_funcs = [f.name for f in mod.functions if f.is_public]
            cls_names = [c.name for c in mod.classes]
            lines.append(
                f"- {mod.relative_path} ({mod.line_count} lines): "
                f"classes={cls_names[:10]}, funcs={pub_funcs[:12]}"
            )
        lines.append("")
        lines.append(f"Test Files ({len(self.test_files)} total):")
        for tf in self.test_files[:25]:
            lines.append(f"- {tf.relative_path} ({tf.test_count} tests)")
        return "\n".join(lines)


class RepositoryAnalyzer:
    """Extracts structured repository context without loading all files into memory."""

    def __init__(self, repo_path: Path, expected_commit: str | None = None) -> None:
        self.repo_path = repo_path.resolve()
        self.expected_commit = expected_commit
        self.git = GitRepository(self.repo_path)
        self.code_analyzer = CodeAnalyzer()
        self.test_analyzer = TestAnalyzer()

    def analyze(self) -> RepositoryAnalysis:
        """Verify baseline commit and analyze source, tests, and metadata."""
        if self.expected_commit:
            self.git.verify_baseline(self.expected_commit)
        commit_sha = self.git.head_sha()
        repo_url = self.git.remote_url() or "https://github.com/pallets/click.git"

        pyproject_path = self.repo_path / "pyproject.toml"
        project_meta: dict = {}
        if pyproject_path.is_file():
            project_meta = tomllib.loads(pyproject_path.read_text(encoding="utf-8")).get("project", {})

        readme_path = self.repo_path / "README.md"
        readme_excerpt = ""
        if readme_path.is_file():
            readme_excerpt = "\n".join(
                readme_path.read_text(encoding="utf-8", errors="replace").splitlines()[:60]
            )

        src_root = self.repo_path / "src" / "click"
        if not src_root.is_dir():
            src_root = self.repo_path / "src"
        modules = self.code_analyzer.analyze_directory(src_root, repo_root=self.repo_path)
        test_files = self.test_analyzer.analyze_directory(self.repo_path / "tests", self.repo_path)

        capabilities = self._summarize_capabilities(modules)

        return RepositoryAnalysis(
            repo_name=project_meta.get("name", self.repo_path.name),
            repo_url=repo_url,
            commit_sha=commit_sha,
            version=project_meta.get("version", "unknown"),
            license_name=project_meta.get("license", "BSD-3-Clause")
            if isinstance(project_meta.get("license"), str)
            else "BSD-3-Clause",
            requires_python=project_meta.get("requires-python", ">=3.10"),
            readme_excerpt=readme_excerpt,
            modules=modules,
            test_files=test_files,
            existing_capabilities=capabilities,
        )

    @staticmethod
    def _summarize_capabilities(modules: list[ModuleSummary]) -> list[str]:
        caps: list[str] = []
        for mod in modules:
            if mod.exports:
                caps.append(f"{mod.module_name}: exports {', '.join(mod.exports[:15])}")
            elif mod.classes:
                caps.append(f"{mod.module_name}: classes {', '.join(c.name for c in mod.classes[:10])}")
        return caps
