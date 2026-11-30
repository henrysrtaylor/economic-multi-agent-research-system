import pytest

from agenticfactchecker.tools import common


def test_parse_tool_arguments_returns_dictionary() -> None:
    """Example: compare the parsed result, not just its type."""
    raw_arguments = '{"query": "UK GDP", "years": [2022, 2023]}'

    result = common.parse_tool_arguments(raw_arguments)

    assert result == {"query": "UK GDP", "years": [2022, 2023]}


def test_parse_tool_arguments_rejects_non_object_json() -> None:
    """Example: valid JSON can still be invalid tool input."""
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
    """Exercise: malformed JSON should return the explicitly supplied fallback.

    Arrange a non-empty fallback dict and a broken JSON string.
    Call common.parse_tool_arguments with default=... and assert the result.
    Stretch: use pytest.mark.parametrize to also try valid non-object JSON.
    """
    default = {"query": "UK GDP", "years": [2022, 2023]}
    
    result = common.parse_tool_arguments(raw_arguments, default=default)
    
    assert result == default


@pytest.mark.parametrize("env_value", [None, "   "]
)
def test_get_required_env_rejects_missing_or_blank(
    monkeypatch: pytest.MonkeyPatch,
    env_value: str | None,
) -> None:
    """Exercise: missing and whitespace-only settings should raise ValueError.

    Use a made-up name such as TEST_REQUIRED_SETTING, not a real credential.
    monkeypatch.delenv(name, raising=False) models a missing value;
    monkeypatch.setenv(name, "   ") models a blank one.
    Call common.get_required_env; use pytest.raises to check that the error
    identifies the setting.
    Stretch: parametrize the cases instead of repeating the test body.
    """
    
    env_name = "TEST_EXAMPLE"
    
    if env_value is None:
        monkeypatch.delenv(env_name, raising=False)
    else:
        monkeypatch.setenv(env_name, env_value)
    
    with pytest.raises(ValueError, match="environment variable is not set or is empty"):
            common.get_required_env(env_name)
