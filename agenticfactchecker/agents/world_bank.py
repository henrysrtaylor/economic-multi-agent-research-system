from agenticfactchecker.agents.base import BaseAgent


class WorldBankAgent(BaseAgent):
    mcp_tool_names = {
        "list_indicators_world_bank",
        "get_country_codes_world_bank",
        "get_indicator_data_world_bank",
    }
