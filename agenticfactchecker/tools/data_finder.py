from langchain_core.messages import HumanMessage
from langchain_core.tools import tool


# Agent as a tool
@tool
def find_data(claim: str) -> str:
    """Find economic statistics relevant to ONE self-contained claim.

    Use only for claims that economic data (GDP, inflation, unemployment, etc.)
    can test. Not for dates, general knowledge, or opinions.

    The claim may involve several countries or compare them, e.g.
    "UK GDP vs Finland GDP in 1998" or "UK CPI inflation 2019-2021".
    Put the countries, the measure and the time period in the claim. Returns
    figures with units and source URLs, or says that no data is available.
    """
    # Imported here to avoid a circular import (agents -> tools -> agents).
    from agenticfactchecker.agents import agent_builder

    return agent_builder("datafinder").run([HumanMessage(content=claim)])
