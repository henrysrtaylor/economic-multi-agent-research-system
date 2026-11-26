"""Screened single-turn chat execution."""

from langchain_core.messages import BaseMessage, HumanMessage

from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.chat.config import ChatConfig
from agenticfactchecker.tools.common import (
    investigation_trace,
    overall_tool_budget,
)
from agenticfactchecker.utils.content_safety import moderate_text, shield_prompt

MAX_HISTORY = ChatConfig.MAX_HISTORY


class ChatBlockedError(ValueError):
    """A chat turn blocked by input or output screening."""


def chat_logic(
    user_input: str,
    messages: list[BaseMessage],
    orchestratoragent: BaseAgent,
    *,
    collect_trace: bool = False,
) -> tuple[str, list[BaseMessage], dict[str, object] | None]:
    """Return a screened response, updated history and optional agent/tool trace."""
    if moderate_text(user_input)["blocked_categories"] or any(
        shield_prompt([user_input], source="user")
    ):
        raise ChatBlockedError("I'm sorry, I can't help with that request.")

    working_messages = messages.copy()
    working_messages.append(HumanMessage(content=user_input.strip()))

    if type(ChatConfig.MAX_TOTAL_TOOL_CALLS) is not int or (
        ChatConfig.MAX_TOTAL_TOOL_CALLS <= 0
    ):
        raise ValueError("The investigation tool budget must be a positive integer.")
    current_overall_budget = overall_tool_budget.set(
        {"remaining": ChatConfig.MAX_TOTAL_TOOL_CALLS}
    )
    
    # if collect trace is False, set trace to None
    trace = {"agents": [], "tools": []} if collect_trace else None
    current_trace = investigation_trace.set(trace)
    try:
        response = orchestratoragent.run(working_messages)
    finally:
        investigation_trace.reset(current_trace)
        overall_tool_budget.reset(current_overall_budget)
    if not response.strip():
        raise ValueError("The agent returned an empty response.")
    if any(
        moderate_text(response[start : start + 10_000])["blocked_categories"]
        for start in range(0, len(response), 10_000)
    ):
        raise ChatBlockedError("I'm sorry, I can't share that response.")

    return response, working_messages[-MAX_HISTORY:], trace
