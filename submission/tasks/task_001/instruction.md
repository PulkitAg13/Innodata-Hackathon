# CliRunner Virtual Filesystem and Environment Sandbox

**Task ID:** `task_001`  
**Target Repository:** `https://github.com/pallets/click.git` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)

## Feature Objective

Enhance `CliRunner` in `src/click/testing.py` to support an in-memory virtual filesystem context and mock registry views via new symbols `VirtualFileSystem`, `SandboxContext`, and `CliRunner.isolated_filesystem_vfs`.

## Requirements

- Implement the `VirtualFileSystem` class to provide an in-memory hierarchical file and directory storage mechanism supporting standard file operations (read, write, delete, list).
- Implement the `SandboxContext` class as a context manager that encapsulates the active virtual filesystem and environment variable overrides during test execution.
- Add `CliRunner.isolated_filesystem_vfs` method to instantiate and enter a `SandboxContext`, allowing commands relying on file I/O to execute entirely within the virtual filesystem.
- Ensure seamless integration with Click's existing file opening utilities and `CliRunner` execution flow without disrupting physical disk tests.

## Expected Behavior

- `VirtualFileSystem` simulates directory structures, file creation, reading, writing, and deletion in memory.
- `SandboxContext` overrides active environment variables and routes virtual path operations transparently when active.
- `CliRunner.isolated_filesystem_vfs()` acts as a context manager yielding the sandbox or virtual filesystem object while isolating state changes.

## Acceptance Criteria

- New symbols `VirtualFileSystem`, `SandboxContext`, and `CliRunner.isolated_filesystem_vfs` are successfully exported in `src/click/testing.py` and importable from `click.testing`.
- Tests utilizing `isolated_filesystem_vfs` can create, modify, and read files completely in-memory without creating temporary files or directories on the host operating system disk.
- All existing `test_testing.py` suite tests pass successfully with zero regressions.

## Edge Cases & Error Handling

- Handling attempts to read or write non-existent paths within the virtual filesystem by raising appropriate `FileNotFoundError` or `IsADirectoryError` exceptions.
- Handling duplicate file or directory creation attempts within the virtual filesystem.
- Restoring original environment variables and filesystem states reliably upon exiting `SandboxContext`, even if exceptions occur during command execution.

## Relevant Source Modules

- `src/click/testing.py`

## Constraints

- Maintain 100% backward compatibility with existing `CliRunner` methods and standard `isolated_filesystem` behavior.
- Do not break any public APIs or internal testing helpers in `src/click/testing.py`.
- Adhere strictly to Python >=3.10 typing and style conventions.

## Implementation Guidance

['Design `VirtualFileSystem` using an internal tree or dictionary structure mapping path strings to file metadata and content buffers.', 'Design `SandboxContext` to hook into standard library file operations or provide path translation helpers used by `CliRunner` execution hooks.', 'Ensure thread safety or clean state resets for each runner invocation to prevent test pollution.']
