"""Screened single-turn chat execution."""

from langchain_core.messages import BaseMessage, HumanMessage
from asyncio import to_thread

from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.chat.config import ChatConfig
from agenticfactchecker.tools.common import overall_tool_budget
from agenticfactchecker.utils.content_safety import moderate_text, shield_prompt

MAX_HISTORY = ChatConfig.MAX_HISTORY


class ChatBlockedError(ValueError):
    """A chat turn blocked by input or output screening."""


async def chat_logic(
    user_input: str,
    messages: list[BaseMessage],
    orchestratoragent: BaseAgent,
) -> tuple[str, list[BaseMessage]]:
    """Return a screened response and updated history."""
    moderation = await to_thread(moderate_text, user_input)
    
    # doesnt call if blocked already
    if moderation["blocked_categories"] or any(
        await to_thread(shield_prompt, [user_input], source="user")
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

    try:
        response = await orchestratoragent.run(working_messages)
    finally:
        overall_tool_budget.reset(current_overall_budget)
    if not response.strip():
        raise ValueError("The agent returned an empty response.")
    
    for start in range(0, len(response), 10_000):
        screening = await to_thread(
            moderate_text,
            response[start : start + 10_000]
        )
        if screening["blocked_categories"]:
            raise ChatBlockedError("I'm sorry, I can't share that response.")

    return response, working_messages[-MAX_HISTORY:]
