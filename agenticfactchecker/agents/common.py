"""Common agent functions."""

from functools import lru_cache

from openai import OpenAI

from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.agents.config import AGENT_CONFIGS
from agenticfactchecker.prompts.common import load_prompt
from agenticfactchecker.tools.common import get_required_env


@lru_cache(maxsize=1)
def _azure_token_provider():
    """Return one shared token provider, so every agent reuses the same token.

    Building a new credential per agent ran the Azure CLI each time, and a slow
    `az` call (about 9 seconds here) could exceed the default 10 second limit.
    """
    # Imported here so azure-identity is only needed when using Azure.
    try:
        from azure.identity import DefaultAzureCredential, get_bearer_token_provider
    except ImportError as exc:
        raise RuntimeError(
            "MODEL_HOST=azure needs the azure-identity package: "
            "run `uv add azure-identity`."
        ) from exc

    return get_bearer_token_provider(
        DefaultAzureCredential(process_timeout=60),
        get_required_env("AZURE_TOKEN_SCOPE"),
    )


def _build_client(agent_config) -> OpenAI:
    """Create the OpenAI client for the configured MODEL_HOST."""
    host = agent_config.MODEL_HOST

    if host == "azure":
        # Keyless auth: the client fetches and refreshes Entra ID tokens itself.
        api_key = _azure_token_provider()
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
