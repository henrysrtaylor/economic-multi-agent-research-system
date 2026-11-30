import json
from unittest.mock import Mock

import pytest

from agenticfactchecker.tools import world_bank


@pytest.fixture
def countries(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Replace the cached loader, avoiding HTTP and cache state altogether."""
    loader = Mock(
        return_value=(
            ("United Kingdom", "GBR", "GB"),
            ("France", "FRA", "FR"),
        )
    )
    monkeypatch.setattr(world_bank, "load_countries", loader)
    return loader


def test_country_lookup_resolves_name(countries: Mock) -> None:
    """Example: decorated LangChain tools are called through invoke."""
    result = world_bank.get_country_codes_world_bank.invoke(
        {"country_name": ["United Kingdom"]}
    )

    assert json.loads(result) == {"United Kingdom": "GBR"}
    countries.assert_called_once_with()


@pytest.mark.parametrize(
    "query, expected",
    [
        ("gbr", {"United Kingdom": "GBR"}),
        ("gb", {"United Kingdom": "GBR"}),
        ("Fr ", {"France": "FRA"}),
    ],
)
def test_country_lookup_accepts_lowercase_code(
    countries: Mock, query: str, expected: dict
) -> None:
    """Exercise: resolve 'gbr' using invoke and compare the decoded dictionary.

    The countries fixture is requested for its patch, even if you do not
    otherwise refer to the fixture's returned Mock.
    Stretch: parametrize two- and three-letter codes, with surrounding spaces.
    """
    result = world_bank.get_country_codes_world_bank.invoke({"country_name": [query]})

    assert json.loads(result) == expected
    countries.assert_called_once_with()


def test_country_lookup_reports_unmatched_name(countries: Mock) -> None:
    """Exercise: request a name absent from the fake country list.

    Expect a useful no-match message that mentions the requested name.
    This branch returns plain text, so do not feed it to json.loads.
    """
    query = "FAKECOUNTRY"
    result = world_bank.get_country_codes_world_bank.invoke({"country_name": [query]})
    
    assert query in result
    assert "There are no countries matching" in result
    countries.assert_called_once_with()
