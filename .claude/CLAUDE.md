# docker-mcp-weather

A Model Context Protocol (MCP) server exposing real-time weather data via HTTP. Uses FastMCP over Starlette + uvicorn, with Open-Meteo APIs (no API key required).

**Why these choices:**
- **FastMCP** (`stateless_http=True`, `json_response=True`): stateless request/response over plain HTTP — no SSE streaming complexity, easy to test and proxy.
- **Open-Meteo**: free, no API key, provides both geocoding and forecast in one provider.
- **Starlette + uvicorn**: lightweight ASGI layer for mounting FastMCP and injecting the `/health` route without full-framework overhead.

## Architecture

```
main.py                              # Entry point - runs uvicorn with src/server/app.py:app
pyproject.toml                       # Ruff linting configuration
requirements.txt                     # Runtime deps: httpx, mcp[cli], starlette, uvicorn
requirements-dev.txt                 # Dev deps: ruff, pytest, pytest-asyncio
src/server/app.py                    # Calls mcp.streamable_http_app() for full Starlette app with POST /mcp; inserts GET /health at route[0]
src/server/mcp_handler.py            # FastMCP instance; registers tool functions as MCP tools
src/tools/current_weather.py         # get_current_weather tool logic
src/tools/forecast.py                # get_forecast tool logic
src/clients/weather.py               # httpx client for Open-Meteo weather API
src/clients/geocoder.py              # httpx client for Open-Meteo geocoding API
src/wmo_codes.py                     # WMO weather code → human-readable description mapping
src/tests/test_app.py                # Integration tests for /health and /mcp routes
src/tests/test_current_weather.py    # Unit tests for get_current_weather (mocked clients)
src/tests/test_forecast.py           # Unit tests for get_forecast (mocked clients)
src/tests/test_weather.py            # Unit tests for weather API client
src/tests/test_geocoder.py           # Unit tests for geocoder client
src/tests/test_wmo_codes.py          # Unit tests for WMO code mapping
```

## Commands

```bash
# Local dev
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python main.py                  # Starts on port 8000 (override: PORT=9000 python main.py)

# Tests
pytest src/tests/               # All tests
pytest src/tests/test_app.py    # Single test file

# Linting (requires requirements-dev.txt)
pip install -r requirements-dev.txt
ruff check src/          # Check for lint errors
ruff format --check src/ # Check formatting without modifying
ruff check --fix src/    # Auto-fix fixable issues

# Docker
docker build -t mcp-weather .
docker run -d -p 8000:8000 mcp-weather
```

## Documentation

Extended documentation lives in `docs/`:
- @docs/REQUIREMENTS.md — functional requirements, status, and priority
- @docs/DESIGN.md — technology choices, interface contracts, key design decisions (intent)
- @docs/ARCHITECTURE.md — implemented architecture, component reference, data flows

Consult these before making changes to architecture, APIs, data models, or feature design.

## Extending

**To add a new weather tool:**
1. Create `src/tools/<tool_name>.py` with the async tool function.
2. Register it in `src/server/mcp_handler.py` with `@mcp.tool()`.
3. Add unit tests in `src/tests/test_<tool_name>.py` (mock geocoder + weather clients).
4. Add integration coverage in `src/tests/test_app.py` for the MCP `tools/call` path.
5. Run `ruff check --fix src/` and `ruff format src/` before committing.
6. Update `docs/REQUIREMENTS.md`, `docs/DESIGN.md`, and `docs/ARCHITECTURE.md`.

## MCP Endpoint

```
POST http://localhost:8000/mcp
Accept: application/json
```

With `json_response=True` and `stateless_http=True`, the server always returns JSON — SSE streaming is disabled. Do not rely on `text/event-stream` in Accept.

Tools: `get_current_weather(city, region?, country_code?)` and `get_forecast(city, region?, country_code?)`.

## Testing Notes

**`/mcp` tests require `starlette.testclient.TestClient`, not `httpx.AsyncClient`+`ASGITransport`.**
FastMCP's `StreamableHTTPSessionManager` requires lifespan startup/shutdown events that `ASGITransport` skips, causing a `RuntimeError`. Use `TestClient` with `with` context so lifespan fires.

**`base_url="http://localhost"` is required.** FastMCP's transport security rejects non-localhost hostnames (e.g. the default `"testserver"`) with HTTP 421. Always pass `base_url="http://localhost:8000"`.

**`StreamableHTTPSessionManager.run()` can only be called once per app instance.** Use `scope="module"` on the `TestClient` fixture so all `/mcp` tests share a single started instance.
