# Interactive Prompt Auto-Correction Filter

**Task ID:** `task_002`  
**Target Repository:** `https://github.com/pallets/click.git` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)

## Feature Objective

Enhance Click's terminal prompt functionality (`click.prompt`) with an intelligent fuzzy-matching auto-correction mechanism that suggests valid alternatives or hints when user input fails choice validation or custom regex checks.

## Requirements

- Implement `suggest_similar_input(user_input, choices, max_sug=3)` in `src/click/_termui_impl.py` or `src/click/termui.py` to calculate string similarity (e.g. using standard library libraries or Levenshtein distance principles available) and return close matches.
- Implement `PromptAutoCorrection` class or helper structure to manage correction suggestions and formatting during interactive prompt retry loops.
- Integrate suggestion hints directly into the error messaging or re-prompt flow when `click.prompt` receives invalid input against specified `type=click.Choice(...)` or validation filters.
- Provide a parameter/flag (e.g., `auto_correction=True` by default or opt-in via prompt settings) to control whether suggestions are displayed.
- Ensure all existing prompt unit tests in `tests/test_termui.py` pass without regression.

## Expected Behavior

- When a user enters a misspelled choice (e.g., 'aple' instead of 'apple') during a `click.prompt(..., type=click.Choice(['apple', 'banana', 'orange']))`, Click prints an error message indicating invalid input and appends a suggestion hint: 'Did you mean "apple"?'.
- If multiple close matches exist up to `max_sug`, list them clearly in the prompt error feedback.
- If no choices are defined (e.g., standard regex or custom value_proc validation), but string edit distance is small against historical or known patterns, or if general validation fails, gracefully fall back to standard re-prompting without throwing unexpected exceptions.
- Maintains standard prompt behavior when input is correct on the first attempt, requiring no extra user actions.

## Acceptance Criteria

- Unit tests in `tests/test_termui.py` specifically verify that `suggest_similar_input` accurately ranks strings by similarity.
- Integration tests confirm that running `click.prompt` with choices and incorrect input displays the 'Did you mean...' suggestion string in the terminal output stream.
- Disabling auto-correction via prompt parameters suppresses suggestion hints.
- All existing tests across the entire test suite pass successfully.

## Edge Cases & Error Handling

- Empty user input or whitespace-only input where no valid fuzzy match can be reasonably computed.
- User input exceeding maximum character length differences where similarity scores would evaluate to zero or meaningless results.
- Case sensitivity handling: matching should be robust against casing variations (e.g., 'Apple' vs 'apple').
- Disjoint sets where no choices share common substrings or prefixes, ensuring suggestions are omitted rather than displaying arbitrary low-confidence matches.

## Relevant Source Modules

- `src/click/termui.py`
- `src/click/_termui_impl.py`

## Constraints

- Maintain full backward compatibility with existing `click.prompt` signatures and behavior.
- Do not introduce heavy external third-party dependencies; rely on standard library modules (like `difflib`) for fuzzy string matching.
- Strict adherence to Python >= 3.10 typing standards and Click's internal code style.

## Implementation Guidance

["Leverage Python's built-in `difflib.get_close_matches` inside `suggest_similar_input` for efficient and lightweight string similarity scoring.", 'Modify the validation loop inside `click.prompt` where `BadParameter` or validation exceptions are caught to inspect choice parameters and invoke the auto-correction mechanism.', "Format suggestion messages consistently with Click's existing terminal styling and error output conventions."]
