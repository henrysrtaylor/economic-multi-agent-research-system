"""Common agent functions."""

from functools import lru_cache
from urllib.parse import urljoin

from azure.identity.aio import DefaultAzureCredential, get_bearer_token_provider
from openai import AsyncOpenAI  # OpenAI

from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.agents.config import AGENT_CONFIGS, DecisionVerdictConfig
from agenticfactchecker.agents.decision_verdict import DecisionVerdictAgent
from agenticfactchecker.prompts.common import load_prompt
from agenticfactchecker.tools.common import get_required_env


@lru_cache(maxsize=1)
def _azure_credential() -> DefaultAzureCredential:
    """Return cred"""
    return DefaultAzureCredential(process_timeout=60)


async def close_azure_credential() -> None:
    """Close shared cred and clear cache of auth objects"""
    if _azure_credential.cache_info().currsize:
        await _azure_credential().close()

    _azure_token_provider.cache_clear()
    _azure_credential.cache_clear()


@lru_cache(maxsize=1)
def _azure_token_provider():
    """Return one shared token provider, so every agent reuses the same token.

    Building a new credential per agent ran the Azure CLI each time, and a slow
    `az` call (about 9 seconds here) could exceed the default 10 second limit.
    """
    scope = get_required_env("FOUNDRY_TOKEN_SCOPE")
    return get_bearer_token_provider(
        _azure_credential(),
        scope,
    )


def _build_client(agent_config, *, decision: bool = False) -> AsyncOpenAI:
    """Create a Foundry client using refreshable Entra authentication."""
    url = get_required_env("FOUNDRY_URL")
    if decision:  # append endpoint for decision models
        url = urljoin(url, "/providers/microsoft/v1/")
    return AsyncOpenAI(
        base_url=url,
        api_key=_azure_token_provider(),
        timeout=agent_config.TIMEOUT,
        max_retries=agent_config.MAX_RETRIES,
    )


def decision_verdict_builder() -> DecisionVerdictAgent:
    """Build the one-shot verdict component using the native decision API."""
    model = get_required_env("DECISION_MODEL")
    return DecisionVerdictAgent(
        client=_build_client(DecisionVerdictConfig, decision=True),
        model=model,
    )


def agent_builder(agent_name: str, **prompt_params: str) -> BaseAgent:
    "Builds agents. prompt_params fill the $placeholders in the agent's prompt."

    # load config
    agent_config = AGENT_CONFIGS[agent_name]

    MODEL_NAME = get_required_env("CHAT_MODEL")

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
    )

    return agent
