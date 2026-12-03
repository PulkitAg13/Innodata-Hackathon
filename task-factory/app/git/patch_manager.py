"""Unified patch generation, validation, and application."""

from __future__ import annotations

import subprocess
from pathlib import Path

from app.git.repository import GitError


class PatchManager:
    """Creates and verifies unified Git diffs in isolated worktrees."""

    @staticmethod
    def generate_diff(worktree_path: Path, exclude_paths: list[str] | None = None) -> str:
        """Return a unified diff of all tracked and untracked changes in worktree_path."""
        # Stage untracked files with intent-to-add so git diff captures them cleanly
        subprocess.run(
            ["git", "add", "-N", "."],
            cwd=str(worktree_path),
            capture_output=True,
            text=True,
            check=False,
        )
        cmd = ["git", "diff", "HEAD"]
        if exclude_paths:
            cmd.append("--")
            cmd.append(".")
            for excl in exclude_paths:
                cmd.append(f":!{excl}")

        proc = subprocess.run(
            cmd,
            cwd=str(worktree_path),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            raise GitError(f"Failed to generate diff: {proc.stderr.strip()}")
        return proc.stdout

    @staticmethod
    def apply_patch(worktree_path: Path, patch_text: str, check_only: bool = False) -> None:
        """Apply (or check) a unified patch against worktree_path."""
        if not patch_text.strip():
            raise GitError("Cannot apply empty patch.")
        cmd = ["git", "apply", "--check" if check_only else "--whitespace=nowarn", "-"]
        proc = subprocess.run(
            cmd,
            cwd=str(worktree_path),
            input=patch_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            action = "Patch check" if check_only else "Patch apply"
            raise GitError(f"{action} failed: {proc.stderr.strip()}")
