from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.tools import world_bank_tools


class WorldBankAgent(BaseAgent):
    tools = world_bank_tools
