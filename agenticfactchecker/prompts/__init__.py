"""Text instructions for agents and utilities for loading prompt files."""

from pathlib import Path


def load_prompt(name: str) -> str:
    return (Path(__file__).parent / f"{name}.md").read_text(encoding="utf-8")
