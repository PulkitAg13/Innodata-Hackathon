# Walkthrough Demonstration Script (5–7 Minutes)
**Innodata AI Hackathon — Track 1: Coding Task Factory**

---

## Storyboard Overview

| Segment | Duration | Focus |
|---|---|---|
| 1. Repository & Baseline Verification | 0:45 | Show untouched Click `8.5.1` at `cf19179...` & baseline pytest |
| 2. Repository Analysis & Feature Discovery | 1:15 | Show `--dry-run` AST analysis & 12+ candidate discovery |
| 3. Task, Test & Solution Generation | 1:45 | Show isolated worktrees, fail-to-pass, pass-to-pass, & patch checks |
| 4. Harbor `0.25.0` Packaging & Lint | 1:15 | Inspect `task_001`–`task_005` & run `harbor lint` |
| 5. Validation Workflow & Next Step | 1:00 | Show `VALIDATION_REPORT.md` & Docker NOP/Oracle command |

---

## 1. Selecting Click & Verifying Baseline (0:00–0:45)
```powershell
git -C upstream\click rev-parse HEAD
# cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
git -C upstream\click status --short
# (clean)
```
> *Narration:* "We target Pallets Click 8.5.1 at exact commit `cf19179...`. The upstream repo is never modified; its original baseline suite passes 2,356 tests."

## 2. Running Repository Analysis & Feature Discovery (0:45–2:00)
```powershell
.\.venv-factory\Scripts\python.exe .\task-factory\run.py --repository .\upstream\click --num-tasks 5 --dry-run
```
Show `task-factory/outputs/artifacts/repository_analysis.json` (17 modules, 43 test files) and `feature_candidates.json` (12+ candidates checked against baseline symbols and deduplicated into 5 distinct features in `selected_features.json`).

## 3. Generating Tasks, Tests & Reference Solutions (2:00–3:45)
Walk through `task-factory/reports/test_verification_report.json` and `patch_verification_report.json`:
- Show how `TestGenerator` verifies feature tests **fail** on the unmodified baseline while regression tests **pass**.
- Show how `SolutionGenerator` applies minimal edits in an isolated `git worktree`, verifies all feature + regression tests **pass**, and validates `git apply --check` on a fresh worktree.

## 4. Building Harbor Packages & Running `harbor lint` (3:45–5:00)
```powershell
Get-ChildItem .\task-factory\outputs\tasks\task_001 -Recurse -Name
.\.venv-factory\Scripts\harbor.exe lint .\task-factory\outputs\tasks\task_001
```
Show `task.toml` (`schema_version = "1.4"`, `environment_mode = "separate"`), `instruction.md` (no spoilers), `solution/solve.sh`, and `tests/test.sh`.

## 5. Validation Workflow & Docker Execution Plan (5:00–6:00)
Show `documentation/VALIDATION_REPORT.md`:
- Explain that all 5 tasks pass local fail-to-pass, regression pass-to-pass, `git apply --check`, and `harbor lint`.
- Show the exact validation command ready for a Docker-enabled Linux VM:
  ```bash
  python task-factory/run.py --repository upstream/click --validate
  ```
