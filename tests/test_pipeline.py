from unittest.mock import Mock

import pytest
from langchain_core.messages import HumanMessage

from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.utils import pipeline


@pytest.fixture
def agent(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Supply a fake agent and screening functions; no model or Azure calls."""
    monkeypatch.setattr(
        pipeline,
        "moderate_text",
        Mock(return_value={"severities": {}, "blocked_categories": []}),
    )
    monkeypatch.setattr(pipeline, "shield_prompt", Mock(return_value=[False]))
    monkeypatch.setattr(pipeline.ChatConfig, "MAX_TOTAL_TOOL_CALLS", 5)
    fake_agent = Mock(spec=BaseAgent)
    fake_agent.run.return_value = "The evidence supports this claim."
    return fake_agent


def test_chat_logic_returns_response_without_mutating_history(agent: Mock) -> None:
    """Example: check both the result and the caller's original history."""
    earlier_message = HumanMessage(content="Earlier question")
    history = [earlier_message]

    response, updated_history = pipeline.chat_logic("  New question  ", history, agent)

    assert response == "The evidence supports this claim."
    assert history == [earlier_message]
    assert updated_history == [earlier_message, HumanMessage(content="New question")]
    agent.run.assert_called_once_with(updated_history)


def test_chat_logic_does_not_run_agent_for_blocked_input(
    monkeypatch: pytest.MonkeyPatch, agent: Mock
) -> None:
    """Example: rejecting input must prevent downstream agent execution."""
    monkeypatch.setattr(
        pipeline,
        "moderate_text",
        Mock(
            return_value={
                "severities": {"Violence": 6},
                "blocked_categories": ["Violence"],
            }
        ),
    )

    with pytest.raises(pipeline.ChatBlockedError, match="can't help"):
        pipeline.chat_logic("A blocked request", [], agent)

    agent.run.assert_not_called()


@pytest.mark.skip(reason="Exercise: implement empty-response test, then remove marker.")
def test_chat_logic_rejects_empty_response(agent: Mock) -> None:
    """Exercise: make agent.run return whitespace and expect ValueError.

    The agent fixture already makes input screening succeed.
    Assert the error is about an empty response.
    """
    raise NotImplementedError("Write your test here.")


@pytest.mark.skip(reason="Exercise: implement budget cleanup test, then remove marker.")
def test_chat_logic_restores_budget_when_agent_raises(agent: Mock) -> None:
    """Exercise: set an outer budget, then make agent.run raise RuntimeError.

    Keep the token from pipeline.overall_tool_budget.set({"remaining": 99}).
    Use agent.run.side_effect and pytest.raises to simulate a model failure.
    Afterwards, assert pipeline.overall_tool_budget.get() is the original budget.
    Use try/finally to reset YOUR token even if an assertion fails; otherwise
    the test itself could leak state into later tests.
    Stretch: check the inner budget from a callable side_effect.
    """
    raise NotImplementedError("Write your test here.")
