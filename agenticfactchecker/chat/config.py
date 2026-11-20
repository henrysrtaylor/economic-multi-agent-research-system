"""Typed chat configuration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ChatConfig:
    """
    Parameters for chat.
    """

    MAX_HISTORY = 20
    MAX_TOTAL_TOOL_CALLS = 50
    SHOW_THINKING = True

    # Block at or above: 2=low, 4=medium, 6=high.
    CONTENT_SAFETY_THRESHOLDS = {
        "Hate": 4,
        "Sexual": 4,
        "SelfHarm": 4,
        "Violence": 4,
    }
