import json
from functools import lru_cache

import requests
from langchain_core.tools import tool

LOOKUP_ERRORS = (requests.RequestException, ValueError, KeyError, TypeError)


def _describe_error(exc: Exception) -> str:
    """Explain a failed World Bank call so the caller can decide what to do next."""
    if isinstance(exc, requests.Timeout):
        return "the World Bank API timed out; it may be slow or unavailable"
    if isinstance(exc, requests.ConnectionError):
        return "could not connect to the World Bank API"
    if isinstance(exc, requests.HTTPError):
        status = exc.response.status_code if exc.response is not None else "unknown"
        return f"the World Bank API returned HTTP {status}"
    if isinstance(exc, ValueError):
        return "the World Bank API returned a response that was not valid JSON"
    if isinstance(exc, requests.RequestException):
        return f"the request failed ({type(exc).__name__})"
    return "the World Bank API returned data in an unexpected format"


def _rank(name: str, queries: list[str]) -> tuple[int, int]:
    """Sort key: exact match, then starts-with, then the rest; shorter names first."""
    name = name.casefold()
    if name in queries:
        group = 0
    elif any(name.startswith(query) for query in queries):
        group = 1
    else:
        group = 2
    return (group, len(name))  # group decides first; length only breaks ties


@lru_cache(maxsize=1)
def _load_countries() -> tuple[tuple[str, str, str], ...]:
    """Fetch every World Bank country once as (name, code, iso2) tuples.

    Aggregates such as 'World' are excluded. Failures raise and are not cached,
    so the next call retries.
    """
    countries_found = []
    page = 1
    while True:
        response = requests.get(
            "https://api.worldbank.org/v2/country",
            params={"format": "json", "per_page": 400, "page": page},
            timeout=30,
        )
        response.raise_for_status()
        metadata, countries = response.json()

        for country in countries:
            if country["region"]["id"] == "NA":
                continue
            countries_found.append(
                (country["name"], country["id"], country["iso2Code"])
            )

        if page >= int(metadata["pages"]):
            break
        page += 1
    return tuple(countries_found)


@lru_cache(maxsize=1)
def _load_indicators() -> tuple[tuple[str, str, str], ...]:
    """Fetch every World Bank indicator once as (id, name, description) tuples.

    Failures raise and are not cached, so the next call retries.
    """
    indicators_found = []
    page = 1
    while True:
        response = requests.get(
            "https://api.worldbank.org/v2/source/2/indicator",
            params={"format": "json", "per_page": 2000, "page": page},
            timeout=30,
        )
        response.raise_for_status()
        metadata, indicators = response.json()

        for indicator in indicators:
            indicators_found.append(
                (
                    indicator["id"],
                    indicator["name"],
                    indicator.get("sourceNote", ""),
                )
            )

        if page >= int(metadata["pages"]):
            break
        page += 1
    return tuple(indicators_found)


def preload_world_bank_data() -> None:
    """Fetch and cache the country and indicator lookups so the first query is fast."""
    try:
        _load_countries()
        _load_indicators()
    except LOOKUP_ERRORS:
        pass  # Not cached on failure, so the tools retry on first use.


@tool
def get_country_codes_world_bank(country_name: str | list[str]) -> str:
    """
    Look up World Bank country and territory codes from names or codes.

    Use this first to get the three-letter codes that
    get_data_economic_indicators_world_bank requires.

    Args:
        country_name: One name/code or a list, such as ['United Kingdom', 'France']
            or ['GBR', 'FRA']. Partial names and two-letter codes are also accepted.

    Returns:
        JSON mapping each matching country name to its three-letter code, or a
        message if nothing matches. Aggregates such as 'World' are excluded.
    """
    names = [country_name] if isinstance(country_name, str) else country_name
    queries = list(dict.fromkeys(name.strip().casefold() for name in names))
    if not queries or not all(queries):
        return "Please provide non-empty country names or codes."

    matches = {query: {} for query in queries}
    exact_matches = {query: {} for query in queries}

    try:
        for name, code, iso2_code in _load_countries():
            for query in queries:
                if query in (name.casefold(), code.casefold(), iso2_code.casefold()):
                    exact_matches[query][name] = code
                if query in name.casefold() or query == code.casefold():
                    matches[query][name] = code

        resolved = {}
        for query in queries:
            resolved.update(exact_matches[query] or matches[query])
        if not resolved:
            return f"There are no countries matching '{country_name}'."

        return json.dumps(resolved, indent=2)

    except LOOKUP_ERRORS as exc:
        return (
            f"[Tool Failure]: Could not retrieve country codes for '{country_name}': "
            f"{_describe_error(exc)}."
        )


