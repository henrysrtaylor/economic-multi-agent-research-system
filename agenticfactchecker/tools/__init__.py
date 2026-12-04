"""Local agent-as-tool groups used by the orchestrator and researcher."""

from .agents_as_tools import (
    critic,
    decision_verdict,
    research_web_news,
    research_world_bank,
    researcher,
)

orchestrator_agents = [researcher, decision_verdict]

researcher_agents = [
    research_world_bank,
    research_web_news,
    critic,
]
