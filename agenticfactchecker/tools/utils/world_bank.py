"""World Bank helpers for the tools: the curated indicator list and API plumbing."""

import json
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

import requests

LOOKUP_ERRORS = (requests.RequestException, ValueError, KeyError, TypeError)

API_URL = "https://api.worldbank.org/v2"

# The World Bank API is slow at times, so wait longer and retry once on timeouts.
REQUEST_TIMEOUT = 45

DATA_FILE = Path(__file__).parent / "world_bank_indicators.json"


@lru_cache(maxsize=1)
def load_indicators() -> dict[str, dict]:
    """Return {topic: {"description": str, "indicators": {code: entry}}}."""
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def topic_descriptions() -> dict[str, str]:
    """Return {topic: one-line description}, small enough to show a model up front."""
    return {topic: data["description"] for topic, data in load_indicators().items()}


@lru_cache(maxsize=1)
def _by_code() -> dict[str, dict]:
    """Flatten the topic grouping into one lookup keyed by indicator code.

    Each value is the indicator's entry plus its own "code" and "topic", e.g.
    {"SM.POP.NETM": {"name": "Net migration", "unit": "people", "source": 2,
                     "hint": "...", "code": "SM.POP.NETM", "topic": "migration"}}
    Built once and cached, so get_indicator is a plain dictionary read.
    """
    return {
        code: {**entry, "code": code, "topic": topic}
        for topic, data in load_indicators().items()
        for code, entry in data["indicators"].items()
    }


def get_indicator(code: str) -> dict | None:
    """Look up one curated indicator by its World Bank code.

    Returns the entry (name, unit, source, hint, code, topic), or None if the code
    is not in the curated list. None is how invented or mistyped codes are rejected.
    Surrounding spaces are ignored; the match is otherwise exact and case-sensitive.
    """
    return _by_code().get(code.strip())


class UnexpectedResponse(Exception):
    """The World Bank answered, but not in the shape a data request should have."""


def get(url: str, params: dict) -> requests.Response:
    """GET a World Bank URL, retrying once on a timeout or connection failure."""
    for attempt in (1, 2):
        try:
            response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            return response
        except requests.Timeout, requests.ConnectionError:
            if attempt == 2:
                raise


def describe_error(exc: Exception) -> str:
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


def as_list(value: str | list[str], transform: Callable[[str], str] = str) -> list[str]:
    """Accept one string or a list; return stripped, transformed, unique values."""
    values = [value] if isinstance(value, str) else value
    return list(dict.fromkeys(transform(item.strip()) for item in values))


@lru_cache(maxsize=1)
def load_countries() -> tuple[tuple[str, str, str], ...]:
    """Fetch every World Bank country once as (name, code, iso2) tuples.

    Aggregates such as 'World' are excluded. Failures raise and are not cached,
    so the next call retries.
    """
    found = []
    page = 1
    while True:
        response = get(
            f"{API_URL}/country",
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


def preload_world_bank_data() -> None:
    """Fetch and cache the country lookup so the first query is fast."""
    try:
        load_countries()
    except LOOKUP_ERRORS:
        pass  # Not cached on failure, so the tool retries on first use.


def match_countries(query: str, countries: tuple[tuple[str, str, str], ...]) -> dict:
    """Return {name: code} for a lowercase name or code; exact matches beat partial."""
    exact = {
        name: code
        for name, code, iso2 in countries
        if query in (name.casefold(), code.casefold(), iso2.casefold())
    }
    partial = {
        name: code
        for name, code, _ in countries
        if query in name.casefold() or query == code.casefold()
    }
    return exact or partial


def fetch_series(
    code: str, entry: dict, country_codes: list[str], year_start: int, year_end: int
) -> tuple[list[dict], dict[str, list[int]], list[str]]:
    """Fetch one indicator for several countries and a year range.

    Returns (rows, missing, urls): rows are years with a value, missing maps a
    country code to the years with no value, urls are the requests made.
    Raises UnexpectedResponse if the World Bank rejects the request.
    """
    url = f"{API_URL}/country/{';'.join(country_codes)}/indicator/{code}"
    rows, missing, urls = [], {}, []
    page = 1
    while True:
        response = get(
            url,
            {
                "format": "json",
                "date": f"{year_start}:{year_end}",
                "source": entry["source"],
                "per_page": 2000,
                "page": page,
            },
        )
        payload = response.json()
        if not isinstance(payload, list) or len(payload) != 2:
            raise UnexpectedResponse(
                f"an unexpected response for indicator '{code}' and countries "
                f"{country_codes}"
            )
        metadata, records = payload
        if records is not None and not isinstance(records, list):
            raise UnexpectedResponse(f"records in an unexpected format for '{code}'")

        for record in records or []:
            country = record["countryiso3code"]
            if record["value"] is None:
                missing.setdefault(country, []).append(int(record["date"]))
                continue
            rows.append(
                {
                    "indicator": code,
                    "indicator_name": entry["name"],
                    "unit": entry["unit"],
                    "country": record["country"]["value"],
                    "country_code": country,
                    "year": int(record["date"]),
                    "value": record["value"],
                }
            )
        urls.append(response.url)
        if page >= int(metadata["pages"]):
            return rows, missing, urls
        page += 1
