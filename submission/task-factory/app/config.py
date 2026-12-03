"""Configuration management for the Coding Task Factory."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
DEFAULT_REPO_URL = "https://github.com/pallets/click.git"
DEFAULT_LICENSE = "BSD-3-Clause"


@dataclass
class LLMConfig:
    """Provider-independent LLM configuration."""

    provider: str = ""
    model: str = ""
    api_key: str = ""
    base_url: str | None = None
    timeout_sec: float = 120.0
    max_retries: int = 5
    temperature: float = 0.2

    @property
    def is_configured(self) -> bool:
        """Return True when all required LLM fields are non-empty."""
        return bool(self.provider.strip() and self.model.strip() and self.api_key.strip())

    def missing_fields(self) -> list[str]:
        """Return names of missing environment variables."""
        missing: list[str] = []
        if not self.provider.strip():
            missing.append("LLM_PROVIDER")
        if not self.model.strip():
            missing.append("LLM_MODEL")
        if not self.api_key.strip():
            missing.append("LLM_API_KEY")
        return missing


@dataclass
class FactoryConfig:
    """Top-level configuration for a Task Factory run."""

    factory_root: Path
    repository_path: Path
    base_commit: str = DEFAULT_BASE_COMMIT
    repository_url: str = DEFAULT_REPO_URL
    license_name: str = DEFAULT_LICENSE
    num_tasks: int = 5
    output_dir: Path = field(init=False)
    logs_dir: Path = field(init=False)
    reports_dir: Path = field(init=False)
    prompts_dir: Path = field(init=False)
    click_python: Path | None = None
    harbor_bin: Path | None = None
    dry_run: bool = False
    llm: LLMConfig = field(default_factory=LLMConfig)

    def __post_init__(self) -> None:
        self.factory_root = self.factory_root.resolve()
        self.repository_path = self.repository_path.resolve()
        self.output_dir = self.factory_root / "outputs"
        self.logs_dir = self.factory_root / "logs"
        self.reports_dir = self.factory_root / "reports"
        self.prompts_dir = self.factory_root / "prompts"

    @classmethod
    def from_env(
        cls,
        *,
        factory_root: Path | None = None,
        repository_path: Path | None = None,
        base_commit: str = DEFAULT_BASE_COMMIT,
        num_tasks: int = 5,
        output_dir: Path | None = None,
        dry_run: bool = False,
    ) -> "FactoryConfig":
        """Build FactoryConfig from .env and environment variables."""
        root = (factory_root or Path(__file__).resolve().parent.parent).resolve()
        env_file = root / ".env"
        if env_file.is_file():
            load_dotenv(env_file, override=False)

        workspace_root = root.parent
        default_repo = workspace_root / "upstream" / "click"
        repo = (repository_path or default_repo).resolve()

        llm_cfg = LLMConfig(
            provider=os.environ.get("LLM_PROVIDER", "").strip(),
            model=os.environ.get("LLM_MODEL", "").strip(),
            api_key=os.environ.get("LLM_API_KEY", "").strip(),
            base_url=os.environ.get("LLM_BASE_URL", "").strip() or None,
        )

        cfg = cls(
            factory_root=root,
            repository_path=repo,
            base_commit=base_commit,
            num_tasks=num_tasks,
            dry_run=dry_run,
            llm=llm_cfg,
        )
        if output_dir is not None:
            cfg.output_dir = output_dir.resolve()

        # Auto-discover isolated environments if present
        click_py_win = workspace_root / ".venv-click" / "Scripts" / "python.exe"
        click_py_nix = workspace_root / ".venv-click" / "bin" / "python"
        if click_py_win.is_file():
            cfg.click_python = click_py_win
        elif click_py_nix.is_file():
            cfg.click_python = click_py_nix

        harbor_win = workspace_root / ".venv-factory" / "Scripts" / "harbor.exe"
        harbor_nix = workspace_root / ".venv-factory" / "bin" / "harbor"
        if harbor_win.is_file():
            cfg.harbor_bin = harbor_win
        elif harbor_nix.is_file():
            cfg.harbor_bin = harbor_nix

        return cfg

    def ensure_directories(self) -> None:
        """Create required runtime output, log, and report directories."""
        for directory in (self.output_dir, self.logs_dir, self.reports_dir):
            directory.mkdir(parents=True, exist_ok=True)
