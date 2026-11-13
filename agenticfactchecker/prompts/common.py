"""Common reusable functions for prompts."""

from pathlib import Path
from string import Template


def load_prompt(name: str, **params: str) -> str:
    """Load an md prompt as text, filling in $placeholders."""
    text = (Path(__file__).parent / f"{name}.md").read_text(encoding="utf-8")
    return Template(text).safe_substitute(**params)
