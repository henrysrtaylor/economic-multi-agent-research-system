from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.tools import orchestrator_agents


class OrchestratorAgent(BaseAgent):
    agent_as_tools = orchestrator_agents
