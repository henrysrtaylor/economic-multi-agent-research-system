"""Screened single-turn chat execution."""

from langchain_core.messages import BaseMessage, HumanMessage

from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.chat.config import ChatConfig
from agenticfactchecker.tools.common import overall_tool_budget
from agenticfactchecker.utils.content_safety import moderate_text, shield_prompt

MAX_HISTORY = ChatConfig.MAX_HISTORY


class ChatBlockedError(ValueError):
    """A chat turn blocked by input or output screening."""


def chat_logic(
    user_input: str,
    messages: list[BaseMessage],
    orchestratoragent: BaseAgent,
) -> tuple[str, list[BaseMessage]]:
    """Run one screened turn and return its response and updated history."""
    if moderate_text(user_input)["blocked_categories"] or any(
        shield_prompt([user_input], source="user")
    ):
        raise ChatBlockedError("I'm sorry, I can't help with that request.")

    working_messages = messages.copy()
    working_messages.append(HumanMessage(content=user_input.strip()))

    with overall_tool_budget(ChatConfig.MAX_TOTAL_TOOL_CALLS):
        response = orchestratoragent.run(working_messages)
    if not response.strip():
        raise ValueError("The agent returned an empty response.")
    if any(
        moderate_text(response[start : start + 10_000])["blocked_categories"]
        for start in range(0, len(response), 10_000)
    ):
        raise ChatBlockedError("I'm sorry, I can't share that response.")

    return response, working_messages[-MAX_HISTORY:]
