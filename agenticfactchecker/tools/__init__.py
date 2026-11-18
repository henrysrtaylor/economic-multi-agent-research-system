"""Callable tools that let agents retrieve data and interact with external services."""

from .agents_as_tools import critic, get_data_world_bank, researcher, get_data_web_news
from .world_bank import (
    get_country_codes_world_bank,
    get_indicator_data_world_bank,
    list_indicators_world_bank,
)

orchestrator_tools = [researcher]

researcher_tools = [list_indicators_world_bank, get_data_world_bank, critic]

world_bank_tools = [
    list_indicators_world_bank,
    get_country_codes_world_bank,
    get_indicator_data_world_bank,
]

web_news_tools = [1]
