from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.tools import researcher_agents


class ResearcherAgent(BaseAgent):
    agent_as_tools = researcher_agents
