from langchain_core.messages import (
    HumanMessage,
)

from agenticfactchecker.agents import agent_builder

########################################################################
# <think> ...reasoning... </think>
# Let me look up the country code first.
# <tool_call>{"name": "...", "arguments": {...}}</tool_call>


facecheckeragent = agent_builder("factchecker")


query = "What was UK inflation between 2019 and 2021?"

messages = [HumanMessage(content=query)]
print(facecheckeragent.run(messages))
