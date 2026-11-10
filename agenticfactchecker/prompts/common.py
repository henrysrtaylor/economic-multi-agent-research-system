"""Common reusable functions for prompts."""

from pathlib import Path


def load_prompt(name: str) -> str:
    """Load md prompts as text."""
    return (Path(__file__).parent / f"{name}.md").read_text(encoding="utf-8")
