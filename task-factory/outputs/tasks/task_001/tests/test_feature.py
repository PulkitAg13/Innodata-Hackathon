from __future__ import annotations

import os
import pytest

import click
from click.testing import CliRunner, VirtualFileSystem, SandboxContext


def test_symbols_importable():
    assert VirtualFileSystem is not None
    assert SandboxContext is not None
    assert hasattr(CliRunner, "isolated_filesystem_vfs")


def test_vfs_basic_operations():
    vfs = VirtualFileSystem()
    
    # Test directory creation and listing
    vfs.mkdir("dir1")
    assert "dir1" in vfs.listdir("")
    
    # Test file write and read
    vfs.write_bytes("dir1/hello.txt", b"hello virtual world")
    assert vfs.read_bytes("dir1/hello.txt") == b"hello virtual world"
    
    # Test file deletion
    vfs.delete("dir1/hello.txt")
    assert "hello.txt" not in vfs.listdir("dir1")


def test_vfs_edge_cases_and_exceptions():
    vfs = VirtualFileSystem()
    
    # Non-existent path read/write
    with pytest.raises(FileNotFoundError):
        vfs.read_bytes("nonexistent.txt")
        
    with pytest.raises(FileNotFoundError):
        vfs.delete("nonexistent.txt")
        
    # Duplicate creation attempts
    vfs.mkdir("mydir")
    with pytest.raises(FileExistsError):
        vfs.mkdir("mydir")
        
    vfs.write_bytes("mydir/file.txt", b"content")
    with pytest.raises(FileExistsError):
        vfs.write_bytes("mydir/file.txt", b"other")


def test_sandbox_context_and_env():
    vfs = VirtualFileSystem()
    vfs.write_bytes("config.ini", b"[settings]\ndebug=true")
    
    old_val = os.environ.get("CLICK_TEST_ENV")
    try:
        with SandboxContext(vfs, env={"CLICK_TEST_ENV": "active"}) as sandbox:
            assert os.environ["CLICK_TEST_ENV"] == "active"
            assert sandbox.vfs is vfs
        # Environment should be restored on exit
        assert os.environ.get("CLICK_TEST_ENV") == old_val
    finally:
        if old_val is None:
            os.environ.pop("CLICK_TEST_ENV", None)
        else:
            os.environ["CLICK_TEST_ENV"] = old_val


def test_cli_runner_isolated_filesystem_vfs():
    @click.command()
    @click.option("--filename", default="test.txt")
    def cli(filename):
        # Write and read using standard open or click utilities within isolated VFS
        with open(filename, "w") as f:
        
            f.write("vfs content")
        
        with open(filename, "r") as f:
            click.echo(f.read())
            
    runner = CliRunner()
    with runner.isolated_filesystem_vfs() as (sandbox, vfs):
        result = runner.invoke(cli, ["--filename", "output.txt"])
        assert result.exit_code == 0
        assert "vfs content" in result.output
        assert "output.txt" in vfs.listdir("")
        assert vfs.read_bytes("output.txt") == b"vfs content"
