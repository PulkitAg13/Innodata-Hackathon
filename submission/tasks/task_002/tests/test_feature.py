import click
import pytest
from click.testing import CliRunner
from click._termui_impl import suggest_similar_input


def test_suggest_similar_input_ranking():
    choices = ["apple", "banana", "orange", "pineapple"]
    # Exact or near matches should be accurately ranked
    matches = suggest_similar_input("aple", choices, max_sug=2)
    assert "apple" in matches
    assert len(matches) <= 2

    # Casing variations should be handled
    matches_case = suggest_similar_input("APPLE", choices)
    assert "apple" in matches_case

    # Empty or whitespace input should return empty list
    assert suggest_similar_input("", choices) == []
    assert suggest_similar_input("   ", choices) == []

    # Disjoint inputs with high distance should yield empty or no matches
    assert suggest_similar_input("xyz123456789", choices) == []


def test_prompt_choice_auto_correction_single_suggestion(runner):
    @click.command()
    def cli():
        val = click.prompt("Fruit", type=click.Choice(["apple", "banana", "orange"]))
        click.echo(f"Selected: {val}")

    # Simulate user typing 'aple' then 'apple'
    result = runner.invoke(cli, input="aple\napple\n")
    assert result.exit_code == 0
    assert 'Did you mean "apple"?' in result.output
    assert "Selected: apple" in result.output


def test_prompt_choice_auto_correction_multiple_suggestions():
    runner = CliRunner()
    @click.command()
    def cli():
        val = click.prompt("Color", type=click.Choice(["red", "read", "reed", "blue"]))
        click.echo(f"Selected: {val}")

    result = runner.invoke(cli, input="rad\nred\n")
    assert result.exit_code == 0
    assert "Did you mean" in result.output
    assert "red" in result.output


def test_prompt_auto_correction_disabled():
    runner = CliRunner()
    @click.command()
    def cli():
        val = click.prompt("Fruit", type=click.Choice(["apple", "banana"]), auto_correction=False)
        click.echo(f"Selected: {val}")

    result = runner.invoke(cli, input="aple\napple\n")
    assert result.exit_code == 0
    assert "Did you mean" not in result.output
    assert "Selected: apple" in result.output


def test_prompt_auto_correction_edge_cases():
    runner = CliRunner()
    @click.command()
    def cli():
        # Non-choice type or empty/disjoint inputs
        val = click.prompt("Number", type=int)
        click.echo(f"Selected: {val}")

    result = runner.invoke(cli, input="not-an-int\n42\n")
    assert result.exit_code == 0
    assert "Did you mean" not in result.output
    assert "Selected: 42" in result.output
