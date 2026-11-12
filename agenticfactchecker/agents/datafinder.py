from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.tools import factchecker_tools


class DataFinderAgent(BaseAgent):
    tools = factchecker_tools
