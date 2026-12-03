# Technical Report — Automated AI Coding Task Factory
**Innodata AI Hackathon — Track 1: Coding Task Factory**

---

## 1. Problem Statement
Evaluating coding agents on real-world software engineering requires high-quality, reproducible benchmark tasks with:
1. Self-contained, unambiguous specifications (`instruction.md`) that do not leak solutions or hidden tests.
2. Verified fail-to-pass feature tests and pass-to-pass regression tests.
3. Clean, minimal reference patches verified against an exact repository commit.
4. Containerized evaluation packaging compatible with **Harbor 0.25.0** (`nop` reward = `0.0`, `oracle` reward = `1.0`).

Creating such tasks manually is slow, error-prone, and difficult to scale across open-source repositories.

## 2. Project Objectives
- Build an automated, end-to-end AI Coding Task Factory in Python targeting **Pallets Click `8.5.1`** (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
- Discover, filter, and rank genuinely new, non-duplicate feature opportunities grounded in real AST and test-suite analysis.
- Automatically generate task specifications, `instruction.md`, feature tests, regression test mappings, and verified reference patches in isolated Git worktrees.
- Package all five tasks for **Harbor 0.25.0** (`schema_version = "1.4"`), pass `harbor lint`, and prepare them for Docker-based `nop` and `oracle` validation.

## 3. Why Click Was Selected
- **Mature, well-structured codebase:** 17 Python source modules in `src/click/` with clear separation between core command parsing (`core.py`), types (`types.py`), terminal UI (`termui.py`, `_termui_impl.py`), utilities (`utils.py`), and testing (`testing.py`).
- **Comprehensive test suite:** 33,459 collected test items (2,356 non-stress tests passing in 24.21s on baseline), including `CliRunner` for deterministic CLI testing without spawning external processes.
- **Minimal external dependencies:** Pure Python (`>=3.10`, `BSD-3-Clause`), making containerized Docker builds fast and reliable.

## 4. System Architecture

```mermaid
flowchart LR
    A["Upstream Click 8.5.1\n(cf19179...)"] --> B["Repository & AST\nAnalyzer"]
    B --> C["Feature Discovery\nEngine (12+ candidates)"]
    C --> D["Task & Instruction\nGenerator"]
    D --> E["Test Generator\n(F2P + P2P)"]
    E --> F["Isolated Worktree\nBaseline Check"]
    F --> G["Reference Solution\nGenerator + Retries"]
    G --> H["Isolated Worktree\nPost-Patch Check"]
    H --> I["Harbor 0.25.0\nPackage Builder"]
    I --> J["Harbor Lint &\nValidator (NOP/Oracle)"]
    J --> K["JSON & Markdown\nReports"]
```

## 5. Repository Analysis
`RepositoryAnalyzer` (`app/analyzer/repository_analyzer.py`) verifies the exact Git commit SHA and clean working tree before running:
- `CodeAnalyzer`: parses `src/click/*.py` one file at a time with Python's `ast` module, extracting classes, methods, functions, line counts, and `__all__` exports without loading the entire repository into memory.
- `TestAnalyzer`: indexes `tests/test_*.py` (43 test files) and their imported Click modules to automatically map relevant regression test files (`pass_to_pass.json`) for each task.

## 6. AI-Based Feature Discovery & Substantive Diversity
`FeatureDiscoveryEngine` (`app/analyzer/feature_discovery.py`) ensures the five selected tasks are genuinely new and substantively different:
1. Prompts the LLM for `>= 12` candidate features grounded in `RepositoryAnalysis.compact_context()`.
2. Verifies novelty by checking proposed `new_symbols` against the baseline symbol table (`collect_baseline_symbols`).
3. Deduplicates by normalized title and symbol overlap, then ranks by target complexity.
4. Selects and verifies five distinct features across different Click subsystems (`testing.py`, `termui.py` pre-conversion filtering, `termui.py` post-conversion predicate loops, `utils.py`/`core.py` stream lifecycle hooks, and `_termui_impl.py` progress bar ETA smoothing/tokens).

## 7. Task Generation Methodology
- `TaskGenerator` (`app/generator/task_generator.py`) expands each selected candidate into a structured `TaskSpec` with objective, requirements, expected behavior, acceptance criteria, edge cases, target modules, and constraints.
- `InstructionGenerator` (`app/generator/instruction_generator.py`) renders `instruction.md` without exposing `solution.patch`, `solve.sh`, or hidden test paths.
- `TaskQualityChecker` (`app/generator/task_quality.py`) statically enforces completeness and anti-spoiler rules.

## 8. Test Generation
`TestGenerator` (`app/generator/test_generator.py`) generates `tests/test_feature.py` using bounded excerpts of only the task's target modules, maps relevant regression test files into `pass_to_pass.json`, and verifies in an isolated Git worktree that:
- Feature tests **fail** on unmodified Click `8.5.1`.
- Selected regression tests **pass** on unmodified Click `8.5.1`.

## 9. Reference Solution Generation
`SolutionGenerator` (`app/generator/solution_generator.py`) requests minimal verbatim search-and-replace edits (`edits`), applies them inside an isolated `git worktree` at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, runs both feature and regression tests via `.venv-click`, generates a unified diff (`PatchManager`), and verifies `git apply --check` on a fresh baseline worktree. If an attempt fails, error feedback is passed to up to 3 retry attempts; if still failing, the candidate is rejected and the next ranked candidate is promoted.

## 10. Harbor Integration & Task Packaging
`HarborPackageBuilder` (`app/harbor/package_builder.py`) outputs Harbor `0.25.0` packages (`schema_version = "1.4"`) with LF line endings:
- `task.toml` with `verifier.environment_mode = "separate"`
- `environment/Dockerfile` (`python:3.12-slim`, pinned Click SHA, `pytest==9.2.0`)
- `solution/solve.sh` + `solution/solution.patch` (mounted only for `OracleAgent`)
- `tests/test.sh` + `tests/test_feature.py` + `fail_to_pass.json` + `pass_to_pass.json` (mounted only for `Evaluator`, writing `1` or `0` to `/logs/verifier/reward.txt`)

## 11. Validation Strategy
1. **Static & Local Verification (Completed):** `TaskQualityChecker`, `git apply --check`, baseline fail-to-pass, post-solution pass-to-pass, and `harbor lint`.
2. **Containerized Verification (Pending Docker):** `harbor run -p <task_dir> -a nop -k 1 ...` (`reward = 0.0`) and `harbor run -p <task_dir> -a oracle -k 1 ...` (`reward = 1.0`).

## 12. Technical Decisions
- **Search-and-replace edits over full-file rewrites:** Prevents truncation on large files like `src/click/core.py` (3,825 lines).
- **Sequential execution & bounded AST reading:** Keeps peak memory well within the host's `3.81 GB` RAM.
- **Provider-independent `litellm` client:** Configured via `.env` (`LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`) with `drop_params=True`, retries, and secret redaction.

## 13. Limitations & Future Improvements
- **Local Docker unavailable:** Host has `3.81 GB` RAM and no Docker Engine; container-based `nop`/`oracle` validation must run on a Docker-enabled host.
- **Future improvements:** Add AST-based mutation testing on generated patches and automated `harbor run` execution on a Linux CI runner.
