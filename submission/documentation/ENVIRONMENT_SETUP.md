# Environment Setup — Innodata AI Hackathon (Coding Task Factory)

## 1. Selected Repository & Baseline

- **Repository:** `https://github.com/pallets/click.git`
- **Baseline Version:** Click `8.5.1`
- **Verified Commit SHA:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (detached HEAD, clean working tree)
- **Repository Path:** `upstream/click/`

## 2. System & Software Inventory

| Component | Status / Version |
|---|---|
| Operating System | Microsoft Windows 10 Home Single Language (10.0.19045, 64-bit) |
| Total / Free RAM | 3.81 GB total / ~0.32 GB free at inspection |
| Disk Space (C:) | 207.69 GB free / 268.46 GB used |
| System Python | Python 3.10.11 (`C:\Users\HP PAVILION\AppData\Local\Programs\Python\Python310\python.exe`) |
| Python 3.12+ (via `uv`) | Python 3.12.15 (`C:\Users\HP PAVILION\AppData\Roaming\uv\python\cpython-3.12.15-windows-x86_64-none\python.exe`) |
| Git | `git version 2.47.1.windows.2` |
| pip (system / venv) | `pip 25.3` (system) / `pip 26.3` (`.venv-click`, `.venv-factory`) |
| WSL2 | Available (`Default Distribution: Ubuntu`, `Default Version: 2`) |
| Docker / Docker Compose | Not installed (skipped) |
| Harbor `0.25.*` | **Incomplete / Skipped** (dependency install timed out/stalled at final package; see Section 6) |

## 3. Isolated Python Environments

Both virtual environments were created using Python 3.12.15:

- **Click Environment:** `.venv-click\`
  ```powershell
  & "C:\Users\HP PAVILION\AppData\Roaming\uv\python\cpython-3.12.15-windows-x86_64-none\python.exe" -m venv .venv-click
  .\.venv-click\Scripts\python.exe -m pip install --upgrade pip
  .\.venv-click\Scripts\python.exe -m pip install -e .\upstream\click pytest
  ```
- **Task Factory Environment:** `.venv-factory\`
  ```powershell
  & "C:\Users\HP PAVILION\AppData\Roaming\uv\python\cpython-3.12.15-windows-x86_64-none\python.exe" -m venv .venv-factory
  .\.venv-factory\Scripts\python.exe -m pip install --upgrade pip
  ```

## 4. Click Installation & Baseline Pytest Results

- **Installation Method:** Editable install (`pip install -e .\upstream\click pytest`) per `upstream/click/pyproject.toml` (`[dependency-groups] tests = ["pytest"]`).
- **Command Run:** `.\.venv-click\Scripts\python.exe -m pytest` (from `upstream/click/`)
- **Results:**
  - **Collected:** 33,459 items (`31,000 deselected` by `addopts = "-m 'not stress'"` in `pyproject.toml`, `2,459 selected`)
  - **Passed:** 2,356
  - **Failed:** 0
  - **Skipped:** 102
  - **Xfailed:** 1
  - **Execution Time:** 24.21s
  - **Exit Code:** 0

## 5. Docker Status

Docker Desktop / Docker Engine is **not installed** on this machine (`docker` and `docker compose` commands are unavailable). Docker verification was skipped.

### Official Windows Installation Instructions (if needed later)
1. Ensure WSL 2 is enabled (already available on this machine: `Ubuntu`, WSL version 2).
2. Download Docker Desktop for Windows from https://docs.docker.com/desktop/setup/install/windows-install/
3. Run the installer with Administrator privileges and select **Use WSL 2 instead of Hyper-V**.
4. Restart Windows if prompted, launch Docker Desktop, and verify with:
   ```powershell
   docker --version
   docker compose version
   docker info
   ```
> **Note:** This machine has 3.81 GB total RAM, which is below Docker Desktop's recommended 4+ GB minimum. Running containerized Harbor evaluations on a Linux cloud VM is recommended.

## 6. Outstanding Setup Requirements

1. **Complete Harbor `0.25.*` installation in `.venv-factory`:**
   - `pip install "harbor==0.25.*"` stalled during the final `Installing collected packages` step and was cancelled.
   - All Harbor transitive dependencies (`python-dotenv`, `pydantic`, `jsonschema`, `rich`, `typer`, `jinja2`, `litellm`, etc.) are already installed in `.venv-factory`, but `harbor` itself is not yet installed.
   - Retry with `--no-deps` or `uv pip install`:
     ```powershell
     .\.venv-factory\Scripts\python.exe -m pip install "harbor==0.25.*"
     .\.venv-factory\Scripts\harbor.exe --version
     ```
2. **Install `pytest` in `.venv-factory`:**
   ```powershell
   .\.venv-factory\Scripts\python.exe -m pip install pytest
   ```
3. **Configure API credentials:**
   - Copy `task-factory\.env.example` to `task-factory\.env` and populate `LLM_PROVIDER`, `LLM_MODEL`, and `LLM_API_KEY`.
4. **Docker (optional locally / recommended on Linux cloud VM):**
   - Required when running Harbor container evaluations.
