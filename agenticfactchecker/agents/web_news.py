from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.tools import web_news_tools


class WorldBankAgent(BaseAgent):
    tools = web_news_tools
