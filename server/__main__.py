"""Run the MCP server: uv run python -m server"""
from server.main import mcp

mcp.run(transport="stdio")
