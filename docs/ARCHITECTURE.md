# Architecture — Docker Weather MCP Server

## Document Purpose

- This is a "living" document that describes the implemented Architecture in support of the Project Design and Requirements.
- This document is updated only after design changes are implemented in code.

---

## System Overview

The Docker Weather MCP Server is a single-container, stateless HTTP service that implements the Model Context Protocol (MCP) over plain HTTP. It exposes two weather tools to any MCP-compatible client.

```
┌─────────────────────────────────────────────────────────────────────┐
│ MCP Client (Claude Desktop, Claude Code, any MCP-compatible client) │
└───────────────────────────────┬─────────────────────────────────────┘
                                │  POST /mcp  (JSON-RPC 2.0)
                                │  GET  /health
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│  Docker Container (port 8000)                                       │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │  Starlette ASGI App  (src/server/app.py)                    │    │
│  │   GET  /health  →  {"status": "ok"}                         │    │
│  │   POST /mcp     →  FastMCP handler                          │    │
│  └─────────────────────────┬───────────────────────────────────┘    │
│                            │                                        │
│  ┌─────────────────────────▼───────────────────────────────────┐    │
│  │  FastMCP Protocol Handler  (src/server/mcp_handler.py)      │    │
│  │   initialize / tools/list / tools/call dispatch             │    │
│  │   JSON schema validation, tool registration                 │    │
│  └─────────┬──────────────────────────────┬────────────────────┘    │
│            │                              │                         │
│  ┌─────────▼───────────┐       ┌───────────▼──────────────┐         │
│  │  get_current_weather│       │  get_forecast            │         │
│  │  (src/tools/)       │       │  (src/tools/)            │         │
│  └─────────┬───────────┘       └───────────┬──────────────┘         │
│            │                              │                         │
│  ┌─────────▼──────────────────────────────▼───────────────────┐     │
│  │  Geocoder Client  (src/clients/geocoder.py)                │     │
│  │   city + optional region/country_code  →  lat/lon + meta   │     │
│  └────────────────────────────┬───────────────────────────────┘     │
│                               │                                     │
│  ┌────────────────────────────▼───────────────────────────────┐     │
│  │  Weather Client  (src/clients/weather.py)                  │     │
│  │   fetch_current_weather(lat, lon)                          │     │
│  │   fetch_hourly_forecast(lat, lon)                          │     │
│  └────────────────────────────┬───────────────────────────────┘     │
│                               │                                     │
│  ┌────────────────────────────▼───────────────────────────────┐     │
│  │  WMO Code Mapping  (src/wmo_codes.py)                      │     │
│  │   {int → str}  static lookup table                         │     │
│  └────────────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────────┘
                               │
          ┌────────────────────┴──────────────────────┐
          ▼                                           ▼
┌──────────────────────┐                ┌──────────────────────────┐
│  Open-Meteo          │                │  Open-Meteo              │
│  Geocoding API       │                │  Forecast API            │
└──────────────────────┘                └──────────────────────────┘
```

---

## Component Reference

### Entry Point — `main.py`

Reads the `PORT` environment variable (default: `8000`) and starts uvicorn with the Starlette ASGI app. Not used inside Docker (the Dockerfile `CMD` invokes uvicorn directly); used for local development.

```
python main.py
PORT=9000 python main.py
```

### HTTP App — `src/server/app.py`

Constructs the Starlette application by:
1. Calling `mcp.streamable_http_app()` to get the FastMCP-managed Starlette app with `POST /mcp` already configured.
2. Inserting `GET /health` at route index 0 so it is matched before the `/mcp` catch-all.

This module exports `app`, the ASGI application consumed by uvicorn.

### MCP Handler — `src/server/mcp_handler.py`

Creates the `FastMCP` instance:
```python
mcp = FastMCP("weather-server", json_response=True, stateless_http=True)
```

Registers both tool functions as MCP tools using the `@mcp.tool()` decorator. FastMCP generates JSON schemas automatically from Python type annotations and docstrings. Both tools accept:
- `city: str` (required)
- `region: str | None` (optional — filters geocoding results by admin1)
- `country_code: str | None` (optional — filters geocoding results by ISO country code)

### Tool: `get_current_weather` — `src/tools/current_weather.py`

Orchestrates the current weather pipeline:
1. `geocode_location(city, region, country_code)` → `location | None`
2. If `None`: return city-not-found error string.
3. `fetch_current_weather(lat, lon)` → raw `dict`
4. Convert temperature to °F, look up WMO code, format output string.

