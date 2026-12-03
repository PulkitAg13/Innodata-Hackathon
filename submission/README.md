# Innodata AI Hackathon — Coding Task Factory

Track 1: Automated AI Coding Task Factory targeting **Click 8.5.1** (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) and **Harbor 0.25.0**.

## Project Layout

```text
Innodata-Hackathon/
├── upstream/click/                 # Clean Click 8.5.1 baseline (detached HEAD)
├── task-factory/                   # Automated task-generation & Harbor packaging system
│   ├── app/
│   │   ├── analyzer/               # Repository, AST code, test, and feature discovery
│   │   ├── generator/              # Task specs, instructions, tests, solutions, quality checks
│   │   ├── harbor/                 # Harbor 0.25.0 adapter, package builder, validator
│   │   ├── llm/                    # Provider-independent litellm client & prompts
│   │   ├── git/                    # Safe Git worktree & unified patch manager
│   │   ├── reporting/              # Metrics & JSON/Markdown report generator
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/                      # Task-factory unit & integration tests
│   ├── run.py
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── .env.example
├── documentation/
│   ├── ENVIRONMENT_SETUP.md        # Environment inventory & baseline verification
│   └── TECHNICAL_ARCHITECTURE.md   # Architecture, Harbor 0.25.0 spec, & walkthrough
├── .venv-click/                    # Isolated Python 3.12.15 venv for Click baseline
└── .venv-factory/                  # Isolated Python 3.12.15 venv for Task Factory + Harbor 0.25.0
```

## Documentation

- [Environment Setup](documentation/ENVIRONMENT_SETUP.md)
- [Technical Architecture & Walkthrough](documentation/TECHNICAL_ARCHITECTURE.md)
- [Task Factory Usage](task-factory/README.md)
