# Progress Bar ETA Smoothing and Custom Format Tokens

**Task ID:** `task_005`  
**Target Repository:** `https://github.com/pallets/click.git` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)

## Feature Objective

Extend Click's ProgressBar implementation in src/click/_termui_impl.py and src/click/termui.py to support customizable ETA calculation smoothing and user-defined format tokens via format string templates.

## Requirements

- Add an `eta_smoothing` parameter to the `ProgressBar` constructor and the `click.progressbar` helper function, with a default value preserving current behavior.
- Implement exponential smoothing or a configurable moving average factor for ETA calculations in `ProgressBar` to prevent erratic jumps in remaining time estimates.
- Add a class method or instance registration mechanism `ProgressBar.register_token(name, func)` allowing users to define custom format tokens usable within format string templates.
- Update `ProgressBar` formatting logic to resolve custom registered tokens alongside standard tokens (e.g., %(bar)s, %(eta)s).

## Expected Behavior

- When `eta_smoothing` is set between 0.0 and 1.0, ETA calculations smoothly blend current speed estimates with historical rates.
- Users can invoke `ProgressBar.register_token("custom_token", lambda pb: ...)` to inject dynamic values into progress bar formatting strings.
- The `click.progressbar` function accepts `eta_smoothing` as an argument and passes it directly to the underlying `ProgressBar` instance.
- Existing progress bar usages without custom tokens or explicit smoothing continue to function identically.

## Acceptance Criteria

- Passing `eta_smoothing=0.5` to `click.progressbar` correctly sets the smoothing attribute on the `ProgressBar` instance.
- Registering a custom token via `ProgressBar.register_token` successfully evaluates the callback during render cycles and replaces the token in the format string.
- All existing tests in `tests/test_termui.py` pass without regression.
- New unit tests covering custom tokens and smoothing factor configurations pass successfully.

## Edge Cases & Error Handling

- Handling invalid `eta_smoothing` values (e.g., negative numbers or values greater than 1.0) by raising a `ValueError`.
- Handling conflicting or duplicate token registrations gracefully (e.g., overwriting or raising an appropriate exception).
- Ensuring custom token callbacks that raise exceptions do not crash the entire progress bar render loop, or fail cleanly with informative traceback/logging.

## Relevant Source Modules

- `src/click/_termui_impl.py`
- `src/click/termui.py`

## Constraints

- Maintain complete backward compatibility with existing Click 8.5.1 progress bar APIs and default formatting behaviors.
- Adhere strictly to Python >=3.10 type hint standards and codebase coding style conventions.

## Implementation Guidance

['Examine `ProgressBar.__init__` in `src/click/_termui_impl.py` to see how ETA and formatting strings are currently processed and rendered.', 'Introduce a class-level or instance-level dictionary for custom tokens within `ProgressBar`, and update the format string rendering method to check this dictionary.', 'Modify the ETA calculation logic to apply the smoothing factor when updating remaining time estimates.', 'Expose `eta_smoothing` in `click.progressbar` in `src/click/termui.py` to forward the argument to `ProgressBar`.']
