import pytest
import click
from click.testing import CliRunner


def test_prompt_predicate_success() -> None:
    @click.command()
    def cli() -> None:
        val = click.prompt(
            "Enter even number",
            type=int,
            predicate=lambda x: x % 2 == 0,
        )
        click.echo(f"Success: {val}")

    runner = CliRunner()
    result = runner.invoke(cli, input="3\n4\n")
    assert result.exit_code == 0
    assert "Success: 4" in result.output


def test_prompt_predicate_custom_retry_message() -> None:
    @click.command()
    def cli() -> None:
        val = click.prompt(
            "Enter positive",
            type=int,
            predicate=lambda x: x > 0,
            retry_message="Must be greater than zero!",
        )
        click.echo(f"Valid: {val}")

    runner = CliRunner()
    result = runner.invoke(cli, input="-5\n10\n")
    assert result.exit_code == 0
    assert "Must be greater than zero!" in result.output
    assert "Valid: 10" in result.output


def test_prompt_predicate_default_retry_message() -> None:
    @click.command()
    def cli() -> None:
        val = click.prompt(
            "Enter positive",
            type=int,
            predicate=lambda x: x > 0,
        )
        click.echo(f"Valid: {val}")

    runner = CliRunner()
    result = runner.invoke(cli, input="-1\n5\n")
    assert result.exit_code == 0
    assert "Error: Invalid input." in result.output or "Error" in result.output
    assert "Valid: 5" in result.output


def test_prompt_predicate_with_default_value() -> None:
    @click.command()
    def cli() -> None:
        # Default value 2 should bypass predicate if user presses enter immediately,
        # or if user inputs invalid then valid, predicate checks user input.
        val = click.prompt(
            "Enter even",
            type=int,
            default=2,
            predicate=lambda x: x % 2 == 0,
        )
        click.echo(f"Result: {val}")

    runner = CliRunner()
    # Pressing enter directly accepts the default 2 without evaluating predicate against something invalid
    result = runner.invoke(cli, input="\n")
    assert result.exit_code == 0
    assert "Result: 2" in result.output


def test_prompt_predicate_exception_propagation() -> None:
    @click.command()
    def cli() -> None:
        def raising_predicate(x):
            if x == 42:
                raise ValueError("Custom error in predicate")
            return True

        click.prompt("Number", type=int, predicate=raising_predicate)

    runner = CliRunner()
    result = runner.invoke(cli, input="42\n")
    assert result.exit_code != 0
    assert isinstance(result.exception, ValueError)
