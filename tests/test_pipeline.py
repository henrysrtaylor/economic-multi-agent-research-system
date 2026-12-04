from unittest.mock import AsyncMock, Mock

import pytest
from langchain_core.messages import HumanMessage

from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.utils import pipeline

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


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
    fake_agent.run = AsyncMock(return_value="The evidence supports this claim.")
    return fake_agent


async def test_chat_logic_returns_response_without_mutating_history(
    agent: Mock,
) -> None:
    """Example: check both the result and the caller's original history."""
    earlier_message = HumanMessage(content="Earlier question")
    history = [earlier_message]

    response, updated_history = await pipeline.chat_logic(
        "  New question  ", history, agent
    )

    assert response == "The evidence supports this claim."
    assert history == [earlier_message]
    assert updated_history == [earlier_message, HumanMessage(content="New question")]
    agent.run.assert_awaited_once_with(updated_history)


async def test_chat_logic_does_not_run_agent_for_blocked_input(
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
        await pipeline.chat_logic("A blocked request", [], agent)

    agent.run.assert_not_called()


@pytest.mark.parametrize("model_response", ["", "   "])
async def test_chat_logic_rejects_empty_response(
    agent: Mock, model_response: str
) -> None:
    """Exercise: make agent.run return whitespace and expect ValueError.

    The agent fixture already makes input screening succeed.
    Assert the error is about an empty response.
    """
    user_input = "Hi"
    earlier_message = HumanMessage(content="Earlier question")
    history = [earlier_message]

    # mock agent response
    agent.run.return_value = model_response

    with pytest.raises(ValueError, match="The agent returned an empty response."):
        await pipeline.chat_logic(
            user_input=user_input,
            messages=history,
            orchestratoragent=agent,
        )


async def test_chat_logic_restores_budget_when_agent_raises(agent: Mock) -> None:
    """Exercise: set an outer budget, then make agent.run raise RuntimeError.

    Keep the token from pipeline.overall_tool_budget.set({"remaining": 99}).
    Use agent.run.side_effect and pytest.raises to simulate a model failure.
    Afterwards, assert pipeline.overall_tool_budget.get() is the original budget.
    Use try/finally to reset YOUR token even if an assertion fails; otherwise
    the test itself could leak state into later tests.
    Stretch: check the inner budget from a callable side_effect.
    """

    user_input = "Hi"
    history = []

    # set side effect so it fails when called
    agent.run.side_effect = RuntimeError("Model failed")

    # token remembers what it was before set, ie None
    token = pipeline.overall_tool_budget.set({"remaining": 99})

    try:
        with pytest.raises(RuntimeError, match="Model failed"):
            await pipeline.chat_logic(
                user_input=user_input,
                messages=history,
                orchestratoragent=agent,
            )

        # we are testing internally chat_logic gets outter value
        # Chat logic interally sets it to 5 via ChatConfig.MAX_TOTAL_TOOL_CALLS
        # then resets it (again internally in chat_logic) back to ...99}
        assert pipeline.overall_tool_budget.get() == {"remaining": 99}

    # reset it back to original token value at .get
    # not strictly neded for assertion test
    finally:
        pipeline.overall_tool_budget.reset(token)
