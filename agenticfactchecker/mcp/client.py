import asyncio

from mcp import Client
from mcp.types import TextContent, Tool


async def discover_tools(
    client: Client,
    allowed_names: set[str],
) -> list[Tool]:
    """Return allowed tools, raising if any required tool unavailable."""
    available = await client.list_tools()
    discovered_tools = available.tools
    discovered_tools_names = set(tool.name for tool in available.tools)

    missing = allowed_names - discovered_tools_names

    if missing:
        raise ValueError(f"Tool discovery missing allowed tools: {", ".join(missing)}")

    return [tool for tool in discovered_tools if tool.name in allowed_names]


async def main() -> None:
    allowed_names = set(["get_country_codes_world_bank"])

    async with Client("http://127.0.0.1:8001/mcp") as client:
        tools = await discover_tools(
            client=client,
            allowed_names=allowed_names,
        )

        print(tools)

        country = "United Kingdom"

        result = await client.call_tool(
            name="get_country_codes_world_bank", arguments={"country_name": [country]}
        )

        if result.is_error:
            raise RuntimeError("Country lookup failed on the MCP server")

        for block in result.content:
            if isinstance(block, TextContent):
                print(block.text)


if __name__ == "__main__":
    asyncio.run(main())
