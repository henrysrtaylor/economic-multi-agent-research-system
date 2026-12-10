"""Typed chat configuration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ChatConfig:
    """
    Parameters for chat.
    """

    MAX_HISTORY = 25  # of main conversation user<>orchestrator
    MAX_TOTAL_TOOL_CALLS = 50  # decision verdict not included here
    MAX_RESEARCHER_TOOL_CALLS = 20  # each time researcher is called

    # Block at or above: 2=low, 4=medium, 6=high.
    CONTENT_SAFETY_THRESHOLDS = {
        "Hate": 4,
        "Sexual": 4,
        "SelfHarm": 4,
        "Violence": 4,
    }
