from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.tools import researcher_tools


class ResearcherAgent(BaseAgent):
    tools = researcher_tools
