"""Starlette ASGI application for the MCP weather server.

Uses FastMCP's built-in streamable HTTP transport which mounts a POST /mcp
route and handles all JSON-RPC 2.0 dispatch internally. This guarantees:
  - HTTP 200 for all valid JSON-RPC requests (even when tools return errors)
  - HTTP 400 only for malformed JSON (transport-level parse errors)
  - Full MCP protocol compliance: initialize, tools/list, tools/call

Exports:
    app: Starlette ASGI application, ready for uvicorn.
"""

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from src.server.mcp_handler import mcp

# FastMCP's streamable_http_app() returns a Starlette application with a
# POST /mcp route already configured and the full MCP JSON-RPC processor wired
# in. This is the preferred approach for mcp>=1.0 as it ensures complete
# protocol compliance without manual request parsing.
app = mcp.streamable_http_app()


async def health_check(request: Request) -> JSONResponse:
    """Health check endpoint for Docker HEALTHCHECK and orchestrators."""
    return JSONResponse({"status": "ok"}, status_code=200)


# Insert at position 0 so /health is matched before /mcp
app.routes.insert(0, Route("/health", health_check, methods=["GET"]))
