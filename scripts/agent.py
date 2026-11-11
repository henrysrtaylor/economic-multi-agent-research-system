"""For testing agents"""

from langchain_core.messages import (
    HumanMessage,
)

from agenticfactchecker.agents import agent_builder


factcheckeragent = agent_builder("factchecker")

query = "What was UK inflation between 2019 and 2021?"

messages = [HumanMessage(content=query)]
print(factcheckeragent.run(messages))
