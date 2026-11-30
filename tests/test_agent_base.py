from openai.types.chat import ChatCompletionMessage

from agenticfactchecker.agents.base import split_response


def test_split_response_separates_reasoning_from_answer() -> None:
    """Separate tagged reasoning from the visible answer."""
    reply = ChatCompletionMessage(
        role="assistant",
        content="<think>Compare the available figures.</think> The claim is supported.",
    )

    tool_calls, reasoning, answer = split_response(reply)

    assert tool_calls == []
    assert reasoning == "Compare the available figures."
    assert answer == "The claim is supported."


def test_split_response_handles_unclosed_reasoning() -> None:
    """Extract unclosed reasoning without exposing it in the visible answer."""
    reply = ChatCompletionMessage(
        role="assistant",
        content="<think>Compare the available figures ",
    )

    tool_calls, reasoning, answer = split_response(reply)

    assert tool_calls == []
    assert reasoning == "Compare the available figures"
    assert answer == ""


def test_split_response_handles_reasoning_content() -> None:
    """Read reasoning from a separate field while preserving the visible answer."""
    reply = ChatCompletionMessage(
        role="assistant",
        reasoning="Compare the available figures.",
        content="The claim is supported.",
    )

    tool_calls, reasoning, answer = split_response(reply)

    assert tool_calls == []
    assert reasoning == "Compare the available figures."
    assert answer == "The claim is supported."
