# Validation Report — Coding Task Factory
**Repository:** `https://github.com/pallets/click.git` (`8.5.1`)  
**Baseline Commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`  
**Harbor Version:** `0.25.0`

---

## 1. Original Click Baseline Test Suite (`.venv-click`)
Executed `python -m pytest` inside `upstream/click/` (`addopts = "-m 'not stress'"` in `pyproject.toml`):
- **Total Selected:** 2,459 (33,459 collected, 31,000 stress tests deselected)
- **Passed:** 2,356
- **Skipped:** 102
- **Xfailed:** 1
- **Failed:** 0
- **Duration:** 24.21s

## 2. Task-Factory Unit & Integration Tests (`.venv-factory`)
Executed `python -m pytest -v` inside `task-factory/`:
- **Passed:** 6 / 6 (including live `harbor lint` on a generated package and `--dry-run`)

## 3. Per-Task Local Verification & Harbor Lint (Completed)

| Task ID | Title | Feature Tests (`fail_to_pass`) | Regression Files (`pass_to_pass`) | Baseline Feature Result | Baseline Regression Result | Post-Solution Feature Result | Post-Solution Regression Result | Patch Check (`git apply --check`) | `harbor lint` |
|---|---|---|---|---|---|---|---|---|---|
| `task_001` | CliRunner Virtual Filesystem and Environment Sandbox | 5 | 3 files | Failed (`1 error in 0.62s`) | `735 passed, 10 skipped, 30000 deselected in 8.89s` | `5 passed in 0.17s` | `735 passed, 10 skipped, 30000 deselected in 9.84s` | PASS (`8,964 B`) | **PASS** |
| `task_002` | Interactive Prompt Auto-Correction Filter | 5 | 2 files | Failed (`1 error in 0.73s`) | `269 passed, 19 skipped in 2.69s` | `5 passed in 0.30s` | `269 passed, 19 skipped in 2.57s` | PASS (`2,976 B`) | **PASS** |
| `task_003` | Interactive Prompt Retries with Custom Predicate Functions | 5 | 2 files | Failed (`5 failed in 0.37s`) | `269 passed, 19 skipped in 2.77s` | `5 passed in 0.11s` | `269 passed, 19 skipped in 2.51s` | PASS (`1,517 B`) | **PASS** |
| `task_004` | Stream Lifecycle Event Hooks and Auto-Cleanup Handlers | 6 | 5 files | Failed (`6 failed in 0.38s`) | `23 passed, 1 skipped in 0.53s` | `6 passed in 0.15s` | `23 passed, 1 skipped in 0.57s` | PASS (`6,418 B`) | **PASS** |
| `task_005` | Progress Bar ETA Smoothing and Custom Format Tokens | 6 | 2 files | Failed (`6 failed in 0.37s`) | `269 passed, 19 skipped in 2.99s` | `6 passed in 0.19s` | `269 passed, 19 skipped in 2.61s` | PASS (`3,384 B`) | **PASS** |

## 4. Docker-Based Harbor Validation (Pending — Requires Docker)
Docker Desktop / Docker Engine is not installed on the local Windows 10 host (`3.81 GB` RAM), so container-based `nop` and `oracle` runs have **not** been executed yet.

| Task ID | NOP Command (`-a nop`) | Expected Reward | Current Status | Observed Reward | Oracle Command (`-a oracle`) | Expected Reward | Current Status | Observed Reward |
|---|---|---|---|---|---|---|---|---|
| `task_001` | `harbor run -p task-factory/outputs/tasks/task_001 -a nop -k 1 -o <out> --no-delete -y` | `0.0` | `skipped_no_docker` | _Pending_ | `harbor run -p task-factory/outputs/tasks/task_001 -a oracle -k 1 -o <out> --no-delete -y` | `1.0` | `skipped_no_docker` | _Pending_ |
| `task_002` | `harbor run -p task-factory/outputs/tasks/task_002 -a nop -k 1 -o <out> --no-delete -y` | `0.0` | `skipped_no_docker` | _Pending_ | `harbor run -p task-factory/outputs/tasks/task_002 -a oracle -k 1 -o <out> --no-delete -y` | `1.0` | `skipped_no_docker` | _Pending_ |
| `task_003` | `harbor run -p task-factory/outputs/tasks/task_003 -a nop -k 1 -o <out> --no-delete -y` | `0.0` | `skipped_no_docker` | _Pending_ | `harbor run -p task-factory/outputs/tasks/task_003 -a oracle -k 1 -o <out> --no-delete -y` | `1.0` | `skipped_no_docker` | _Pending_ |
| `task_004` | `harbor run -p task-factory/outputs/tasks/task_004 -a nop -k 1 -o <out> --no-delete -y` | `0.0` | `skipped_no_docker` | _Pending_ | `harbor run -p task-factory/outputs/tasks/task_004 -a oracle -k 1 -o <out> --no-delete -y` | `1.0` | `skipped_no_docker` | _Pending_ |
| `task_005` | `harbor run -p task-factory/outputs/tasks/task_005 -a nop -k 1 -o <out> --no-delete -y` | `0.0` | `skipped_no_docker` | _Pending_ | `harbor run -p task-factory/outputs/tasks/task_005 -a oracle -k 1 -o <out> --no-delete -y` | `1.0` | `skipped_no_docker` | _Pending_ |
