"""Foundry-only agent configuration tests without live model or token calls."""

from collections.abc import Iterator
from unittest.mock import Mock, patch

import pytest

from agenticfactchecker.agents import common


@pytest.fixture
def foundry_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv(
        "FOUNDRY_URL", "https://foundry.example.invalid/openai/v1/"
    )
    monkeypatch.setenv("CHAT_MODEL", "test-chat-deployment")
    monkeypatch.setenv(
        "FOUNDRY_TOKEN_SCOPE", "https://cognitiveservices.azure.com/.default"
    )
    common._azure_token_provider.cache_clear()
    yield
    common._azure_token_provider.cache_clear()


@pytest.mark.parametrize(
    "agent_name", ["orchestrator", "researcher", "world_bank", "web_news", "critic"]
)
def test_agents_use_shared_foundry_settings_and_entra(
    foundry_settings: None, agent_name: str
) -> None:
    token_provider = Mock(return_value="test-token")
    with (
        patch.object(common, "DefaultAzureCredential") as credential,
        patch.object(
            common, "get_bearer_token_provider", return_value=token_provider
        ) as make_provider,
        patch.object(common, "OpenAI") as client,
    ):
        params = {"current_month_year": "Wednesday, 18 November 2026"}
        agent = common.agent_builder(agent_name, **params)
    assert agent.model == "test-chat-deployment"
    assert agent.client is client.return_value
    config = common.AGENT_CONFIGS[agent_name]
    client.assert_called_once_with(
        base_url="https://foundry.example.invalid/openai/v1/",
        api_key=token_provider,
        timeout=config.TIMEOUT,
        max_retries=config.MAX_RETRIES,
    )
    make_provider.assert_called_once_with(
        credential.return_value, "https://cognitiveservices.azure.com/.default"
    )


@pytest.mark.parametrize(
    "setting", ["FOUNDRY_URL", "CHAT_MODEL", "FOUNDRY_TOKEN_SCOPE"]
)
def test_missing_foundry_setting_does_not_fall_back_to_legacy_settings(
    foundry_settings: None, monkeypatch: pytest.MonkeyPatch, setting: str
) -> None:
    monkeypatch.setenv("MODEL_HOST", "local")
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:1234/v1")
    monkeypatch.setenv("LLM_MODEL", "legacy-model")
    monkeypatch.setenv("LLM_API_KEY", "legacy-placeholder")
    monkeypatch.setenv("AZURE_TOKEN_SCOPE", "legacy-scope")
    monkeypatch.delenv(setting)
    with patch.object(common, "OpenAI") as client:
        with pytest.raises(ValueError, match=setting):
            common.agent_builder("critic")
    client.assert_not_called()


def test_agents_reuse_refreshable_token_provider(foundry_settings: None) -> None:
    with (
        patch.object(common, "DefaultAzureCredential") as credential,
        patch.object(common, "get_bearer_token_provider") as make_provider,
        patch.object(common, "OpenAI"),
    ):
        common.agent_builder("critic")
        common.agent_builder("world_bank")
    credential.assert_called_once()
    make_provider.assert_called_once()
