"""Typed model configuration."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from agenticfactchecker.agents.factchecker import FactCheckerAgent

load_dotenv()


@dataclass(frozen=True)
class FactCheckerConfig:
    """
    Parameters for factchecker agent.
    """

    # Agent class to build
    AGENT_CLASS = FactCheckerAgent

    # Model deployment
    BASE_URL = os.getenv("LLM_BASE_URL", None)
    MODEL_NAME = os.getenv("LLM_MODEL", None)
    API_KEY = os.getenv("LLM_API_KEY", None)

    # Agent parameters
    TEMPERATURE = 0
    REASONING_EFFORT = "low"
    MAX_TOKENS = 6000
    MAX_TOOL_ROUNDS = 8

    # Client parameters
    TIMEOUT = None
    MAX_RETRIES = 1


AGENT_CONFIGS = {
    "factchecker": FactCheckerConfig,
}