@tool
def get_name_economic_indicators_world_bank(metric_topic: str | list[str]) -> str:
    """
    Search World Bank indicators by name to find the ID of the one you need.

    Use this to get the indicator ID for get_data_economic_indicators_world_bank.
    Only indicator names are searched, not their descriptions.

    Args:
        metric_topic: One topic or a list, for example
            ['inflation', 'unemployment']. Indicators matching any topic are returned.

    Returns:
        JSON with total_matches and indicators (each with an id and a truncated
        description). At most 10 are shown. If total_matches is higher, a note says
        so; search again with a more specific topic.
    """
    TRUNC_CHARACTERS = 200
    MAX_MATCHES_RETURNED = 6

    topics = [metric_topic] if isinstance(metric_topic, str) else metric_topic
    queries = [topic.strip().casefold() for topic in topics]
    if not queries or not all(queries):
        return "Please provide non-empty search topics."

    matches = {}

    try:
        for indicator_id, name, description in _load_indicators():
            if any(query in name.casefold() for query in queries):
                matches[name] = {
                    "id": indicator_id,
                    "description": description[:TRUNC_CHARACTERS],
                }

        total_matches = len(matches)
        ranked = sorted(matches.items(), key=lambda item: _rank(item[0], queries))
        shown = dict(ranked[:MAX_MATCHES_RETURNED])

        if total_matches == 0:
            return (
                "There are no economic indicators related to "
                f"metric_topic {metric_topic}."
            )

        result = {"total_matches": total_matches, "indicators": shown}
        if total_matches > MAX_MATCHES_RETURNED:
            result["note"] = (
                f"Showing {MAX_MATCHES_RETURNED} of {total_matches} matches. "
                "Search with a more specific topic to narrow the results."
            )
        return json.dumps(result, indent=2)

    except LOOKUP_ERRORS as exc:
        return (
            "[Tool Failure]: Could not search economic indicators for "
            f"metric_topic {metric_topic}: {_describe_error(exc)}."
        )


@tool
def get_data_economic_indicators_world_bank(
    economic_metric: str | list[str],
    country_code: str | list[str],
    year_start: int,
    year_end: int,
) -> str:
    """Retrieve World Bank indicator values over an inclusive year range.

    Get the country codes and indicator IDs first, using
    get_country_codes_world_bank and get_name_economic_indicators_world_bank.

    If you are comparing several years which are more than 5 years apart,
    call this tool multiple times so you get exact figures.
    
    All Args are required.

    Args:
        economic_metric: One indicator ID or a list of IDs from
            get_name_economic_indicators_world_bank, such as NY.GDP.MKTP.CD.
            Search topics such as 'gdp' must first be resolved by that tool.
        country_code: One three-letter World Bank country code or a list,
            such as ['GBR', 'FRA']. Resolve names with get_country_codes_world_bank.
        year_start: First year, inclusive, for example 2015.
        year_end: Last year, inclusive, for example 2021.

    Returns:
        JSON with data (one record per country, indicator and year; a value may be
        null if no figure is available) and source_urls (the requests made, for
        citing the source). Otherwise a message if the arguments are invalid or
        no data is found.
    """
    if not 1000 <= year_start <= year_end <= 9999:
        return "Please provide four-digit years with year_start <= year_end."

    metrics = [economic_metric] if isinstance(economic_metric, str) else economic_metric
    indicator_ids = list(dict.fromkeys(metric.strip() for metric in metrics))
    if not indicator_ids or not all(indicator_ids):
        return "Please provide non-empty World Bank indicator IDs."

    codes = [country_code] if isinstance(country_code, str) else country_code
    country_codes = list(dict.fromkeys(code.strip().upper() for code in codes))
    if not country_codes or any(
        len(code) != 3 or not code.isascii() or not code.isalpha()
        for code in country_codes
    ):
        return (
            "Please provide three-letter country codes "
            "from get_country_codes_world_bank."
        )

    country_codes_path = ";".join(country_codes)
    results = []
    source_urls = []
    try:
        for indicator_id in indicator_ids:
            page = 1
            while True:
                response = requests.get(
                    f"https://api.worldbank.org/v2/country/{country_codes_path}/indicator/{indicator_id}",
                    params={
                        "format": "json",
                        "date": f"{year_start}:{year_end}",
                        "source": 2,
                        "per_page": 2000,
                        "page": page,
                    },
                    timeout=30,
                )
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, list) or len(payload) != 2:
                    return (
                        "[Tool Failure]: The World Bank returned an unexpected "
                        f"response for indicator '{indicator_id}' and countries "
                        f"{country_codes}. Check that the indicator ID came from "
                        "get_name_economic_indicators_world_bank and the country "
                        "codes from get_country_codes_world_bank; do not guess IDs."
                    )
                metadata, records = payload
                if records is not None and not isinstance(records, list):
                    return (
                        "[Tool Failure]: The World Bank returned records in an "
                        f"unexpected format for '{indicator_id}'."
                    )
                results.extend(records or [])
                source_urls.append(response.url)
                if page >= int(metadata["pages"]):
                    break
                page += 1

        if not results:
            return "No data found for the requested indicators, countries, and years."
        return json.dumps({"data": results, "source_urls": source_urls}, indent=2)
    except LOOKUP_ERRORS as exc:
        return (
            "[Tool Failure]: Could not retrieve economic indicator data: "
            f"{_describe_error(exc)}. If this was a timeout, retry once; if it "
            "fails again, report the data as unavailable."
        )
