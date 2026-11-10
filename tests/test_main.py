"""Tests for the example load_prompt."""

from agenticfactchecker.prompts.common import load_prompt


def test_load_prompts_function() -> None:
    """
    Test the load_prompt function with example input.
    """
    assert isinstance(load_prompt("factchecker"), str)
