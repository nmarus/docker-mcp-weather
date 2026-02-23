"""Tests for src/server/app.py — the Starlette ASGI application.

/health tests use httpx.ASGITransport for async in-process requests — the
health route is a plain Starlette Route with no lifespan dependency.

/mcp tests use Starlette's TestClient (sync) via a module-scoped fixture:
  - TestClient sends ASGI lifespan startup/shutdown events that FastMCP's
    StreamableHTTPSessionManager requires to initialize its task group.
    Plain ASGITransport skips lifespan and causes a RuntimeError.
  - The session manager's .run() can only be called once per app instance,
    so all /mcp tests share a single TestClient context (module scope).
  - base_url="http://localhost" avoids FastMCP's transport security rejecting
    the default "testserver" hostname with HTTP 421.
"""

import httpx
import pytest
from starlette.testclient import TestClient

from src.server.app import app

pytestmark = pytest.mark.unit


@pytest.fixture(scope="module")
def mcp_client():
    """Single TestClient shared across all /mcp tests in this module.

    Module scope ensures StreamableHTTPSessionManager.run() is called exactly
    once — the session manager raises RuntimeError if started more than once
    on the same app instance.
    """
    with TestClient(app, base_url="http://localhost:8000") as client:
        yield client


# ---------------------------------------------------------------------------
# /health endpoint — async tests via ASGITransport
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_health_returns_200():
    """GET /health returns HTTP 200."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/health")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_health_returns_json_ok():
    """GET /health body is exactly {"status": "ok"}."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/health")
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_health_content_type_is_json():
    """GET /health response has Content-Type: application/json."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/health")
    assert "application/json" in response.headers.get("content-type", "")


@pytest.mark.asyncio
async def test_health_post_not_allowed():
    """POST /health returns 405 Method Not Allowed (route is GET-only)."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/health")
    assert response.status_code == 405


# ---------------------------------------------------------------------------
# /mcp endpoint — sync tests via shared TestClient
# ---------------------------------------------------------------------------


def test_mcp_route_returns_200_on_initialize(mcp_client):
    """POST /mcp with a valid MCP initialize request returns HTTP 200."""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "0.1"},
        },
    }
    response = mcp_client.post(
        "/mcp",
        json=payload,
        headers={"Accept": "application/json, text/event-stream"},
    )
    assert response.status_code == 200


def test_mcp_initialize_returns_capabilities(mcp_client):
    """MCP initialize response includes a 'capabilities' object in the result."""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "0.1"},
        },
    }
    response = mcp_client.post(
        "/mcp",
        json=payload,
        headers={"Accept": "application/json, text/event-stream"},
    )
    data = response.json()
    assert "result" in data
    assert "capabilities" in data["result"]


def test_mcp_tools_list_returns_both_tools(mcp_client):
    """tools/list response includes get_current_weather and get_forecast."""
    payload = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
    response = mcp_client.post(
        "/mcp",
        json=payload,
        headers={"Accept": "application/json, text/event-stream"},
    )
    data = response.json()
    tool_names = [t["name"] for t in data["result"]["tools"]]
    assert "get_current_weather" in tool_names
    assert "get_forecast" in tool_names
