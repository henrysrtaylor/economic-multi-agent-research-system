from mcp import Client

from agenticfactchecker.mcp.client import call_mcp_tool


class MCPToolAdapter:
    """Expose an MCP tool through async invocation interface."""

    def __init__(
        self,
        name: str,
        client: Client,
    ) -> None:
        self.name = name
        self.client = client

    async def ainvoke(self, arguments: dict[str, object]) -> str:
        return await call_mcp_tool(self.client, self.name, arguments)
