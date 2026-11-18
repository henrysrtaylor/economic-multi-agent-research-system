"""Typed model configuration."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from agenticfactchecker.agents.critic import CriticAgent
from agenticfactchecker.agents.orchestrator import OrchestratorAgent
from agenticfactchecker.agents.researcher import ResearcherAgent
from agenticfactchecker.agents.world_bank import WorldBankAgent
from agenticfactchecker.agents.web_news import WebNewsAgent


load_dotenv()


@dataclass(frozen=True)
class OrchestratorConfig:
    """
    Parameters for orchestrator agent.
    """

    # Agent class to build
    AGENT_CLASS = OrchestratorAgent

    # Model deployment
    BASE_URL = os.getenv("LLM_BASE_URL", None)
    MODEL_NAME = os.getenv("LLM_MODEL", None)
    API_KEY = os.getenv("LLM_API_KEY", None)
    MODEL_HOST = os.getenv("MODEL_HOST", "local").strip().lower()

    # Agent parameters
    TEMPERATURE = 0.5
    REASONING_EFFORT = "low"
    MAX_TOKENS = 10000  # each time the LLM is called in the loop.
    MAX_LOOP_MODEL_CALLS = 8  # model calls per run, including the final answer
    SHOW_THINKING = True  # print thinking and tool calls as the agent runs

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

    # Model deployment
    BASE_URL = os.getenv("LLM_BASE_URL", None)
    MODEL_NAME = os.getenv("LLM_MODEL", None)
    API_KEY = os.getenv("LLM_API_KEY", None)
    MODEL_HOST = os.getenv("MODEL_HOST", "local").strip().lower()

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
class WorldBankConfig:
    """
    Parameters for get data world bank agent.
    """

    # Agent class to build
    AGENT_CLASS = WorldBankAgent

    # Model deployment
    BASE_URL = os.getenv("LLM_BASE_URL", None)
    MODEL_NAME = os.getenv("LLM_MODEL", None)
    API_KEY = os.getenv("LLM_API_KEY", None)
    MODEL_HOST = os.getenv("MODEL_HOST", "local").strip().lower()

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
    Parameters for get data world bank agent.
    """

    # Agent class to build
    AGENT_CLASS = WebNewsAgent

    # Model deployment
    BASE_URL = os.getenv("LLM_BASE_URL", None)
    MODEL_NAME = os.getenv("LLM_MODEL", None)
    API_KEY = os.getenv("LLM_API_KEY", None)
    MODEL_HOST = os.getenv("MODEL_HOST", "local").strip().lower()

    # Agent parameters
    TEMPERATURE = 0.2
    REASONING_EFFORT = "low"
    MAX_TOKENS = 2000  # each time the LLM is called in the loop.
    MAX_LOOP_MODEL_CALLS = 10  # model calls per run, including the final answer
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

    # Model deployment
    BASE_URL = os.getenv("LLM_BASE_URL", None)
    MODEL_NAME = os.getenv("LLM_MODEL", None)
    API_KEY = os.getenv("LLM_API_KEY", None)
    MODEL_HOST = os.getenv("MODEL_HOST", "local").strip().lower()

    # Agent parameters
    TEMPERATURE = 0.3
    REASONING_EFFORT = "medium"
    MAX_TOKENS = 3000  # each time the LLM is called in the loop.
    MAX_LOOP_MODEL_CALLS = 1  # no tools, so one call produces the review
    SHOW_THINKING = True  # print thinking and tool calls as the agent runs

    # Client parameters
    TIMEOUT = None
    MAX_RETRIES = 1


AGENT_CONFIGS = {
    "orchestrator": OrchestratorConfig,
    "researcher": ResearcherConfig,
    "critic": CriticConfig,
    "world_bank": WorldBankConfig,
    "web_news": WebNewsConfig
}
