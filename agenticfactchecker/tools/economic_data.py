import json

import requests
from langchain_core.tools import tool


@tool
def get_country_codes_world_bank(country_name: str | list[str]) -> str:
    """
    Retrieve country and territory codes from the World Bank for downstream queries.

    Args:
        country_name: One name/code or a list, such as ['United Kingdom', 'France']
            or ['GBR', 'FRA']. Partial names and two-letter codes are also accepted.
    """
    names = [country_name] if isinstance(country_name, str) else country_name
    queries = list(dict.fromkeys(name.strip().casefold() for name in names))
    if not queries or not all(queries):
        return "Please provide non-empty country names or codes."

    matches = {query: {} for query in queries}
    exact_matches = {query: {} for query in queries}
    page = 1

    try:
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

                name = country["name"]
                code = country["id"]
                for query in queries:
                    if query in (
                        name.casefold(),
                        code.casefold(),
                        country["iso2Code"].casefold(),
                    ):
                        exact_matches[query][name] = code
                    if query in name.casefold() or query == code.casefold():
                        matches[query][name] = code

            if page >= int(metadata["pages"]):
                break
            page += 1

        resolved = {}
        for query in queries:
            resolved.update(exact_matches[query] or matches[query])
        if not resolved:
            return f"There are no countries matching '{country_name}'."

        return json.dumps(resolved, indent=2)

    except requests.RequestException, ValueError, KeyError, TypeError:
        return f"[Tool Failure]: Could not retrieve country codes for '{country_name}'."


@tool
def get_name_economic_indicators_world_bank(metric_topic: str | list[str]) -> str:
    """
    Retrieve indicator IDs, names, and descriptions matching any supplied topic.

    Args:
        metric_topic: One topic or a list, for example
            ['inflation', 'unemployment'].
    """
    topics = [metric_topic] if isinstance(metric_topic, str) else metric_topic
    queries = [topic.strip().casefold() for topic in topics]
    if not queries or not all(queries):
        return "Please provide non-empty search topics."

    matches = {}
    page = 1

    try:
        while True:
            response = requests.get(
                "https://api.worldbank.org/v2/source/2/indicator",
                params={"format": "json", "per_page": 2000, "page": page},
                timeout=30,
            )
            response.raise_for_status()
            metadata, indicators = response.json()

            for indicator in indicators:
                description = indicator.get("sourceNote", "")
                searchable_text = f"{indicator['name']} {description}".casefold()
                if any(query in searchable_text for query in queries):
                    matches[indicator["name"]] = {
                        "id": indicator["id"],
                        "description": description,
                    }

            if page >= int(metadata["pages"]):
                break
            page += 1

        if len(matches) == 0:
            return (
                "There are no economic indicators related to "
                f"metric_topic {metric_topic}."
            )
        else:
            return json.dumps(matches, indent=2)

    except requests.RequestException, ValueError, KeyError, TypeError:
        return (
            "[Tool Failure]: Could not find any economic indicators "
            f"related to metric_topic {metric_topic}."
        )


@tool
def get_data_economic_indicators_world_bank(
    economic_metric: str | list[str],
    country_code: str | list[str],
    year_start: int,
    year_end: int,
) -> str:
    """Retrieve indicators over an inclusive year range, with source URLs.

    Return a JSON object containing data and source_urls for the fetched pages.

    Args:
        economic_metric: One indicator ID or a list of IDs from
            get_name_economic_indicators_world_bank, such as NY.GDP.MKTP.CD.
            Search topics such as 'gdp' must first be resolved by that tool.
        country_code: One three-letter World Bank country code or a list,
            such as ['GBR', 'FRA']. Resolve names with get_country_codes_world_bank.
        year_start: First year, inclusive, for example 2015.
        year_end: Last year, inclusive, for example 2021.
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
            "forrom get_country_codes_world_bank."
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
                        "[Tool Failure]: The World Bank returned "
                        "an unexpected response."
                    )
                metadata, records = payload
                if records is not None and not isinstance(records, list):
                    return "[Tool Failure]: The World Bank returned unexpected records."
                results.extend(records or [])
                source_urls.append(response.url)
                if page >= int(metadata["pages"]):
                    break
                page += 1

        if not results:
            return "No data found for the requested indicators, countries, and years."
        return json.dumps({"data": results, "source_urls": source_urls}, indent=2)
    except requests.RequestException, ValueError, KeyError, TypeError:
        return "[Tool Failure]: Could not retrieve economic indicator data."
