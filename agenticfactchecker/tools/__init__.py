"""Callable tools that let agents retrieve data and interact with external services."""

from .agents_as_tools import find_data
from .utils.world_bank import preload_world_bank_data
from .world_bank import (
    get_country_codes_world_bank,
    get_indicator_data_world_bank,
    list_indicators_world_bank,
)

orchestrator_tools = [find_data]

world_bank_tools = [
    list_indicators_world_bank,
    get_country_codes_world_bank,
    get_indicator_data_world_bank,
]


__all__ = [
    "find_data",
    "orchestrator_tools",
    "world_bank_tools",
    "preload_world_bank_data",
]
