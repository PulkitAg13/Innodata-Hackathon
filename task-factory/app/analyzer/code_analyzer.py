"""AST-based selective Python source code analyzer."""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class FunctionSummary:
    """Metadata for a top-level function or class method."""

    name: str
    args: list[str]
    docstring: str
    lineno: int
    is_public: bool


@dataclass
class ClassSummary:
    """Metadata for a Python class."""

    name: str
    bases: list[str]
    docstring: str
    lineno: int
    methods: list[FunctionSummary] = field(default_factory=list)


@dataclass
class ModuleSummary:
    """Structured AST summary of a single Python source module."""

    relative_path: str
    module_name: str
    line_count: int
    docstring: str
    exports: list[str] = field(default_factory=list)
    classes: list[ClassSummary] = field(default_factory=list)
    functions: list[FunctionSummary] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


class CodeAnalyzer:
    """Analyzes Python source files one by one using the stdlib AST."""

    @staticmethod
    def _extract_exports(tree: ast.Module) -> list[str]:
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "__all__":
                        if isinstance(node.value, (ast.List, ast.Tuple)):
                            return [
                                elt.value
                                for elt in node.value.elts
                                if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
                            ]
        return []

    @staticmethod
    def _summarize_function(node: ast.FunctionDef | ast.AsyncFunctionDef) -> FunctionSummary:
        args = [arg.arg for arg in node.args.args]
        if node.args.vararg:
            args.append(f"*{node.args.vararg.arg}")
        args.extend(arg.arg for arg in node.args.kwonlyargs)
        if node.args.kwarg:
            args.append(f"**{node.args.kwarg.arg}")
        doc = (ast.get_docstring(node) or "").splitlines()[0] if ast.get_docstring(node) else ""
        return FunctionSummary(
            name=node.name,
            args=args,
            docstring=doc[:200],
            lineno=node.lineno,
            is_public=not node.name.startswith("_"),
        )

    def analyze_file(
        self, file_path: Path, src_root: Path, repo_root: Path | None = None
    ) -> ModuleSummary:
        """Parse a single Python file and extract classes, functions, and exports."""
        base_for_rel = repo_root if repo_root is not None else src_root.parent
        rel = file_path.relative_to(base_for_rel).as_posix()
        mod_rel = file_path.relative_to(src_root).with_suffix("")
        parts = [p for p in mod_rel.parts if p != "__init__"]
        module_name = ".".join(parts) if parts else src_root.name

        source = file_path.read_text(encoding="utf-8", errors="replace")
        line_count = len(source.splitlines())
        tree = ast.parse(source, filename=str(file_path))

        doc = (ast.get_docstring(tree) or "").splitlines()[0] if ast.get_docstring(tree) else ""
        exports = self._extract_exports(tree)
        classes: list[ClassSummary] = []
        functions: list[FunctionSummary] = []

        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                bases = [ast.unparse(b) for b in node.bases]
                cls_doc = (
                    (ast.get_docstring(node) or "").splitlines()[0]
                    if ast.get_docstring(node)
                    else ""
                )
                methods = [
                    self._summarize_function(item)
                    for item in node.body
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and (not item.name.startswith("_") or item.name in ("__init__", "__call__"))
                ]
                classes.append(
                    ClassSummary(
                        name=node.name,
                        bases=bases,
                        docstring=cls_doc[:200],
                        lineno=node.lineno,
                        methods=methods,
                    )
                )
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(self._summarize_function(node))

        return ModuleSummary(
            relative_path=rel,
            module_name=module_name,
            line_count=line_count,
            docstring=doc[:200],
            exports=exports,
            classes=classes,
            functions=functions,
        )

    def analyze_directory(
        self, src_root: Path, repo_root: Path | None = None
    ) -> list[ModuleSummary]:
        """Analyze all Python modules under src_root."""
        if not src_root.is_dir():
            return []
        summaries: list[ModuleSummary] = []
        for py_file in sorted(src_root.rglob("*.py")):
            summaries.append(self.analyze_file(py_file, src_root, repo_root=repo_root))
        return summaries
