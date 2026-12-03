from __future__ import annotations

import pytest
import click
from click.testing import CliRunner
from click.utils import open_file, _LazyFile, _KeepOpenFile


def test_open_file_on_close_callback(tmp_path) -> None:
    path = tmp_path / "test.txt"
    called_with = []

    def my_callback(stream):
        called_with.append(stream)

    with open_file(path, "w", on_close=my_callback) as f:
        f.write("hello")
        assert len(called_with) == 0

    assert len(called_with) == 1
    assert called_with[0] is not None


def test_open_file_stdin_keep_open_file(monkeypatch) -> None:
    called_with = []

    def my_callback(stream):
        called_with.append(stream)

    # Simulate '-' stream opening
    with open_file("-", "r", on_close=my_callback) as f:
        assert isinstance(f, _KeepOpenFile)
        assert len(called_with) == 0

    assert len(called_with) == 1


def test_open_file_already_closed_does_not_retrigger(tmp_path) -> None:
    path = tmp_path / "test.txt"
    call_count = 0

    def my_callback(stream):
        nonlocal call_count
        call_count += 1

    f = open_file(path, "w", on_close=my_callback)
    f.write("content")
    f.close()
    assert call_count == 1

    # Second close should not invoke callback again
    f.close()
    assert call_count == 1


def test_context_register_stream_cleanup() -> None:
    execution_order = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.register_stream_cleanup(lambda: execution_order.append("first"))
        ctx.register_stream_cleanup(lambda: execution_order.append("second"))

    runner = CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0

    # Standard context manager / stack LIFO order expected
    assert execution_order == ["second", "first"]


def test_context_cleanup_on_exception_robustness() -> None:
    execution_order = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        def failing_cleanup():
            execution_order.append("fail")
            raise RuntimeError("cleanup error")

        ctx.register_stream_cleanup(failing_cleanup)
        ctx.register_stream_cleanup(lambda: execution_order.append("success"))

    runner = CliRunner()
    result = runner.invoke(cli)
    # Subsequent cleanups should still run even if one raises an exception
    assert "success" in execution_order
    assert "fail" in execution_order


def test_context_destruction_without_stream_closure() -> None:
    cleaned_up = False

    @click.command()
    @click.pass_context
    def cli(ctx):
        nonlocal cleaned_up
        ctx.register_stream_cleanup(lambda: setattr(sys_mod_ref(), "cleaned_up", True))

    # Helper or simple scope check
    # Let's use a local nonlocal flag directly
    triggered = False

    @click.command()
    @click.pass_context
    def cli2(ctx):
        nonlocal triggered
        ctx.register_stream_cleanup(lambda: nonlocal_set())

    def nonlocal_set():
        nonlocal triggered
        triggered = True

    runner = CliRunner()
    runner.invoke(cli2)
    assert triggered is True
