# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

A Model Context Protocol (MCP) server exposing real-time weather data via HTTP. Uses FastMCP over Starlette + uvicorn, with Open-Meteo APIs (no API key required).

## Commands

```bash
# Local dev
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python main.py                  # Starts on port 8000 (override: PORT=9000 python main.py)

# Tests
pytest src/tests/               # All tests
pytest src/tests/test_app.py    # Single test file

# Docker
docker build -t mcp-weather .
docker run -d -p 8000:8000 mcp-weather
```

## Architecture

```
main.py                         # Entry point — runs uvicorn with src/server/app.py:app
src/server/app.py               # Starlette ASGI app; mounts FastMCP at POST /mcp, adds GET /health
src/server/mcp_handler.py       # FastMCP instance; registers tool functions as MCP tools
src/tools/current_weather.py    # get_current_weather tool logic
src/tools/forecast.py           # get_forecast tool logic
src/clients/weather.py          # httpx client for Open-Meteo weather API
src/clients/geocoder.py         # httpx client for Open-Meteo geocoding API
src/wmo_codes.py                # WMO weather code → human-readable description mapping
```

**Request flow:** MCP JSON-RPC POST → FastMCP dispatch → tool function → geocoder (city→lat/lon) → weather API → formatted string response.

**Key design decisions:**
- FastMCP is configured with `stateless_http=True` and `json_response=True` — no SSE streaming, pure JSON responses.
- The `/health` route is inserted at index 0 in Starlette's route list to ensure it matches before `/mcp`.
- Docker `HEALTHCHECK` hardcodes port 8000; the `PORT` env var does not affect it (Docker limitation).
- FastMCP auto-enables DNS rebinding protection when `host="127.0.0.1"` (its default), allowing only `localhost:*`, `127.0.0.1:*`, `[::1]:*`. The Host header must include a port — plain `localhost` is rejected with HTTP 421. Tests using `TestClient` must use `base_url="http://localhost:8000"` (with port).

## MCP Endpoint

```
POST http://localhost:8000/mcp
Accept: application/json, text/event-stream
```

Tools: `get_current_weather(city, region?, country_code?)` and `get_forecast(city, region?, country_code?)`.
