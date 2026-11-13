"""Typed model configuration."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from agenticfactchecker.agents.datafinder import DataFinderAgent
from agenticfactchecker.agents.orchestrator import OrchestratorAgent

load_dotenv()


@dataclass(frozen=True)
class DataFinderConfig:
    """
    Parameters for factchecker agent.
    """

    # Agent class to build
    AGENT_CLASS = DataFinderAgent

    # Model deployment
    BASE_URL = os.getenv("LLM_BASE_URL", None)
    MODEL_NAME = os.getenv("LLM_MODEL", None)
    API_KEY = os.getenv("LLM_API_KEY", None)
    MODEL_HOST = os.getenv("MODEL_HOST", "local").strip().lower()

    # Agent parameters
    TEMPERATURE = 0.2
    REASONING_EFFORT = "low"
    MAX_TOKENS = 5000  # each time the LLM is called in the loop.
    MAX_LOOP_MODEL_CALLS = 8  # model calls per run, including the final answer
    SHOW_THINKING = True  # print thinking and tool calls as the agent runs

    # Client parameters
    TIMEOUT = None
    MAX_RETRIES = 1


@dataclass(frozen=True)
class OrchestratorConfig:
    """
    Parameters for factchecker agent.
    """

    # Agent class to build
    AGENT_CLASS = OrchestratorAgent

    # Model deployment
    BASE_URL = os.getenv("LLM_BASE_URL", None)
    MODEL_NAME = os.getenv("LLM_MODEL", None)
    API_KEY = os.getenv("LLM_API_KEY", None)
    MODEL_HOST = os.getenv("MODEL_HOST", "local").strip().lower()

    # Agent parameters
    TEMPERATURE = 0.2
    REASONING_EFFORT = "medium"
    MAX_TOKENS = 5000  # each time the LLM is called in the loop.
    MAX_LOOP_MODEL_CALLS = 10  # model calls per run, including the final answer
    SHOW_THINKING = True  # print thinking and tool calls as the agent runs

    # Client parameters
    TIMEOUT = None
    MAX_RETRIES = 1


AGENT_CONFIGS = {
    "datafinder": DataFinderConfig,
    "orchestrator": OrchestratorConfig,
}
