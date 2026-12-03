"""Structured prompt templates for each pipeline stage."""

from __future__ import annotations

SYSTEM_ARCHITECT = (
    "You are a senior Python library architect specializing in Pallets Click. "
    "Respond ONLY with valid JSON matching the requested schema. Never include prose outside JSON."
)


def feature_discovery_prompt(repo_context: str, candidate_count: int) -> str:
    return (
        f"Analyze the following Click 8.5.1 repository summary and propose {candidate_count} "
        "genuinely NEW, realistic, non-trivial feature-development tasks.\n\n"
        "Constraints:\n"
        "- Must NOT be bug fixes, renames, or security vulnerabilities.\n"
        "- Must NOT already exist in Click 8.5.1.\n"
        "- Each candidate must target 1-2 specific Click modules and introduce clear, self-contained behavioral rules.\n"
        "- Prefer well-scoped library features (e.g., in types.py, formatting.py, utils.py, termui.py, decorators.py, parser.py, shell_completion.py, testing.py, core.py) that can be cleanly tested with CliRunner/pytest.\n"
        "- Each candidate must be distinct from the others.\n\n"
        f"Repository Context:\n{repo_context}\n\n"
        "Return JSON with key 'candidates': a list of objects each containing:\n"
        "- 'title': short feature title\n"
        "- 'summary': 2-3 sentence feature summary\n"
        "- 'target_modules': list of Click source paths (e.g., ['src/click/core.py'])\n"
        "- 'new_symbols': list of proposed parameter/method/class/function names\n"
        "- 'novelty_rationale': why this is not present in baseline Click 8.5.1\n"
        "- 'distinctiveness': how this differs from the other candidates\n"
        "- 'complexity_score': integer 1-5 (prefer 3-4)\n"
    )


def task_spec_prompt(candidate_json: str, repo_context: str, task_id: str) -> str:
    return (
        f"Expand the selected feature candidate into a complete coding task specification for {task_id}.\n\n"
        f"Candidate:\n{candidate_json}\n\n"
        f"Repository Context:\n{repo_context}\n\n"
        "Return JSON with keys:\n"
        "- 'task_id': string\n"
        "- 'title': string\n"
        "- 'feature_objective': string\n"
        "- 'requirements': list of concrete, testable requirements\n"
        "- 'expected_behavior': list of exact behavioral rules\n"
        "- 'acceptance_criteria': list of measurable acceptance criteria\n"
        "- 'edge_cases': list of edge cases and error handling rules\n"
        "- 'target_modules': list of Click source paths\n"
        "- 'constraints': list of constraints (e.g., backward compatibility, no breaking API changes)\n"
        "- 'implementation_guidance': high-level architectural guidance without giving away exact code\n"
    )


def test_generation_prompt(task_spec_json: str, relevant_module_code: str) -> str:
    return (
        "Write a pytest test file `tests/test_feature.py` that thoroughly tests the new feature.\n\n"
        f"Task Specification:\n{task_spec_json}\n\n"
        f"Relevant Baseline Source Excerpts:\n{relevant_module_code}\n\n"
        "Requirements:\n"
        "- Tests MUST FAIL on the unmodified Click 8.5.1 baseline.\n"
        "- Tests MUST PASS once the feature is correctly implemented.\n"
        "- Use Click's `CliRunner` where CLI behavior is tested. Note: `CliRunner.invoke()` captures "
        "unhandled Python exceptions in `result.exception` (not `result.output`), while `ClickException` "
        "messages appear in `result.output`.\n"
        "- Include edge-case and error-handling tests.\n\n"
        "Return JSON with keys:\n"
        "- 'test_file_path': 'tests/test_feature.py'\n"
        "- 'test_code': complete Python pytest source code\n"
        "- 'test_names': list of test function names in test_code\n"
    )


def solution_generation_prompt(
    task_spec_json: str,
    test_code: str,
    relevant_module_code: str,
    previous_error: str = "",
) -> str:
    retry_block = ""
    if previous_error:
        retry_block = (
            "\n\nPREVIOUS ATTEMPT FAILED WITH THIS ERROR — FIX IT:\n"
            f"{previous_error[:2000]}\n"
        )
    return (
        "Implement the requested Click feature cleanly against the Click 8.5.1 baseline.\n\n"
        f"Task Specification:\n{task_spec_json}\n\n"
        f"Feature Tests That Must Pass:\n{test_code}\n\n"
        f"Relevant Baseline Source:\n{relevant_module_code}"
        f"{retry_block}\n\n"
        "Return JSON with keys:\n"
        "- 'edits': list of exact search-and-replace edits: "
        "[{'path': 'src/click/...', 'old_text': '<exact verbatim snippet from baseline>', 'new_text': '<replacement snippet>'}]\n"
        "- 'new_files': optional list of brand-new files [{'path': 'src/click/...', 'content': '<file content>'}]\n"
        "- 'summary': brief summary of the implementation\n"
        "IMPORTANT: Every 'old_text' must match the baseline file verbatim (including indentation). "
        "Keep edits minimal and focused only on this feature."
    )
