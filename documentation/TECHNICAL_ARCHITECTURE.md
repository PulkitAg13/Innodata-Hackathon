# Technical Architecture & Submission Guide

## 1. Architecture Overview

The **Coding Task Factory** (`task-factory/`) is a modular, sequential-by-default Python pipeline designed to run within 3.81 GB RAM on Windows 10 or on a Linux cloud VM:

1. **Repository & AST Analyzer (`app/analyzer/`):**
   - `RepositoryAnalyzer` verifies the mandatory Click `8.5.1` commit (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) and clean working tree via `GitRepository`.
   - `CodeAnalyzer` parses `src/click/*.py` one file at a time using Python's `ast` module to extract classes, methods, functions, and `__all__` exports without loading the entire repository into memory.
   - `TestAnalyzer` maps `tests/test_*.py` and imported Click modules so each generated task can automatically select relevant regression tests (`pass_to_pass.json`).

2. **Feature Discovery Engine (`app/analyzer/feature_discovery.py`):**
   - Generates `N + 3` (at least 8) candidate feature ideas from `RepositoryAnalysis.compact_context()`.
   - Verifies novelty by checking proposed `new_symbols` against the baseline symbol table.
   - Deduplicates by normalized title and symbol overlap, ranks by target complexity, and selects the top 5 distinct features.

3. **Task, Instruction, Test & Solution Generators (`app/generator/`):**
   - `TaskGenerator` expands each selected feature into a structured `TaskSpec`.
   - `InstructionGenerator` renders a self-contained `instruction.md` without leaking solution patches or hidden test paths (`TaskQualityChecker` enforces this).
   - `TestGenerator` generates `tests/test_feature.py`, `fail_to_pass.json`, and `pass_to_pass.json`, and verifies in an isolated Git worktree that feature tests fail on the unmodified baseline while regression tests pass.
   - `SolutionGenerator` applies the LLM-generated reference implementation in an isolated Git worktree, runs both feature and regression tests, generates a unified diff via `PatchManager`, and verifies the patch applies cleanly to a fresh baseline worktree.

4. **Harbor 0.25.x Package Builder & Validator (`app/harbor/`):**
   - `HarborPackageBuilder` writes Harbor `0.25.0` (`schema_version = "1.4"`) task directories (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/solve.sh`, `solution/solution.patch`, `tests/test.sh`, `tests/test_feature.py`, `tests/fail_to_pass.json`, `tests/pass_to_pass.json`) using LF line endings.
   - `HarborAdapter` wraps `harbor lint` and `harbor run -p <task_dir> -a <agent> -k 1 -o <out_dir> --no-delete -y`.
   - `HarborValidator` runs `harbor lint` and sequential NOP (`reward == 0.0`) and Oracle (`reward == 1.0`) checks when Docker is available.

5. **Provider-Independent LLM Client (`app/llm/`) & Reporting (`app/reporting/`):**
   - `LLMClient` uses `litellm` with `LLM_PROVIDER`, `LLM_MODEL`, and `LLM_API_KEY`, supporting fenced JSON extraction, key validation, retries, timeouts, token/cost tracking, and secret redaction.
   - `ReportGenerator` writes `reports/pipeline_report.json` and `reports/pipeline_report.md`.

## 2. Harbor 0.25.0 Compatibility

Verified directly against installed `harbor==0.25.0`:
- `task.toml` uses `schema_version = "1.4"` with `[metadata]`, `[verifier]`, `[agent]`, and `[environment]`.
- `solution/solve.sh` is mounted to `/solution` by `OracleAgent`.
- `tests/test.sh` is mounted to `/tests` by `Evaluator` and writes `1` or `0` to `/logs/verifier/reward.txt`.
- `harbor lint <task_dir>` statically validates task packages without requiring Docker.

## 3. Known Limitations

1. **No Local Docker Engine:** Docker Desktop is not installed on this Windows 10 host (`3.81 GB` RAM), so `harbor run -a nop` and `harbor run -a oracle` must be executed on a machine with Docker (e.g., a Linux cloud VM).
2. **LLM Credentials Required for Generation:** Full task generation requires `LLM_PROVIDER`, `LLM_MODEL`, and `LLM_API_KEY` in `task-factory/.env`.

## 4. Walkthrough Demo Script

```powershell
# 1. Verify Click baseline (unchanged)
git -C upstream\click rev-parse HEAD

# 2. Run task-factory unit & integration tests (includes harbor lint)
Push-Location .\task-factory
..\.venv-factory\Scripts\python.exe -m pytest -v

# 3. Run dry-run analysis
..\.venv-factory\Scripts\python.exe run.py --repository ..\upstream\click --num-tasks 5 --dry-run

# 4. Configure LLM credentials in task-factory\.env, then generate & package 5 tasks
..\.venv-factory\Scripts\python.exe run.py --repository ..\upstream\click --num-tasks 5 --generate-only
..\.venv-factory\Scripts\python.exe run.py --repository ..\upstream\click --num-tasks 5 --package-only

# 5. On a Linux VM with Docker + Harbor 0.25.0:
..\.venv-factory\Scripts\python.exe run.py --repository ..\upstream\click --validate
Pop-Location
```

## 5. Final Submission Checklist

- [x] `upstream/click` untouched at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- [x] `harbor==0.25.0` installed and verified in `.venv-factory`
- [x] Modular `task-factory/app/` implementation complete
- [x] Unit & integration tests (`harbor lint` + `--dry-run`) passing
- [ ] Configure `task-factory/.env` with live `LLM_API_KEY` and generate 5 tasks
- [ ] Run NOP (`0.0`) & Oracle (`1.0`) validation on a Docker-enabled host
