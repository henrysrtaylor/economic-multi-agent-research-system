from mcp.server import MCPServer

from agenticfactchecker.tools.web_news import search_web_news
from agenticfactchecker.tools.world_bank import (
    get_country_codes_world_bank,
    list_indicators_world_bank,
    get_indicator_data_world_bank,
    TOPIC_DESCRIPTIONS
)


mcp = MCPServer("Fact Checker Tools")


# MCP web news tools
@mcp.tool(name="search_web_news")
async def _search_web_news(
    query: str,
    region: str, 
    responseFilter: list,
) -> str:
    """Search web pages and news for evidence relevant to a claim or question.

    Use for current events or information needing external sources. Returns
    evidence and supporting citations, not a final fact-check verdict. One
    evidence item may have multiple citations.

    Args:
        query: Natural-language question or search terms. Include a timeframe
            when recency matters; it does not enforce a strict date filter.
        region: Supported two-letter country/region code. Shortlist:
            'GB' (United Kingdom), 'US' (United States), 'CA' (Canada),
            'AU' (Australia), 'FR' (France), 'DE' (Germany), 'IT' (Italy),
            'ES' (Spain), 'IN' (India), 'JP' (Japan), 'BR' (Brazil),
            'MX' (Mexico), 'ZA' (South Africa), 'CN' (China), 'RU' (Russia).
            Use 'GB', not 'UK', for the United Kingdom.
        responseFilter: Eligible result categories: ['web'], ['news'] or
            ['web', 'news']. Allowing both does not guarantee both are returned.

    Returns:
        JSON string containing a list of evidence objects with type, source
        and content fields. Each source string includes a title, URL and
        last-updated timestamp when available; this is not necessarily the
        publication date. An empty list means no evidence was returned.
        Returns a '[Tool Error]' message for a missing API key or invalid
        argument types, or '[Tool Failure]' if retrieved evidence is quarantined
        by Prompt Shields. No evidence from that search is returned when blocked.

    Raises:
        requests.RequestException: An HTTP request fails after any retries.
        ValueError: WEBIQ_API_URL is missing or the response is not valid JSON.
        RuntimeError: Content Safety fails or returns incomplete screening results.
        azure.core.exceptions.AzureError: Content Safety authentication fails.
    """
    return await search_web_news.ainvoke(
        {
            "query": query,
            "region": region,
            "responseFilter": responseFilter,       
        }
    )


# MCP world bank tools
@mcp.tool(name="get_country_codes_world_bank")
async def _get_country_codes_world_bank(country_name: list[str]) -> str:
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
    # Invoke with dictionary keyword as its a Langchain tool
    return await get_country_codes_world_bank.ainvoke(
        {"country_name": country_name}
    )


@mcp.tool(
    name="list_indicators_world_bank",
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
async def _list_indicators_world_bank(topics: list[str]) -> str:
    # Invoke with dictionary keyword as its a Langchain tool
    return await list_indicators_world_bank.ainvoke(
        {"topics": topics}
    )


@mcp.tool(name="get_indicator_data_world_bank")
async def _get_indicator_data_world_bank(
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
    return await get_indicator_data_world_bank.ainvoke(
        {
            "indicator_codes": indicator_codes,
            "country_codes": country_codes,
            "year_start": year_start,
            "year_end": year_end,
        }
    )
    

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8001,
    )
    