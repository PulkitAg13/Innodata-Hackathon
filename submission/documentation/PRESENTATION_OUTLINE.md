# Presentation Outline — AI-Powered Automated Coding Task Factory
**Innodata AI Hackathon — Track 1**

---

## Slide 1: Title & Team Introduction
- **Title:** Automated AI Coding Task Factory for Harbor `0.25.0`
- **Track:** Innodata AI Hackathon — Track 1: Coding Task Factory
- **Target Baseline:** Pallets Click `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)

## Slide 2: Problem Statement
- Evaluating coding agents requires realistic, non-trivial feature tasks with isolated tests, clean reference patches, and reproducible container environments.
- Manual task authoring does not scale and risks subtle test leakage, flaky baselines, or invalid patches.

## Slide 3: Proposed Solution
- A modular Python **Coding Task Factory** that automates repository analysis, novel feature discovery, task/test/solution generation, isolated Git worktree verification, and Harbor `0.25.0` packaging.

## Slide 4: System Architecture
- **Analyzers:** AST-based `CodeAnalyzer`, `TestAnalyzer`, `RepositoryAnalyzer` (memory-light, file-by-file).
- **Discovery:** `FeatureDiscoveryEngine` (12+ candidates, baseline symbol novelty check, deduplication).
- **Generators:** `TaskGenerator`, `InstructionGenerator`, `TestGenerator`, `SolutionGenerator`, `TaskQualityChecker`.
- **Harbor Layer:** `HarborPackageBuilder`, `HarborAdapter` (`0.25.0`), `HarborValidator`.

## Slide 5: AI Task-Generation Workflow
- Sequential pipeline (designed for `3.81 GB` RAM):
  1. Verify baseline commit & run AST/test analysis
  2. Discover 12+ candidates & select top 5 distinct features
  3. Generate `instruction.md` (anti-spoiler checked) & `test_feature.py`
  4. Verify baseline fail-to-pass & regression pass-to-pass
  5. Generate reference edits in isolated worktree, verify all tests pass, & verify `git apply --check`
  6. Package for Harbor `0.25.0` & run `harbor lint`

## Slide 6: Five Generated Task Examples
1. `task_001`: **CliRunner Virtual Filesystem and Environment Sandbox** (`testing.py`)
2. `task_002`: **Interactive Prompt Auto-Correction Filter** (`termui.py`, `_termui_impl.py`)
3. `task_003`: **Interactive Prompt Retries with Custom Predicate Functions** (`termui.py`)
4. `task_004`: **Stream Lifecycle Event Hooks and Auto-Cleanup Handlers** (`utils.py`, `core.py`)
5. `task_005`: **Progress Bar ETA Smoothing and Custom Format Tokens** (`_termui_impl.py`, `termui.py`)

## Slide 7: Testing & Verification Methodology
- **Baseline:** Click `8.5.1` passes `2,356` tests (`102 skipped`, `1 xfailed`, `0 failed`).
- **Fail-to-Pass:** Every task's new feature tests (5–6 tests per task) fail on unmodified Click and pass after applying `solution.patch`.
- **Pass-to-Pass:** Relevant existing Click regression suites (23–735 tests per task) pass before and after patching.

## Slide 8: Harbor `0.25.0` Integration
- Verified against installed `harbor==0.25.0` (`schema_version = "1.4"`, `verifier.environment_mode = "separate"`).
- Strict isolation: `solution/` and `tests/` are never exposed to the evaluated agent; `test.sh` writes `1` or `0` to `/logs/verifier/reward.txt`.
- All 5 tasks pass `harbor lint`.

## Slide 9: Results & Evidence
- **5 / 5** tasks generated, packaged, patch-verified (`git apply --check`), and `harbor lint` passed.
- **6 / 6** factory unit & integration tests passing.
- **Pending (No Local Docker):** `harbor run -a nop` (`0.0`) and `harbor run -a oracle` (`1.0`) await execution on a Docker-enabled host.

## Slide 10: Challenges & Limitations
- Low-RAM Windows host (`3.81 GB` RAM, no Docker Engine) required sequential execution, targeted AST excerpts, and search-and-replace patch generation.
- Transient LLM 503 spikes and JSON formatting errors were mitigated with retries, `drop_params=True`, `response_format`, and error-feedback loops.

## Slide 11: Conclusion & Future Scope
- Delivered a reproducible, provider-independent Coding Task Factory with 5 verified Click `8.5.1` tasks ready for Harbor `0.25.0`.
- **Next Step:** Execute `python task-factory/run.py --repository upstream/click --validate` on a Docker-enabled Linux VM to record live NOP (`0.0`) and Oracle (`1.0`) rewards.
