from mcp.server import MCPServer

from agenticfactchecker.tools.world_bank import (
    get_country_codes_world_bank,
    list_indicators_world_bank,
    get_indicator_data_world_bank,
    TOPIC_DESCRIPTIONS
)


mcp = MCPServer("Fact Checker Tools")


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
    