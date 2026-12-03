# Task Factory

Innodata AI Hackathon — Track 1: Automated Coding Task Factory for **Click 8.5.1** (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).

## Setup

1. Activate `.venv-factory` (or invoke `..\.venv-factory\Scripts\python.exe` directly).
2. Copy `.env.example` to `.env` and set `LLM_PROVIDER`, `LLM_MODEL`, and `LLM_API_KEY`:
   ```powershell
   Copy-Item .env.example .env
   ```

## CLI Usage

```powershell
# Dry-run: verify Click commit, run AST analysis, and generate baseline report
..\.venv-factory\Scripts\python.exe run.py --repository ..\upstream\click --num-tasks 5 --dry-run

# Full pipeline (requires LLM credentials in .env; Harbor NOP/Oracle requires Docker)
..\.venv-factory\Scripts\python.exe run.py --repository ..\upstream\click --num-tasks 5

# Stage-by-stage flags
..\.venv-factory\Scripts\python.exe run.py --analyze-only
..\.venv-factory\Scripts\python.exe run.py --generate-only
..\.venv-factory\Scripts\python.exe run.py --package-only
..\.venv-factory\Scripts\python.exe run.py --validate
..\.venv-factory\Scripts\python.exe run.py --resume
```

## Testing

```powershell
..\.venv-factory\Scripts\python.exe -m pytest -v
```
