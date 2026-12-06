"""Instans FastMCP bersama."""
from fastmcp import FastMCP

mcp = FastMCP("sinta")
READ_ONLY = {"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True}