Output fields: city/region/country/postcode, temperature (°C + °F), feels-like temperature (°C + °F), humidity (%), wind speed (km/h), conditions (string).

### Tool: `get_forecast` — `src/tools/forecast.py`

Orchestrates the forecast pipeline:
1. `geocode_location(city, region, country_code)` → `location | None`
2. If `None`: return city-not-found error string.
3. `fetch_hourly_forecast(lat, lon)` → `{hourly, timezone, timezone_abbreviation}`
4. Iterate 24 hours: convert temperature to °F, look up WMO code, format each line with local timestamp and timezone abbreviation.

Output: header line + 24 hourly lines, each with local timestamp, timezone label, temperature (°C/°F), precipitation probability (%), and conditions.

### Geocoder Client — `src/clients/geocoder.py`

Calls the Open-Meteo Geocoding API:
```
GET https://geocoding-api.open-meteo.com/v1/search
    ?name={city}&count=10&language=en[&countryCode={CC}]
```

Returns up to 10 candidates, optionally filters by `admin1` (region) match, and returns the first match as a dict with keys: `latitude`, `longitude`, `city`, `region`, `country`, `country_code`, `postcode`. Returns `None` on no match, empty results, or HTTP/timeout error.

Timeout: `connect=5s`, `read=10s`.

### Weather Client — `src/clients/weather.py`

Calls the Open-Meteo Forecast API for both current and hourly data:

**Current conditions:**
```
GET https://api.open-meteo.com/v1/forecast
    ?latitude={lat}&longitude={lon}
    &current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m
```

**Hourly forecast:**
```
GET https://api.open-meteo.com/v1/forecast
    ?latitude={lat}&longitude={lon}
    &hourly=temperature_2m,precipitation_probability,weather_code,wind_speed_10m
    &forecast_hours=24
    &timezone=auto
```

Raises `RuntimeError` on timeout or non-2xx HTTP status. Timeout: `connect=5s`, `read=10s`.

### WMO Code Mapping — `src/wmo_codes.py`

A static Python dict mapping WMO 4680 integer weather codes to human-readable strings (e.g., `0 → "Clear sky"`, `61 → "Slight rain"`, `95 → "Thunderstorm"`). Used by both tools to convert raw Open-Meteo `weather_code` values into displayable text.

---

## Directory Structure

```
docker-mcp-weather/
├── main.py                       # Entry point: starts uvicorn on PORT (default 8000)
├── Dockerfile                    # Multi-stage build: builder + runtime stages; non-root appuser
├── .dockerignore                 # Excludes .venv, __pycache__, .planning, .github/, etc.
├── .pre-commit-config.yaml       # Pre-commit hooks: trailing-whitespace, ruff, ruff-format
├── requirements.txt              # Runtime deps: httpx, mcp[cli], starlette, uvicorn
├── requirements-dev.txt          # Dev deps: ruff, pytest, pytest-asyncio, pytest-cov, bandit, safety
├── pyproject.toml                # Ruff, pytest, coverage, and bandit configuration
├── .github/
│   ├── workflows/
│   │   ├── ci.yml                # CI: lint, unit tests + coverage gate, security scan
│   │   └── docker.yml            # Docker: multi-platform build/push to GHCR + Trivy scan
│   ├── dependabot.yml            # Automated dependency updates (pip, actions, docker)
│   ├── CODEOWNERS                # @nmarus owns all paths
│   └── pull_request_template.md  # PR checklist template
└── src/
    ├── __init__.py
    ├── wmo_codes.py              # WMO 4680 code → description static dict
    ├── server/
    │   ├── __init__.py
    │   ├── app.py                # Starlette ASGI app: /health + FastMCP /mcp
    │   └── mcp_handler.py        # FastMCP instance + tool registrations
    ├── tools/
    │   ├── __init__.py
    │   ├── current_weather.py    # get_current_weather pipeline
    │   └── forecast.py           # get_forecast pipeline
    ├── clients/
    │   ├── __init__.py
    │   ├── geocoder.py           # Open-Meteo geocoding API client
    │   └── weather.py            # Open-Meteo forecast API client
    └── tests/
        ├── __init__.py
        ├── test_app.py           # Starlette TestClient integration tests
        ├── test_current_weather.py
        ├── test_forecast.py
        ├── test_geocoder.py
        ├── test_weather.py
        └── test_wmo_codes.py
```

---

## Data Flow

### Tool Execution — Happy Path

