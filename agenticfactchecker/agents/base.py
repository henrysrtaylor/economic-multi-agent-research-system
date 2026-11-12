from typing import TYPE_CHECKING


if TYPE_CHECKING:  # imported for type checkers only
    from openai.types.chat.chat_completion import Choice


class BaseAgent:
    def __init__(self):
        pass
    
    def _call_model(self, messages: list) -> Choice:
        """Call chat endpoint using client."""
        raise NotImplementedError("Agent method has not yet been implemented.")

    def run(self, messages: list) -> str:
        """Run agent loop, enabling tool calls."""
        raise NotImplementedError("Agent method has not yet been implemented.")
