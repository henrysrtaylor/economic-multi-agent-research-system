"""Three tools: choose indicators, resolve countries, then fetch their values."""

import json
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

from langchain_core.tools import tool

from agenticfactchecker.tools.common import get, get_required_env

DATA_FILE = Path(__file__).parent / "utils" / "world_bank_indicators.json"
INDICATORS_BY_TOPIC = json.loads(DATA_FILE.read_text(encoding="utf-8"))
INDICATORS_BY_CODE = {
    code: entry
    for topic in INDICATORS_BY_TOPIC.values()
    for code, entry in topic["indicators"].items()
}
TOPIC_DESCRIPTIONS = "\n".join(
    f"- {name}: {topic['description']}" for name, topic in INDICATORS_BY_TOPIC.items()
)


@lru_cache(maxsize=1)
def load_countries() -> tuple[tuple[str, str, str], ...]:
    """Fetch every World Bank country once as (name, code, iso2) tuples.

    Aggregates such as 'World' are excluded. Failures raise and are not cached,
    so the next call retries.
    """
    api_url = get_required_env("WORLD_BANK_API_URL").rstrip("/")
    found = []
    page = 1
    while True:
        response = get(
            f"{api_url}/country",
            {"format": "json", "per_page": 400, "page": page},
        )
        metadata, countries = response.json()
        found.extend(
            (country["name"], country["id"], country["iso2Code"])
            for country in countries
            if country["region"]["id"] != "NA"
        )
        if page >= int(metadata["pages"]):
            return tuple(found)
        page += 1


def _as_list(value: list[str], transform: Callable[[str], str] = str) -> list[str]:
    """Strip whitespace, apply casing and remove duplicate list entries."""
    return list(dict.fromkeys(transform(item.strip()) for item in value))


@tool
def get_country_codes_world_bank(country_name: list[str]) -> str:
    """
    Look up World Bank country and territory codes from names or codes.

    Use this to get the three-letter codes that get_indicator_data_world_bank
    requires. It does not depend on the indicators, so it can be called in the
    same step as list_indicators_world_bank.

    Args:
        country_name: A JSON array of names/codes, such as ["United Kingdom"],
            ["United Kingdom", "France"] or ["GBR", "FRA"]. Always use an array,
            even for one item; never a plain or JSON-encoded string.
            Use full country names, not abbreviations
            or nicknames (write 'United Kingdom', not 'UK'). Partial names and
            two-letter codes are also accepted.

    Returns:
        JSON mapping each matching country name to its three-letter code, or a
        message if nothing matches. Aggregates such as 'World' are excluded.
    """
    queries = _as_list(country_name, str.casefold)
    if not queries or not all(queries):
        return "Please provide non-empty country names or codes."

    countries = load_countries()
    resolved = {}
    for query in queries:
        exact = {
            name: code
            for name, code, iso2 in countries
            if query in (name.casefold(), code.casefold(), iso2.casefold())
        }
        partial = {
            name: code for name, code, _ in countries if query in name.casefold()
        }
        resolved.update(exact or partial)
    if not resolved:
        return f"There are no countries matching '{country_name}'."

    return json.dumps(resolved, indent=2)


@tool(
    description=(
        "List the World Bank indicators available for one or more topics. "
        "Only indicators listed here can be fetched with "
        "get_indicator_data_world_bank, so call this to see which fit the claim. "
        "Pass several topics when the claim spans more than one.\n\n"
        f"Topics:\n{TOPIC_DESCRIPTIONS}\n\n"
        "Args:\n"
        "    topics: A JSON array of topic strings, for example "
        '["migration"] or ["migration", "labor_income"]. Always use an array, '
        "even for one item; never a plain or JSON-encoded string.\n\n"
        "Returns:\n"
        "    JSON mapping each topic to its indicators. Each has a code, name, "
        "unit and a hint on what it does and does not measure. "
        "Invalid topics return an error message listing valid topics."
    )
)
def list_indicators_world_bank(topics: list[str]) -> str:
    requested = _as_list(topics)
    if not requested:
        return (
            "Please provide at least one topic. "
            f"Valid topics: {list(INDICATORS_BY_TOPIC)}."
        )
    unknown = [topic for topic in requested if topic not in INDICATORS_BY_TOPIC]
    if unknown:
        return (
            f"[Tool Error]: Unknown topics: {unknown}. "
            f"Valid topics: {list(INDICATORS_BY_TOPIC)}."
        )
    result = {
        topic: [
            {
                "code": code,
                "name": entry["name"],
                "unit": entry["unit"],
                "hint": entry["hint"],
            }
            for code, entry in INDICATORS_BY_TOPIC[topic]["indicators"].items()
        ]
        for topic in requested
    }
    return json.dumps(result, indent=2)


