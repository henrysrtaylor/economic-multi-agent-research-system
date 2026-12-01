import asyncio 

from mcp import Client
from mcp.types import TextContent


async def main() -> None:
    async with Client("http://127.0.0.1:8001/mcp") as client:
        available = await client.list_tools()
        
        for tool in available.tools:
            print("Tools: ", tool.name)
        
        country = "United Kingdom"
        
        result = await client.call_tool(
            name="_get_country_codes_world_bank", 
            arguments={"country_name": [country]}
        )
        
        if result.is_error:
            raise RuntimeError("Country lookup failed on the MCP server")
        
        for block in result.content:
            if isinstance(block, TextContent):
                print(block.text)
        
        
            
if __name__ == "__main__":
    asyncio.run(main())
    