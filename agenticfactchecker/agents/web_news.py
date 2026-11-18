from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.tools import web_news_tools


class WebNewsAgent(BaseAgent):
    tools = web_news_tools
