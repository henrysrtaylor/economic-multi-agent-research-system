from langchain_core.messages import HumanMessage
from langchain_core.tools import tool


# Agent as a tool
@tool
def find_data(claim: str) -> str:
    """Find economic data relevant to ONE self-contained claim.

    Put the country, indicator and time period in the claim, e.g.
    "UK CPI inflation 2019-2021". Returns figures with units and source URLs,
    or says that no data is available.
    """
    # Imported here to avoid a circular import (agents -> tools -> agents).
    from agenticfactchecker.agents import agent_builder

    return agent_builder("datafinder").run([HumanMessage(content=claim)])
