from anyio.from_thread import BlockingPortal
from mcp import Client

from agenticfactchecker.mcp.client import call_mcp_tool


class MCPToolAdapter:
    """Expose an MCP tool through sync invocation interface."""

    def __init__(
        self,
        name: str,
        client: Client,
        portal: BlockingPortal,
    ) -> None:
        self.name = name
        self.client = client
        self.portal = portal

    def invoke(self, arguments: dict[str, object]) -> str:
        response = self.portal.call(
            call_mcp_tool,
            self.client,
            self.name,
            arguments,
        )
        return response
