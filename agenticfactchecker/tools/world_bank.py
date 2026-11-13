import json
from typing import Literal

from langchain_core.tools import tool

from agenticfactchecker.tools.utils.world_bank import (
    LOOKUP_ERRORS,
    UnexpectedResponse,
    as_list,
    describe_error,
    fetch_series,
    get_indicator,
    load_countries,
    load_indicators,
    match_countries,
    topic_descriptions,
)

# One of the topic names in world_bank_indicators.json; shown to the model as an enum.
Topic = Literal[tuple(topic_descriptions())]


@tool
def get_country_codes_world_bank(country_name: str | list[str]) -> str:
    """
    Look up World Bank country and territory codes from names or codes.

    Use this to get the three-letter codes that get_indicator_data_world_bank
    requires. It does not depend on the indicators, so it can be called in the
    same step as list_indicators_world_bank.

    Args:
        country_name: One name/code or a list, such as ['United Kingdom', 'France']
            or ['GBR', 'FRA']. Use full official country names, not abbreviations
            or nicknames (write 'United Kingdom', not 'UK'). Partial names and
            two-letter codes are also accepted.

    Returns:
        JSON mapping each matching country name to its three-letter code, or a
        message if nothing matches. Aggregates such as 'World' are excluded.
    """
    queries = as_list(country_name, str.casefold)
    if not queries or not all(queries):
        return "Please provide non-empty country names or codes."

    try:
        countries = load_countries()
        resolved = {}
        for query in queries:
            resolved.update(match_countries(query, countries))
        if not resolved:
            return f"There are no countries matching '{country_name}'."

        return json.dumps(resolved, indent=2)

    except LOOKUP_ERRORS as exc:
        return (
            f"[Tool Failure]: Could not retrieve country codes for '{country_name}': "
            f"{describe_error(exc)}."
        )


def _list_indicators_description() -> str:
    """Build the tool description, so the model sees every topic and what it holds."""
    topics = "\n".join(f"- {t}: {d}" for t, d in topic_descriptions().items())
    return (
        "List the World Bank indicators available for one or more topics. "
        "Only indicators listed here can be fetched with "
        "get_indicator_data_world_bank, so call this to see which fit the claim. "
        "Pass several topics when the claim spans more than one.\n\n"
        f"Topics:\n{topics}\n\n"
        "Args:\n"
        "    topics: One topic or a list, for example "
        "['migration', 'labor_income'].\n\n"
        "Returns:\n"
        "    JSON mapping each topic to its indicators. Each has a code, name, "
        "unit and a hint on what it does and does not measure."
    )


@tool(description=_list_indicators_description())
def list_indicators_world_bank(topics: Topic | list[Topic]) -> str:
    requested = as_list(topics)
    catalogue = load_indicators()
    if not requested:
        return f"Please provide at least one topic. Valid topics: {list(catalogue)}."
    result = {
        topic: [
            {
                "code": code,
                "name": entry["name"],
                "unit": entry["unit"],
                "hint": entry["hint"],
            }
            for code, entry in catalogue[topic]["indicators"].items()
        ]
        for topic in requested
    }
    return json.dumps(result, indent=2)


@tool
def get_indicator_data_world_bank(
    indicator_codes: str | list[str],
    country_codes: str | list[str],
    year_start: int,
    year_end: int,
) -> str:
    """Retrieve World Bank indicator values over an inclusive year range.

    Only indicator codes returned by list_indicators_world_bank are accepted, and
    country codes must come from get_country_codes_world_bank. Never guess either.

    All Args are required.

    Args:
        indicator_codes: One indicator code or a list, such as ['NY.GDP.MKTP.CD'].
        country_codes: One three-letter World Bank country code or a list,
            such as ['GBR', 'FIN'].
        year_start: First year, inclusive, for example 2015.
        year_end: Last year, inclusive, for example 2021.

    Returns:
        JSON with data (one record per country, indicator and year, oldest first,
        each with its unit), no_figure_for (series and years with no value) and
        source_urls (the requests made, for citing the source). Otherwise a message
        if the arguments are invalid or no data is found.
    """
    if not 1000 <= year_start <= year_end <= 9999:
        return "Please provide four-digit years with year_start <= year_end."

    requested = as_list(indicator_codes)
    if not requested or not all(requested):
        return "Please provide non-empty indicator codes."

    entries = {code: get_indicator(code) for code in requested}
    unknown = [code for code, entry in entries.items() if entry is None]
    if unknown:
        return (
            f"[Tool Failure]: {unknown} are not in the available indicator list. "
            "Use only codes returned by list_indicators_world_bank; do not guess."
        )

    countries = as_list(country_codes, str.upper)
    if not countries or any(
        len(code) != 3 or not code.isascii() or not code.isalpha() for code in countries
    ):
        return (
            "Please provide three-letter country codes "
            "from get_country_codes_world_bank."
        )

    rows, no_figure, source_urls = [], [], []
    try:
        for code, entry in entries.items():
            found, missing, urls = fetch_series(
                code, entry, countries, year_start, year_end
            )
            rows += found
            source_urls += urls
            no_figure += [
                {"indicator": code, "country_code": country, "years": sorted(years)}
                for country, years in missing.items()
            ]
    except UnexpectedResponse as exc:
        return (
            f"[Tool Failure]: The World Bank returned {exc}. Check that the country "
            "codes came from get_country_codes_world_bank; do not guess them."
        )
    except LOOKUP_ERRORS as exc:
        return (
            "[Tool Failure]: Could not retrieve economic indicator data: "
            f"{describe_error(exc)}. If this was a timeout, retry once; if it "
            "fails again, report the data as unavailable."
        )

    if not rows and not no_figure:
        return "No data found for the requested indicators, countries, and years."

    rows.sort(key=lambda r: (r["country_code"], r["indicator"], r["year"]))
    return json.dumps(
        {"data": rows, "no_figure_for": no_figure, "source_urls": source_urls},
        indent=2,
    )
