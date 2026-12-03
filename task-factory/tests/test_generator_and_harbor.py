"""Tests for TaskQualityChecker, HarborPackageBuilder, LLMClient, and CLI dry-run."""

from __future__ import annotations

from pathlib import Path

from app.config import DEFAULT_BASE_COMMIT, DEFAULT_REPO_URL, LLMConfig
from app.generator.instruction_generator import InstructionGenerator
from app.generator.solution_generator import GeneratedSolution
from app.generator.task_generator import TaskSpec
from app.generator.task_quality import TaskQualityChecker
from app.generator.test_generator import GeneratedTests
from app.harbor.harbor_adapter import HarborAdapter
from app.harbor.package_builder import HarborPackageBuilder
from app.llm.client import extract_json_payload
from app.llm.providers import LLMConfigurationError, redact_secret, resolve_litellm_model
from app.main import main


def test_llm_config_redaction_and_missing_error() -> None:
    assert redact_secret("sk-1234567890abcdef") == "sk-1...ef"
    assert redact_secret("") == "<unset>"

    cfg = LLMConfig()
    try:
        resolve_litellm_model(cfg)
        raise AssertionError("Expected LLMConfigurationError")
    except LLMConfigurationError as exc:
        assert "LLM_PROVIDER" in str(exc)


def test_extract_json_payload_fenced() -> None:
    raw = '```json\n{"candidates": [{"title": "X"}]}\n```'
    parsed = extract_json_payload(raw)
    assert parsed["candidates"][0]["title"] == "X"


def test_package_builder_and_harbor_lint(tmp_path: Path) -> None:
    spec = TaskSpec(
        task_id="task_001",
        title="Add Option Deprecation Warning",
        feature_objective="Support deprecated=True/str on click.Option to emit warnings on invocation.",
        requirements=[
            "Accept deprecated parameter on click.Option.",
            "Emit a DeprecationWarning or styled warning when the option is provided.",
        ],
        expected_behavior=[
            "If deprecated is a string, include the custom message.",
            "If deprecated is False or None, emit no warning.",
        ],
        acceptance_criteria=[
            "Option(deprecated=True) warns when invoked via CliRunner.",
            "Existing Option tests continue to pass.",
        ],
        edge_cases=["Flag options with default=False should not warn unless passed."],
        target_modules=["src/click/core.py"],
        constraints=["Preserve full backward compatibility."],
    )
    instr = InstructionGenerator.render(spec, DEFAULT_REPO_URL, DEFAULT_BASE_COMMIT)
    assert TaskQualityChecker.check_spec(spec).passed
    assert TaskQualityChecker.check_instruction(instr).passed

    tests = GeneratedTests(
        task_id="task_001",
        feature_test_filename="test_feature.py",
        feature_test_code="def test_deprecated_option():\n    assert True\n",
        fail_to_pass=["tests/test_feature.py::test_deprecated_option"],
        pass_to_pass=["tests/test_options.py"],
    )
    assert TaskQualityChecker.check_test_syntax(tests.feature_test_code).passed

    sol = GeneratedSolution(
        task_id="task_001",
        summary="Added deprecated parameter to Option.",
        patch_text="diff --git a/src/click/core.py b/src/click/core.py\n",
        modified_files=["src/click/core.py"],
    )

    builder = HarborPackageBuilder()
    pkg_dir = builder.build(
        output_root=tmp_path,
        spec=spec,
        tests=tests,
        solution=sol,
        repo_url=DEFAULT_REPO_URL,
        base_commit=DEFAULT_BASE_COMMIT,
        license_name="BSD-3-Clause",
    )

    assert (pkg_dir / "instruction.md").is_file()
    assert (pkg_dir / "task.toml").is_file()
    assert (pkg_dir / "environment" / "Dockerfile").is_file()
    assert (pkg_dir / "solution" / "solve.sh").is_file()
    assert (pkg_dir / "solution" / "solution.patch").is_file()
    assert (pkg_dir / "tests" / "test.sh").is_file()
    assert (pkg_dir / "tests" / "test_feature.py").is_file()
    assert (pkg_dir / "tests" / "fail_to_pass.json").is_file()
    assert (pkg_dir / "tests" / "pass_to_pass.json").is_file()

    harbor_bin = Path(__file__).resolve().parents[2] / ".venv-factory" / "Scripts" / "harbor.exe"
    adapter = HarborAdapter(harbor_bin if harbor_bin.is_file() else None)
    if adapter.is_harbor_available():
        lint_res = adapter.lint(pkg_dir)
        assert lint_res.returncode == 0, f"harbor lint failed: {lint_res.stdout}\n{lint_res.stderr}"


def test_cli_dry_run() -> None:
    rc = main(["--dry-run", "--num-tasks", "5"])
    assert rc == 0
