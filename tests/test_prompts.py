"""Tests for prompts sub module."""

from agenticfactchecker.prompts.common import load_prompt


def test_load_prompts_function() -> None:
    """
    Test the load_prompt function with example input.
    """
    assert isinstance(load_prompt("orchestrator"), str)
    assert isinstance(load_prompt("world_bank"), str)
    assert isinstance(load_prompt("critic"), str)
