"""Common agent functions."""

from openai import OpenAI

from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.agents.config import AGENT_CONFIGS
from agenticfactchecker.prompts.common import load_prompt


def _build_client(agent_config) -> OpenAI:
    """Create the OpenAI client for the configured MODEL_HOST."""
    host = agent_config.MODEL_HOST

    if host == "azure":
        # Imported here so azure-identity is only needed when using Azure.
        try:
            from azure.identity import (
                DefaultAzureCredential,
                get_bearer_token_provider,
            )
        except ImportError as exc:
            raise RuntimeError(
                "MODEL_HOST=azure needs the azure-identity package: "
                "run `uv add azure-identity`."
            ) from exc

        # Keyless auth: the client fetches and refreshes Entra ID tokens itself.
        api_key = get_bearer_token_provider(
            DefaultAzureCredential(),
            "https://ai.azure.com/.default"
        )
    elif host == "local":
        api_key = agent_config.API_KEY
    else:
        raise ValueError(f"Unknown MODEL_HOST '{host}'. Use 'ollama' or 'azure'.")

    return OpenAI(
        base_url=agent_config.BASE_URL,
        api_key=api_key,
        timeout=agent_config.TIMEOUT,
        max_retries=agent_config.MAX_RETRIES,
    )


def agent_builder(agent_name: str, **prompt_params: str) -> BaseAgent:
    "Builds agents. prompt_params fill the $placeholders in the agent's prompt."

    # load config
    agent_config = AGENT_CONFIGS[agent_name]

    BASE_URL = agent_config.BASE_URL
    MODEL_NAME = agent_config.MODEL_NAME

    TEMPERATURE = agent_config.TEMPERATURE
    REASONING_EFFORT = agent_config.REASONING_EFFORT
    MAX_TOKENS = agent_config.MAX_TOKENS
    MAX_LOOP_MODEL_CALLS = agent_config.MAX_LOOP_MODEL_CALLS

    # Load system prompt
    SYS_PROMPT = load_prompt(agent_name, **prompt_params)

    # Initialize model
    client = _build_client(agent_config)

    # Load agent
    agent = agent_config.AGENT_CLASS(
        client=client,
        model=MODEL_NAME,
        system_prompt=SYS_PROMPT,
        temperature=TEMPERATURE,
        reasoning_effort=REASONING_EFFORT,
        max_tokens=MAX_TOKENS,
        max_loop_model_calls=MAX_LOOP_MODEL_CALLS,
        show_thinking=agent_config.SHOW_THINKING,
    )

    return agent
