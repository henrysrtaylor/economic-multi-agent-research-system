from typing import TYPE_CHECKING

if TYPE_CHECKING:  # imported for type checkers only
    pass


class BaseAgent:
    def __init__(self):
        pass

    def run(self, messages: list) -> str:
        """Run agent loop, enabling tool calls."""
        raise NotImplementedError("Agent method has not yet been implemented.")
