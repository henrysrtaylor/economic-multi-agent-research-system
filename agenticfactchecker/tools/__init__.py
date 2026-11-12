"""Callable tools that let agents retrieve data and interact with external services."""

from .data_finder import find_data
from .economic_data import (
    get_country_codes_world_bank,
    get_data_economic_indicators_world_bank,
    get_name_economic_indicators_world_bank,
    preload_world_bank_data,
)

orchestrator_tools = [find_data]

factchecker_tools = [
    get_country_codes_world_bank,
    get_name_economic_indicators_world_bank,
    get_data_economic_indicators_world_bank,
]


__all__ = [preload_world_bank_data]
