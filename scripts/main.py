"""For testing multi-agent system"""

from datetime import datetime
from langchain_core.messages import (
    AIMessage,
    HumanMessage,
)

from agenticfactchecker.agents import agent_builder
from agenticfactchecker.chat import ChatConfig
from agenticfactchecker.tools import preload_world_bank_data

# Chat parameters
MAX_HISTORY = ChatConfig.MAX_HISTORY
SHOW_THINKING = ChatConfig.SHOW_THINKING


# Define agent
current_datetime = datetime.today()
current_month_year = (
    f"{current_datetime.strftime("%B")} - "
    f"{current_datetime.year}"
)

orchestratoragent = agent_builder("orchestrator", current_month_year=current_month_year)


# Main chat loop
def main():
    messages = []
    preload_world_bank_data()

    print("\n\n" + "-" * 50 + "\nAssistant\n" + "-" * 50, "\n")
    while True:
        user_input = input("User:\n\t")
        if user_input in ("exit", "quit"):
            print("\n\n" + "-" * 50 + "\nSession Ending\n" + "-" * 50, "\n")
            break

        user_message = HumanMessage(content=user_input.strip())
        messages.append(user_message)  # mutable

        response = orchestratoragent.run(messages)

        print(f"\nAssistant:\n\t{response}", end="", flush=True)
        # full_reasoning = ""
        # full_response = ""
        # thinking_start = False
        # for chunk in stream:
        #     if not chunk.choices:
        #         continue

        #     delta = chunk.choices[0].delta
        #     chunk_reasoning = None
        #     if SHOW_THINKING:
        #         chunk_reasoning = (
        #             getattr(delta, "reasoning_content", None) or
        #             getattr(delta, "reasoning", None)
        #         )

        #         # Reasoning output
        #         if chunk_reasoning:
        #             if not thinking_start:
        #                 print("[THINKING] [", end="", flush=True)
        #                 thinking_start = True
        #             full_reasoning += chunk_reasoning
        #             print(f"{chunk_reasoning}", end="", flush=True)

        #     # Standard output chunks
        #     if delta.content:
        #         if thinking_start and not full_response:
        #             print("]\n\n", end="", flush=True)
        #         full_response += delta.content
        #         print(delta.content, end="", flush=True)

        print("\n")

        messages.append(AIMessage(response))
        messages = messages[-MAX_HISTORY:]


if __name__ == "__main__":
    main()
