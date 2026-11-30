import pytest

from agenticfactchecker.tools import common


def test_parse_tool_arguments_returns_dictionary() -> None:
    """Parse JSON object arguments into the expected dictionary."""
    raw_arguments = '{"query": "UK GDP", "years": [2022, 2023]}'

    result = common.parse_tool_arguments(raw_arguments)

    assert result == {"query": "UK GDP", "years": [2022, 2023]}


def test_parse_tool_arguments_rejects_non_object_json() -> None:
    """Reject valid JSON that is not an object."""
    with pytest.raises(ValueError, match="must be a JSON object"):
        common.parse_tool_arguments('["UK GDP"]')


@pytest.mark.parametrize(
    "raw_arguments",
    [
        (
            '{"query": "UK GDP", "years": [2022, 2023]'
        ),
        (
            '{"query": "UK GDP" "years": [2022, 2023]}'
        )
    ]
)
def test_parse_tool_arguments_uses_fallback(raw_arguments) -> None:
    """Return the supplied fallback when tool arguments contain malformed JSON."""
    default = {"query": "UK GDP", "years": [2022, 2023]}
    
    result = common.parse_tool_arguments(raw_arguments, default=default)
    
    assert result == default


@pytest.mark.parametrize("env_value", [None, "   "]
)
def test_get_required_env_rejects_missing_or_blank(
    monkeypatch: pytest.MonkeyPatch,
    env_value: str | None,
) -> None:
    """Reject required environment settings that are missing or whitespace-only."""
    
    env_name = "TEST_EXAMPLE"
    
    if env_value is None:
        monkeypatch.delenv(env_name, raising=False)
    else:
        monkeypatch.setenv(env_name, env_value)
    
    with pytest.raises(ValueError, match="environment variable is not set or is empty"):
            common.get_required_env(env_name)
