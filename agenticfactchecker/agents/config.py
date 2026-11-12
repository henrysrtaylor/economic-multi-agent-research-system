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
    TEMPERATURE = 0.1
    REASONING_EFFORT = "low"
    MAX_TOKENS = 4000  # each time the LLM is called in the loop.
    MAX_LOOP_MODEL_CALLS = 6  # model calls per run, including the final answer

    # Client parameters
    TIMEOUT = None
    MAX_RETRIES = 1


AGENT_CONFIGS = {
    "factchecker": FactCheckerConfig,
}
