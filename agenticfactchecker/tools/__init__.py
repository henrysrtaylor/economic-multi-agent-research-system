"""Callable tools that let agents retrieve data and interact with external services."""

from .agents_as_tools import (
    critic,
    decision_verdict,
    research_web_news,
    research_world_bank,
    researcher,
)
from .web_news import search_web_news
from .world_bank import (
    get_country_codes_world_bank,
    get_indicator_data_world_bank,
    list_indicators_world_bank,
)

orchestrator_tools = [researcher, decision_verdict]

researcher_tools = [
    list_indicators_world_bank,
    research_world_bank,
    research_web_news,
    critic,
]

world_bank_tools = [
    list_indicators_world_bank,
    get_country_codes_world_bank,
    get_indicator_data_world_bank,
]

web_news_tools = [search_web_news]
