"""Callable tools that let agents retrieve data and interact with external services."""

from .economic_data import (
    get_country_codes_world_bank,
    get_data_economic_indicators_world_bank,
    get_name_economic_indicators_world_bank,
)

agenticfactchecker_tools = [
    get_country_codes_world_bank,
    get_name_economic_indicators_world_bank,
    get_data_economic_indicators_world_bank,
]

__all__ = [
    "get_country_codes_world_bank",
    "get_name_economic_indicators_world_bank",
    "get_data_economic_indicators_world_bank",
]
