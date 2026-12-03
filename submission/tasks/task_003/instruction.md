# Interactive Prompt Retries with Custom Predicate Functions

**Task ID:** `task_003`  
**Target Repository:** `https://github.com/pallets/click.git` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)

## Feature Objective

Extend click.termui.prompt to support optional 'predicate' and 'retry_message' parameters, allowing automated validation loops and custom error messaging when user input fails domain-specific checks.

## Requirements

- Modify click.termui.prompt signature to accept 'predicate: t.Optional[t.Callable[[t.Any], bool]] = None' and 'retry_message: t.Optional[str] = None'.
- Ensure that when a predicate is provided, the converted input value is passed to the predicate function after successful type conversion and presence validation.
- If the predicate function returns False, prompt the user again for input and display the 'retry_message' if specified, or a sensible default message if omitted.
- Maintain complete backward compatibility with existing usages of click.termui.prompt where predicate and retry_message are not specified.

## Expected Behavior

- Prompt accepts input, performs type conversion, and then evaluates the predicate on the converted value.
- If predicate evaluates to True, prompt successfully returns the converted value.
- If predicate evaluates to False, echo the retry message to the output stream and re-prompt the user.
- If retry_message is None, use a clean fallback error or re-display the prompt loop naturally until validation succeeds.

## Acceptance Criteria

- Passing a lambda or callable predicate to click.prompt successfully rejects invalid values and accepts valid values upon retry.
- Custom retry_message strings are correctly printed to the output stream upon predicate failure.
- All existing test suites in tests/test_termui.py pass without modification.
- New unit tests covering predicate validation success, failure with custom retry messages, and fallback behaviors are successfully added and executed.

## Edge Cases & Error Handling

- Predicate raises an exception: decide whether it propagates or gets caught (should propagate or be handled gracefully as invalid input depending on design, preferably propagate standard user exceptions or treat as invalid input). Let's specify that predicate exceptions propagate normally unless standard behavior dictates otherwise, but normal return values of False trigger the retry loop.
- Empty input with default values: predicate should only be evaluated on non-default or successfully converted values.
- Abort (Ctrl+C / EOF) during retry loops must still raise Abort or EOFError correctly.

## Relevant Source Modules

- `src/click/termui.py`
- `src/click/_termui_impl.py`

## Constraints

- Must preserve 100% backward compatibility for all existing public APIs.
- Must adhere to Python 3.10+ type hinting standards used across the codebase.
- No modifications allowed to core parser or decorators unless strictly required for termui prompt integration.

## Implementation Guidance

Locate the prompt function inside src/click/termui.py. Examine how value conversion, value validation, and retry loops are currently implemented. Inject the predicate check immediately after type conversion and validation pass, wrapping the input loop in a conditional retry structure that prints the retry_message when predicate(value) returns False.
