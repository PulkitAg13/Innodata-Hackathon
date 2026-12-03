"""Safe Git operations using subprocess without mutating upstream repositories."""

from __future__ import annotations

import shutil
import subprocess
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class GitError(RuntimeError):
    """Raised when a Git command fails or repository invariants are violated."""


class GitRepository:
    """Wrapper around a local Git repository."""

    def __init__(self, repo_path: Path) -> None:
        self.repo_path = repo_path.resolve()
        if not (self.repo_path / ".git").exists():
            raise GitError(f"Not a git repository: {self.repo_path}")

    def _run(self, *args: str, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
        target_cwd = cwd or self.repo_path
        proc = subprocess.run(
            ["git", *args],
            cwd=str(target_cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if check and proc.returncode != 0:
            raise GitError(
                f"git {' '.join(args)} failed (exit {proc.returncode}): {proc.stderr.strip()}"
            )
        return proc

    def head_sha(self) -> str:
        """Return the full 40-character HEAD commit SHA."""
        return self._run("rev-parse", "HEAD").stdout.strip()

    def is_clean(self) -> bool:
        """Return True if the working tree has no tracked or untracked changes."""
        out = self._run("status", "--porcelain").stdout.strip()
        return out == ""

    def verify_baseline(self, expected_sha: str) -> None:
        """Verify HEAD matches expected_sha and the working tree is clean."""
        actual = self.head_sha()
        if actual != expected_sha:
            raise GitError(
                f"Commit mismatch in {self.repo_path}: expected {expected_sha}, got {actual}"
            )
        if not self.is_clean():
            raise GitError(f"Repository {self.repo_path} is not clean.")

    def remote_url(self, remote: str = "origin") -> str:
        """Return the configured remote URL, or empty string if unavailable."""
        proc = self._run("remote", "get-url", remote, check=False)
        return proc.stdout.strip() if proc.returncode == 0 else ""

    @contextmanager
    def isolated_worktree(self, worktree_dir: Path, commit_sha: str | None = None) -> Iterator[Path]:
        """Create a detached temporary worktree and clean it up on exit."""
        target = worktree_dir.resolve()
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        sha = commit_sha or self.head_sha()
        self._run("worktree", "add", "--detach", str(target), sha)
        try:
            yield target
        finally:
            self._run("worktree", "remove", "--force", str(target), check=False)
            if target.exists():
                shutil.rmtree(target, ignore_errors=True)
