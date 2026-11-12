from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.tools import datafinder_tools


class DataFinderAgent(BaseAgent):
    tools = datafinder_tools
    show_thinking = True
