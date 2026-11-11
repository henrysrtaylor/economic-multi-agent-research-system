"""Typed chat configuration."""

import os
from dataclasses import dataclass

@dataclass(frozen=True)
class ChatConfig:
    """
    Parameters for chat.
    """

    MAX_HISTORY = 20
    SHOW_THINKING = True