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
    """Resolve a country name to its three-letter World Bank code."""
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
    """Resolve two- and three-letter codes regardless of casing or whitespace."""
    result = world_bank.get_country_codes_world_bank.invoke({"country_name": [query]})

    assert json.loads(result) == expected
    countries.assert_called_once_with()


def test_country_lookup_reports_unmatched_name(countries: Mock) -> None:
    """Report an unmatched country name in a descriptive no-match message."""
    query = "FAKECOUNTRY"
    result = world_bank.get_country_codes_world_bank.invoke({"country_name": [query]})
    
    assert query in result
    assert "There are no countries matching" in result
    countries.assert_called_once_with()
