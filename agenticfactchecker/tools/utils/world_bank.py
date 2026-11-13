"""World Bank API requests (with a retry) and the cached country list."""

from functools import lru_cache

import requests

API_URL = "https://api.worldbank.org/v2"

# The World Bank API is slow at times, so wait longer and retry once on timeouts.
REQUEST_TIMEOUT = 45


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