```
MCP Client
  │
  └─ POST /mcp
       {"jsonrpc":"2.0","method":"tools/call","params":{"name":"get_current_weather","arguments":{"city":"London"}}}
       │
       ▼
  Starlette router  →  FastMCP handler
       │
       ▼
  mcp_handler.get_current_weather(city="London", region=None, country_code=None)
       │
       ▼
  src/tools/current_weather.get_current_weather(...)
       │
       ├─ geocode_location("London")
       │    └─ GET geocoding-api.open-meteo.com → {lat: 51.51, lon: -0.13, city: "London", country: "United Kingdom", ...}
       │
       ├─ fetch_current_weather(51.51, -0.13)
       │    └─ GET api.open-meteo.com/v1/forecast?current=... → {temperature_2m: 12.3, ...}
       │
       └─ format → "Weather for London, England, United Kingdom, EC1A:\nTemperature: 12.3°C / 54.1°F\n..."
       │
       ▼
  HTTP 200  {"jsonrpc":"2.0","result":{"content":[{"type":"text","text":"Weather for London..."}]}}
```

### Tool Execution — City Not Found

```
geocode_location("Atlantis") → None
  │
  └─ return "City 'Atlantis' not found. Try including a country code, e.g. 'Paris, FR' or 'London, GB'."
       │
       ▼
HTTP 200  (error text in content[].text — not HTTP 4xx)
```

### MCP Initialization Handshake

```
Client                                           Server
  ├─ POST /mcp  initialize          ──────────→  capabilities + serverInfo
  ├─ POST /mcp  notifications/initialized ────→  (no response body, HTTP 202)
  ├─ POST /mcp  tools/list          ──────────→  [get_current_weather, get_forecast] with JSON schemas
  └─ POST /mcp  tools/call          ──────────→  tool result content[]
```

---

## External Dependencies

| Service | Endpoint | Auth | Purpose |
|---------|----------|------|---------|
| Open-Meteo Geocoding API | `https://geocoding-api.open-meteo.com/v1/search` | None | City name → lat/lon resolution |
| Open-Meteo Forecast API | `https://api.open-meteo.com/v1/forecast` | None | Current conditions + hourly forecast |

Both services are free with no API key requirement. Network access from the container to these public endpoints is the only external dependency.

---

## Docker Architecture

### Multi-Stage Build

```dockerfile
# Stage 1: install dependencies (cached layer)
FROM python:3.12-slim AS builder
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Stage 2: runtime (only app code + installed packages)
FROM python:3.12-slim
RUN apt-get install -y curl          # for HEALTHCHECK
RUN groupadd --gid 1001 appgroup \
    && useradd --uid 1001 --gid 1001 --no-create-home --shell /bin/false appuser
COPY --from=builder site-packages    # pre-installed deps
COPY src/ main.py requirements.txt .
RUN chown -R appuser:appgroup /app
USER appuser
EXPOSE 8000
HEALTHCHECK CMD curl -f http://localhost:8000/health || exit 1
ENTRYPOINT ["sh", "-c"]
CMD ["python -m uvicorn src.server.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
```

**Layer caching strategy:** `requirements.txt` is copied and `pip install` runs in the builder stage before any application source is copied. Code-only changes do not invalidate the dependency layer.

**Non-root user:** The runtime stage creates `appuser` (uid 1001, gid 1001) and drops to it before `EXPOSE`. `chown` runs before `USER appuser` — the unprivileged user cannot chown after switching. `curl` remains world-executable so the `HEALTHCHECK` is unaffected.

**Port configuration:** The `PORT` environment variable is expanded by the shell in `CMD`. The `HEALTHCHECK` directive cannot access runtime environment variables and hardcodes port 8000.

### Runtime Configuration

| Variable | Default | Scope |
|----------|---------|-------|
| `PORT` | `8000` | Uvicorn listen port (CMD shell expansion) |

---

## Dev Tooling

### Linting — Ruff

Ruff is the project linter and import sorter. It is configured in `pyproject.toml` and installed via `requirements-dev.txt` (not included in the production Docker image).

```bash
pip install -r requirements-dev.txt  # one-time setup
ruff check src/          # check for lint errors
ruff format --check src/ # check formatting without modifying
ruff check --fix src/    # auto-fix fixable issues
```

Enabled rule sets: `E`, `W` (pycodestyle), `F` (pyflakes), `I` (isort), `N` (pep8-naming), `D` (pydocstyle, Google convention), `UP` (pyupgrade), `B` (bugbear), `ANN` (annotations), `ASYNC`, `RUF`. Annotation and docstring rules are relaxed in `src/tests/`.

