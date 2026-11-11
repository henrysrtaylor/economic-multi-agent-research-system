"""Common agent functions."""

import os
from dotenv import load_dotenv
from openai import OpenAI

from agenticfactchecker.agents.factchecker import FactCheckerAgent
from agenticfactchecker.agents.config import AGENT_CONFIGS
from agenticfactchecker.prompts.common import load_prompt


def agent_builder(agent_name: str) -> FactCheckerAgent:
    "Builds agents."
    
    # load config
    agent_config = AGENT_CONFIGS[agent_name]
    
    BASE_URL = agent_config.BASE_URL
    MODEL_NAME = agent_config.MODEL_NAME
    API_KEY = agent_config.API_KEY
    TIMEOUT = agent_config.TIMEOUT
    MAX_RETRIES = agent_config.MAX_RETRIES
    
    TEMPERATURE = agent_config.TEMPERATURE
    REASONING_EFFORT = agent_config.REASONING_EFFORT
    MAX_TOKENS = agent_config.MAX_TOKENS
    MAX_TOOL_ROUNDS = agent_config.MAX_TOOL_ROUNDS
    
    # Load system prompt
    SYS_PROMPT = load_prompt(agent_name)
    
    # Initialize model
    client = OpenAI(
        base_url=BASE_URL,
        api_key=API_KEY,
        timeout=TIMEOUT,
        max_retries=MAX_RETRIES,
    )
    
    # Load agent
    agent = FactCheckerAgent(
        client=client,
        model=MODEL_NAME,
        system_prompt=SYS_PROMPT,
        temperature=TEMPERATURE,
        reasoning_effort=REASONING_EFFORT,
        max_tokens=MAX_TOKENS,
        max_tool_rounds=MAX_TOOL_ROUNDS,
    )
    
    return agent
