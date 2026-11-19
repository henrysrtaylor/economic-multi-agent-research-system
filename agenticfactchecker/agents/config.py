"""Typed model configuration."""

from dataclasses import dataclass

from agenticfactchecker.agents.critic import CriticAgent
from agenticfactchecker.agents.orchestrator import OrchestratorAgent
from agenticfactchecker.agents.researcher import ResearcherAgent
from agenticfactchecker.agents.web_news import WebNewsAgent
from agenticfactchecker.agents.world_bank import WorldBankAgent
from agenticfactchecker.agents.decision_verdict import DecisionVerdictAgent


@dataclass(frozen=True)
class OrchestratorConfig:
    """
    Parameters for orchestrator agent.
    """

    # Agent class to build
    AGENT_CLASS = OrchestratorAgent

    # Agent parameters
    TEMPERATURE = 0.4
    REASONING_EFFORT = "low"
    MAX_TOKENS = 10000  # each time the LLM is called in the loop.
    MAX_LOOP_MODEL_CALLS = 8  # model calls per run, including the final answer
    SHOW_THINKING = True  # print thinking and tool calls as the agent runs

    # Client parameters
    TIMEOUT = None
    MAX_RETRIES = 1


@dataclass(frozen=True)
class DecisionVerdictConfig:
    """
    Parameters for decision_verdict agent.
    """

    # Agent class to build
    AGENT_CLASS = DecisionVerdictAgent

    # Client parameters
    TIMEOUT = None
    MAX_RETRIES = 1
    
    
@dataclass(frozen=True)
class ResearcherConfig:
    """
    Parameters for researcher agent.
    """

    # Agent class to build
    AGENT_CLASS = ResearcherAgent

    # Agent parameters
    TEMPERATURE = 0.3
    REASONING_EFFORT = "high"
    MAX_TOKENS = 16000  # each time the LLM is called in the loop.
    MAX_LOOP_MODEL_CALLS = 20  # model calls per run, including the final answer
    SHOW_THINKING = True  # print thinking and tool calls as the agent runs

    # Client parameters
    TIMEOUT = None
    MAX_RETRIES = 1


@dataclass(frozen=True)
class CriticConfig:
    """
    Parameters for critic agent.
    """

    # Agent class to build
    AGENT_CLASS = CriticAgent

    # Agent parameters
    TEMPERATURE = 0.3
    REASONING_EFFORT = "medium"
    MAX_TOKENS = 3000  # each time the LLM is called in the loop.
    MAX_LOOP_MODEL_CALLS = 1  # no tools, so one call produces the review
    SHOW_THINKING = True  # print thinking and tool calls as the agent runs

    # Client parameters
    TIMEOUT = None
    MAX_RETRIES = 1
    
    
@dataclass(frozen=True)
class WorldBankConfig:
    """
    Parameters for get data world bank agent.
    """

    # Agent class to build
    AGENT_CLASS = WorldBankAgent

    # Agent parameters
    TEMPERATURE = 0.1
    REASONING_EFFORT = "low"
    MAX_TOKENS = 1000  # each time the LLM is called in the loop.
    MAX_LOOP_MODEL_CALLS = 10  # model calls per run, including the final answer
    SHOW_THINKING = True  # print thinking and tool calls as the agent runs

    # Client parameters
    TIMEOUT = None
    MAX_RETRIES = 1


@dataclass(frozen=True)
class WebNewsConfig:
    """
    Parameters for get data web news agent.
    """

    # Agent class to build
    AGENT_CLASS = WebNewsAgent

    # Agent parameters
    TEMPERATURE = 0.2
    REASONING_EFFORT = "low"
    MAX_TOKENS = 2000  # each time the LLM is called in the loop.
    MAX_LOOP_MODEL_CALLS = 10  # model calls per run, including the final answer
    SHOW_THINKING = True  # print thinking and tool calls as the agent runs

    # Client parameters
    TIMEOUT = None
    MAX_RETRIES = 1
    

AGENT_CONFIGS = {
    "orchestrator": OrchestratorConfig,
    "researcher": ResearcherConfig,
    "critic": CriticConfig,
    "world_bank": WorldBankConfig,
    "web_news": WebNewsConfig,
}