### Security Scanning — Bandit + Safety

Bandit performs static analysis (SAST) on the source tree. Safety checks runtime dependencies against a vulnerability database. Both are configured in `pyproject.toml` and installed via `requirements-dev.txt`.

```bash
bandit -r src/ -c pyproject.toml  # SAST scan; B101 (assert) skipped
safety check -r requirements.txt  # dependency vulnerability check
```

Both run as CI jobs on every push and PR. Safety runs with `continue-on-error: true` in CI (advisory) due to free-tier DB limitations.

### Container Scanning — Trivy

After each Docker image is pushed to GHCR, Trivy scans for `CRITICAL` and `HIGH` CVEs. Results are uploaded as SARIF to the GitHub Security tab. `exit-code: "0"` keeps the build advisory until a clean baseline is confirmed.

### Pre-Commit Hooks

`.pre-commit-config.yaml` installs hooks for trailing-whitespace, end-of-file, YAML/TOML validation, and ruff + ruff-format. No pytest or bandit hook — SAST is a CI gate, not a per-commit gate. Integration tests are run locally only (`pytest -m integration`) as they require internet access not available in CI runners.

```bash
pip install pre-commit && pre-commit install  # install once
pre-commit run --all-files                    # run manually
```

### CI/CD — GitHub Actions

| Workflow | Trigger | Jobs |
|----------|---------|------|
| `ci.yml` | push/PR to `main` | lint, test-unit (coverage gate ≥80%), security |
| `docker.yml` | tag `v*`, CI success on `main` | build-and-push (amd64+arm64), Trivy scan |

Dependabot (`dependabot.yml`) opens weekly PRs for pip, GitHub Actions, and Docker base image updates.

---

## Testing Architecture

Tests are organized by module and live in `src/tests/`. The test suite uses:
- `pytest` as the test runner with `asyncio_mode = "auto"` and `--strict-markers`.
- `unittest.mock` for patching external API calls.
- Starlette's `TestClient` (backed by `httpx`) for HTTP-level tests.
- `pytest-cov` for coverage reporting; unit test coverage gate is ≥80%.

**TestClient base URL:** `http://localhost:8000` (with port). FastMCP enables DNS rebinding protection when binding to `127.0.0.1` — requests without a port in the `Host` header are rejected with HTTP 421.

### Test Markers

Every test is tagged with exactly one marker:

| Marker | Description | Run command |
|--------|-------------|-------------|
| `unit` | Mocked, no network I/O. Fast (~0.3 s total). | `pytest -m unit` |
| `integration` | Calls live Open-Meteo APIs. Requires internet. | `pytest -m integration` |

CI gates coverage on `unit` only. Integration tests are not run in CI — execute locally with `pytest -m integration` (requires internet).

| Test File | Markers | Scope |
|-----------|---------|-------|
| `test_app.py` | all `unit` | HTTP-level: `/health`, `/mcp` initialize, tools/list, tools/call |
| `test_current_weather.py` | mixed | `integration`: live API calls; `unit`: mocked geocoder + weather client |
| `test_forecast.py` | mixed | `integration`: live API calls; `unit`: mocked geocoder + weather client |
| `test_geocoder.py` | mixed | `integration`: live geocoding API; `unit`: mocked httpx |
| `test_weather.py` | mixed | `integration`: live weather API; `unit`: mocked httpx |
| `test_wmo_codes.py` | all `unit` | WMO dict presence and spot-value checks |

---

## Operational Notes

### Health Check

```
GET http://localhost:8000/health
→ 200 OK  {"status": "ok"}
```

Docker probes this endpoint every 30 s (`--interval=30s`), with a 10 s timeout (`--timeout=10s`), starting 5 s after container start (`--start-period=5s`), retrying 3 times before marking unhealthy.

### Logging

- Uvicorn access logs go to stdout.
- Application-level errors are not currently written to a structured log — tool errors are returned as response content.
- No sensitive data (city input values, full request bodies) should be logged.

### Scaling

| Scale | Recommended Approach |
|-------|----------------------|
| 1–100 requests/day | Single container, default configuration |
| 100–1k requests/day | Add in-memory geocoding cache (city → coordinates, TTL ~1 hr) |
| 1k+ requests/day | Redis cache for geocoding + weather responses; multiple replicas behind a load balancer |

The primary bottleneck at scale is geocoding: the same city is frequently queried, and each request makes an outbound API call. A simple dict cache resolves this before any infrastructure scaling is needed.
