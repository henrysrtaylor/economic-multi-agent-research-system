"""Tests for the shared tool helpers in agenticfactchecker.tools.common."""

from types import SimpleNamespace

import pytest

from agenticfactchecker.tools.common import parse_tool_arguments, run_tool_call


def make_call(name: str, arguments: str) -> SimpleNamespace:
    """Fake the tool call object the OpenAI client returns."""
    return SimpleNamespace(function=SimpleNamespace(name=name, arguments=arguments))


# A stub tool: anything with an .invoke(dict) method works, so no network is needed.
echo_tool = SimpleNamespace(invoke=lambda arguments: f"echo {arguments}")
tools_by_name = {"echo": echo_tool}


def test_parse_tool_arguments_valid_object() -> None:
    """A valid JSON object string is parsed into a dict."""
    assert parse_tool_arguments('{"country_name": "France"}') == {
        "country_name": "France"
    }


def test_parse_tool_arguments_non_object_raises() -> None:
    """Valid JSON that is not an object raises ValueError."""
    with pytest.raises(ValueError, match="JSON object"):
        parse_tool_arguments("[1]")


def test_parse_tool_arguments_invalid_object_with_default() -> None:
    """Malformed JSON returns the default instead of raising."""
    assert parse_tool_arguments('{"country_name": "eng', default={}) == {}


def test_run_tool_call_success() -> None:
    """A known tool runs with the parsed arguments and its output is returned."""
    result = run_tool_call(make_call("echo", '{"x": 1}'), tools_by_name)
    assert result == "echo {'x': 1}"


def test_unknown_tool_returns_failure() -> None:
    """An unknown tool name returns a failure message listing available tools."""
    result = run_tool_call(make_call("delta", '{"x": 1}'), tools_by_name)
    assert "Unknown tool" in result
    assert "echo" in result


@pytest.mark.parametrize("raw_arguments", ['"x": 1}', "[1]"])
def test_invalid_arguments_report_one_failure(raw_arguments: str) -> None:
    """Malformed or non-object arguments give exactly one [Tool Failure] prefix."""
    result = run_tool_call(make_call("echo", raw_arguments), tools_by_name)
    assert result.startswith("[Tool Failure]")
    assert result.count("[Tool Failure]") == 1