@tool
def get_indicator_data_world_bank(
    indicator_codes: list[str],
    country_codes: list[str],
    year_start: int,
    year_end: int,
) -> str:
    """Retrieve World Bank indicator values over an inclusive year range.

    Only indicator codes returned by list_indicators_world_bank are accepted, and
    country codes must come from get_country_codes_world_bank. Never guess either.

    All Args are required. Always pass indicator_codes and country_codes as
    JSON arrays, even for one item; never plain or JSON-encoded strings.

    Args:
        indicator_codes: A JSON array of indicator codes, such as
            ["NY.GDP.MKTP.CD"].
        country_codes: A JSON array of three-letter World Bank country codes,
            such as ["GBR"] or ["GBR", "FIN"].
        year_start: First year, inclusive, for example 2015.
        year_end: Last year, inclusive, for example 2021.

    Returns:
        JSON with data (one record per country, indicator and year, oldest first,
        each with its unit), no_figure_for (series and years with no value),
        sources (per indicator: the World Bank dataset, the original data
        provider, a methodology note and the dataset's last update date) and
        source_urls (the requests made, for citing the source). Otherwise a
        message if the arguments are invalid or no data is found.
    """
    if not 1000 <= year_start <= year_end <= 9999:
        return "Please provide four-digit years with year_start <= year_end."

    requested = _as_list(indicator_codes)
    if not requested or not all(requested):
        return "Please provide non-empty indicator codes."

    unknown = [code for code in requested if code not in INDICATORS_BY_CODE]
    if unknown:
        return (
            f"[Tool Failure]: {unknown} are not in the available indicator list. "
            "Use only codes returned by list_indicators_world_bank; do not guess."
        )

    countries = _as_list(country_codes, str.upper)
    if not countries or any(
        len(code) != 3 or not code.isascii() or not code.isalpha() for code in countries
    ):
        return (
            "Please provide three-letter country codes "
            "from get_country_codes_world_bank."
        )

    api_url = get_required_env("WORLD_BANK_API_URL").rstrip("/")
    rows, no_figure, source_urls, sources = [], [], [], {}
    for code in requested:
        indicator = INDICATORS_BY_CODE[code]
        url = f"{api_url}/country/{';'.join(countries)}/indicator/{code}"
        missing_years = {}  # country code -> years the World Bank has no value for
        page, pages = 0, 1
        while page < pages:
            page += 1
            response = get(
                url,
                {
                    "format": "json",
                    "date": f"{year_start}:{year_end}",
                    "source": indicator["source"],
                    "per_page": 2000,
                    "page": page,
                },
            )
            payload = response.json()
            # A rejected request (e.g. unknown country) comes back as one message.
            if len(payload) != 2:
                raise ValueError(f"The World Bank rejected the request: {payload}")
            metadata, records = payload
            pages = int(metadata["pages"])
            source_urls.append(response.url)

            for record in records or []:
                country = record["countryiso3code"]
                if record["value"] is None:
                    missing_years.setdefault(country, []).append(int(record["date"]))
                    continue
                rows.append(
                    {
                        "indicator": code,
                        "indicator_name": indicator["name"],
                        "unit": indicator["unit"],
                        "country": record["country"]["value"],
                        "country_code": country,
                        "year": int(record["date"]),
                        "value": record["value"],
                    }
                )

        no_figure += [
            {"indicator": code, "country_code": country, "years": sorted(years)}
            for country, years in missing_years.items()
        ]

        # Who produced the figures: the dataset is not the original data provider.
        about = get(f"{api_url}/indicator/{code}", {"format": "json"})
        details = about.json()[1][0]
        source_urls.append(about.url)
        sources[code] = {
            "dataset": details["source"]["value"],
            "provider": "; ".join(
                line.strip("; ") for line in details["sourceOrganization"].splitlines()
            ),
            "methodology": details["sourceNote"],
            "dataset_last_updated": metadata.get("lastupdated"),
        }

    if not rows and not no_figure:
        return "No data found for the requested indicators, countries, and years."

    rows.sort(key=lambda r: (r["country_code"], r["indicator"], r["year"]))
    return json.dumps(
        {
            "data": rows,
            "no_figure_for": no_figure,
            "sources": sources,
            "source_urls": source_urls,
        },
        indent=2,
    )
