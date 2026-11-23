"""For testing multi-agent system"""

from datetime import datetime

import requests
from azure.core.exceptions import AzureError
from langchain_core.messages import BaseMessage, HumanMessage

from agenticfactchecker.agents import agent_builder
from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.chat import ChatConfig
from agenticfactchecker.tools.common import tool_budget
from agenticfactchecker.utils.content_safety import moderate_text, shield_prompt

# Chat parameters
MAX_HISTORY = ChatConfig.MAX_HISTORY
SHOW_THINKING = ChatConfig.SHOW_THINKING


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

    with tool_budget(ChatConfig.MAX_TOTAL_TOOL_CALLS):
        response = orchestratoragent.run(working_messages)
    if not response.strip():
        raise ValueError("The agent returned an empty response.")
    if any(
        moderate_text(response[start : start + 10_000])["blocked_categories"]
        for start in range(0, len(response), 10_000)
    ):
        raise ChatBlockedError("I'm sorry, I can't share that response.")

    return response, working_messages[-MAX_HISTORY:]


# Main chat loop
def main() -> None:
    current_month_year = datetime.today().strftime("%A, %d %B %Y")
    orchestratoragent = agent_builder(
        "orchestrator", current_month_year=current_month_year
    )
    messages: list[BaseMessage] = []

    print("\n\n" + "-" * 50 + "\nFact Checking Assistant\n" + "-" * 50, "\n")
    while True:
        user_input = input("User:\n\t")
        if user_input in ("exit", "quit"):
            print("\n\n" + "-" * 50 + "\nSession Ending\n" + "-" * 50, "\n")
            break

        try:
            response, working_messages = chat_logic(
                user_input, messages, orchestratoragent
            )
        except ChatBlockedError as error:
            print(
                f"\nAssistant:\n\t{error} "
                "Your conversation history is unchanged. "
                "Please try a different request.\n",
                flush=True,
            )
            continue
        except (
            AzureError,
            requests.RequestException,
            ValueError,
            RuntimeError,
        ):
            print(
                "\nAssistant:\n\tI'm sorry, I couldn't safely complete that request. "
                "Your conversation history is unchanged. Please try again.\n",
                flush=True,
            )
            continue

        print(f"\nAssistant:\n\t{response}\n", end="", flush=True)
        messages = working_messages


if __name__ == "__main__":
    main()
