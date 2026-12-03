# Stream Lifecycle Event Hooks and Auto-Cleanup Handlers

**Task ID:** `task_004`  
**Target Repository:** `https://github.com/pallets/click.git` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)

## Feature Objective

Add stream lifecycle callback hooks to `open_file` and context management to execute custom cleanup, flushing, or custom teardown functions when CLI file streams are closed upon command completion or context destruction.

## Requirements

- Extend `open_file` in `src/click/utils.py` (and underlying stream wrappers like `_LazyFile` and `_KeepOpenFile` if appropriate) to accept an optional callback or hook argument `on_close` executed when the stream is closed.
- Add a `register_stream_cleanup(callback)` method to the `Context` class in `src/click/core.py` that automatically invokes registered cleanup handlers during context teardown or stream closure.
- Ensure exceptions raised inside cleanup hooks are appropriately handled or propagated without masking primary command execution errors unless desired by user configuration.
- Maintain complete backward compatibility with existing usages of `open_file` and `Context`.

## Expected Behavior

- When a file stream created or wrapped via `open_file` is closed, any associated `on_close` callable is invoked with the stream object as its argument.
- When `Context.register_stream_cleanup` is called with a callable, that callable is stored within the context state and executed when the context exits or finalizes stream cleanup.
- Multiple cleanups can be registered on a single context and are executed in LIFO (last-in, first-out) order or FIFO depending on design, matching standard context manager exit behaviors.

## Acceptance Criteria

- Unit tests verify that `open_file(..., on_close=my_callback)` successfully invokes `my_callback(stream)` upon stream closure.
- Unit tests verify that `ctx.register_stream_cleanup(my_callback)` triggers `my_callback` when the context is torn down.
- All existing test suites in Click pass without regressions.

## Edge Cases & Error Handling

- Cleanup hook raising an exception: should be handled robustly so subsequent cleanup hooks still run (similar to context managers or standard teardown logic).
- Stream already closed: calling close multiple times should not re-trigger the `on_close` hook.
- Context destruction without stream closure: context cleanup handlers should execute during context finalization.

## Relevant Source Modules

- `src/click/utils.py`
- `src/click/core.py`

## Constraints

- Must preserve backward compatibility with all existing public APIs of `open_file` and `Context`.
- Must adhere to Python 3.10+ type hinting and coding style conventions.
- No external dependencies added.

## Implementation Guidance

['Examine how `_LazyFile` and `_KeepOpenFile` handle file closing and proxy resource management in `src/click/utils.py`.', 'Integrate the `on_close` hook inside the close method of stream wrappers returned by `open_file`.', 'In `src/click/core.py`, extend `Context.__init__` or add an internal list attribute to track registered cleanup callables, ensuring they are called during `Context.close()` or context exit.']
