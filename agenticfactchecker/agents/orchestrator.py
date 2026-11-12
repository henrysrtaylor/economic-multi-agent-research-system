from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.tools import orchestrator_tools


class OrchestratorAgent(BaseAgent):
    tools = orchestrator_tools
    show_thinking = True
