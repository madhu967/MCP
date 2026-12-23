from fastmcp import FastMCP

mcp=FastMCP(
    name="Simple MCP Server"
)


@mcp.tool
def add(a: int, b: int) -> int:
    """Accepts two integers and returns their sum."""
    return a + b



### transport =>  stdio, http
mcp.run(transport="streamable-http")