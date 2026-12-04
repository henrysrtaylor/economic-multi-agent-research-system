import asyncio

from mcp import Client
from mcp.types import TextContent, Tool


def mcp_to_openai_tools(tools: list[Tool]) -> list[dict]:
    """Format mcp response to correspond to openai tool calling format."""
    formatted_tools: list[dict] = []
    for tool in tools:
        formatted_tools.append(
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.input_schema,
                },
            },
        )
    return formatted_tools


async def call_mcp_tool(
    client: Client,
    name: str,
    arguments: dict[str, object],
) -> str:
    """Invoke an MCP tool and return its text result."""
    result = await client.call_tool(
        name=name,
        arguments=arguments,
    )

    if result.is_error:
        raise RuntimeError(f"Tool {name} failed on the MCP server")

    # expect only text content, so raise for non text type
    texts: list[str] = []
    for block in result.content:
        if isinstance(block, TextContent):
            texts.append(block.text)
        else:
            raise ValueError(f"Tool {name}: unexpected content type returned.")

    return "\n".join(texts)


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
        raise ValueError(f"Tool discovery missing allowed tools: {', '.join(missing)}")

    return [tool for tool in discovered_tools if tool.name in allowed_names]


async def main() -> None:
    from agenticfactchecker.mcp.adapter import MCPToolAdapter

    async with Client("http://127.0.0.1:8001/mcp") as client:
        tools = await discover_tools(
            client,
            allowed_names={"get_country_codes_world_bank"},
        )
        print([tool.name for tool in tools])

        tool = MCPToolAdapter(
            name="get_country_codes_world_bank",
            client=client,
        )
        response = await tool.ainvoke({"country_name": ["United Kingdom"]})
        print(response)


if __name__ == "__main__":
    asyncio.run(main())
