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
requirements-dev.txt                 # Dev deps: ruff, pytest, pytest-asyncio, pytest-cov, bandit, safety
.pre-commit-config.yaml              # Pre-commit hooks: trailing-whitespace, ruff, ruff-format
.github/workflows/ci.yml             # CI: lint, unit tests (with coverage gate), security scan
.github/workflows/docker.yml         # Docker: multi-platform build + push to GHCR + Trivy scan (blocking step uses ignore-unfixed: true)
.github/dependabot.yml               # Dependabot: weekly pip, actions, docker updates
.github/CODEOWNERS                   # Code ownership: @nmarus owns all paths
.github/pull_request_template.md     # PR checklist template
src/server/app.py                    # Calls mcp.streamable_http_app() for full Starlette app with POST /mcp; inserts GET /health at route[0]
src/server/mcp_handler.py            # FastMCP instance; registers tool functions as MCP tools
src/tools/current_weather.py         # get_current_weather tool logic
src/tools/forecast.py                # get_forecast tool logic
src/clients/weather.py               # httpx client for Open-Meteo weather API
src/clients/geocoder.py              # httpx client for Open-Meteo geocoding API
src/wmo_codes.py                     # WMO weather code → human-readable description mapping
src/tests/test_app.py                # Tests for /health and /mcp routes (all marked unit)
src/tests/test_current_weather.py    # Tests for get_current_weather (unit: mocked; integration: live API)
src/tests/test_forecast.py           # Tests for get_forecast (unit: mocked; integration: live API)
src/tests/test_weather.py            # Tests for weather API client (unit: mocked; integration: live API)
src/tests/test_geocoder.py           # Tests for geocoder client (unit: mocked; integration: live API)
src/tests/test_wmo_codes.py          # Tests for WMO code mapping (all marked unit)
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
pytest -m unit                  # Unit tests only (no network)
pytest -m integration           # Integration tests only (requires internet)
pytest -m unit --cov=src --cov-report=term-missing  # Unit tests with coverage

# Linting (requires requirements-dev.txt)
pip install -r requirements-dev.txt
ruff check src/          # Check for lint errors
ruff format --check src/ # Check formatting without modifying
ruff check --fix src/    # Auto-fix fixable issues

# Security scanning (requires requirements-dev.txt)
bandit -r src/ -c pyproject.toml  # SAST scan
safety check -r requirements.txt  # Dependency vulnerability check

# Pre-commit hooks
pip install pre-commit && pre-commit install  # Install hooks once
pre-commit run --all-files                    # Run manually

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
3. Add unit tests in `src/tests/test_<tool_name>.py` (mock geocoder + weather clients); annotate with `@pytest.mark.unit`.
4. Add integration tests hitting the live API; annotate with `@pytest.mark.integration`.
5. Add integration coverage in `src/tests/test_app.py` for the MCP `tools/call` path.
6. Run `ruff check --fix src/` and `ruff format src/` before committing.
7. Update `docs/REQUIREMENTS.md`, `docs/DESIGN.md`, and `docs/ARCHITECTURE.md`.

## MCP Endpoint

```
POST http://localhost:8000/mcp
Accept: application/json
```

With `json_response=True` and `stateless_http=True`, the server always returns JSON — SSE streaming is disabled. Do not rely on `text/event-stream` in Accept.

Tools: `get_current_weather(city, region?, country_code?)` and `get_forecast(city, region?, country_code?)`.

## Security Scanning Notes

**Trivy blocking scan uses `ignore-unfixed: true`.** The blocking step (`exit-code: "1"`) skips
findings with no upstream fix available. The SARIF step does NOT use `ignore-unfixed`, so all
findings (including unfixed) are still uploaded to the GitHub Security tab for visibility.

Rationale: CVE-2026-0861 (glibc HIGH, `python:3.14-slim`) has no fix — blocking on it is
counterproductive. If a new unfixable CVE appears and CI fails, add `ignore-unfixed: true` to
the blocking step rather than pinning or suppressing by ID.

## Testing Notes

**`/mcp` tests require `starlette.testclient.TestClient`, not `httpx.AsyncClient`+`ASGITransport`.**
FastMCP's `StreamableHTTPSessionManager` requires lifespan startup/shutdown events that `ASGITransport` skips, causing a `RuntimeError`. Use `TestClient` with `with` context so lifespan fires.

**`base_url="http://localhost"` is required.** FastMCP's transport security rejects non-localhost hostnames (e.g. the default `"testserver"`) with HTTP 421. Always pass `base_url="http://localhost:8000"`.

**`StreamableHTTPSessionManager.run()` can only be called once per app instance.** Use `scope="module"` on the `TestClient` fixture so all `/mcp` tests share a single started instance.
