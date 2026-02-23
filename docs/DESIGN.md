# Design — Docker Weather MCP Server

## Document Purpose

- This is a "living" document that describes the Project Design in support of the Project Requirements.
- This includes the goals that shaped it, the technology choices made, the interface contracts it exposes, and the key design decisions with their rationale.
- This document is updated as design details are added and refined.
- This document captures intended design decisions and does not claim current implementation accuracy. It is meant to shape and guide the activities within the project.

---

## Design Goals

| Goal | Description |
|------|-------------|
| MCP spec compliance | Every response follows the MCP JSON-RPC 2.0 contract so any standard client works |
| Stateless operation | Each HTTP POST is fully independent; no per-connection or per-session state |
| Helpful error messages | Tool failures return actionable text, not stack traces or opaque error codes |
| Enterprise-ready patterns | Prefer operational conventions that integrate with enterprise platforms |
| Observable by default | Structured logs to enable troubleshooting in container platforms |
| Distributable by default | Anyone can clone the repo, build the image, and have a working server |

---

## Technology Choices

### Language: Python 3.14

Python was chosen over alternatives (Node.js, Rust) because:
- The official MCP SDK (`mcp`) is first-class in Python with the `FastMCP` decorator API, minimizing boilerplate.
- `python:3.14-slim` produces a ~150–200 MB image with good dependency compatibility (avoids Alpine's build issues).
- Async support (`asyncio` / `httpx`) matches the async-first patterns required by ASGI and FastMCP.

### MCP Library: FastMCP (`mcp[cli] >= 1.0.0`)

FastMCP is the official Python MCP SDK's high-level decorator API. It was selected because:
- Automatically generates JSON schemas from Python type hints and docstrings.
- Handles all JSON-RPC 2.0 lifecycle: `initialize`, `tools/list`, `tools/call`.
- Configured with `stateless_http=True` and `json_response=True` to produce pure JSON responses without SSE streaming.

### HTTP Server: Starlette + uvicorn

FastMCP exposes its own Starlette ASGI application via `mcp.streamable_http_app()`. Uvicorn is the ASGI server. This combination:
- Provides a production-capable async HTTP server.
- Allows the `/health` route to be injected cleanly alongside the FastMCP-generated `/mcp` route.
- Keeps the dependency footprint minimal — no full FastAPI overhead.

### HTTP Client: httpx (`>= 0.28.0`)

`httpx` is used for all outbound API calls (geocoding and weather). It was chosen because:
- Native async support integrates cleanly with the ASGI event loop.
- Explicit, granular timeout configuration (`connect`, `read`, `write`, `pool`) prevents hung connections.
- Clean `raise_for_status()` and exception hierarchy simplifies error handling.

### Weather Data: Open-Meteo

Open-Meteo was chosen as the sole external data source because:
- Entirely free, no API key, no rate limit for reasonable use.
- Provides both a geocoding API (city → lat/lon) and a forecast API (current + hourly) — a single provider for the full pipeline.
- Global coverage with good data quality.
- Supports `timezone=auto` so forecast timestamps are returned in the location's local timezone.

### Containerization: Docker (multi-stage build)

A two-stage Dockerfile is used:
- **Stage 1 (builder):** Installs Python dependencies into a clean layer. This layer is cached — code-only changes do not trigger a reinstall.
- **Stage 2 (runtime):** Copies installed packages and application source from the builder. Installing `curl` separately (for `HEALTHCHECK`) keeps the layer isolation clean.

---

## Logging Strategy

- Default log output is structured JSON to support aggregation in container platforms.
- Log format is configurable via `LOG_FORMAT` with a default of `JSON`.
- Log level is configurable via `LOG_LEVEL` with a default of `INFO`.

---

## Interface Design

### MCP Endpoint

```
POST http://localhost:8000/mcp
Content-Type: application/json
Accept: application/json, text/event-stream
```

All MCP interactions use this single endpoint. The server handles:
- `initialize` — returns server capabilities and protocol version.
- `notifications/initialized` — acknowledged (no response body).
- `tools/list` — returns both tools with their complete JSON schemas.
- `tools/call` — executes the named tool and returns a `content[]` result.

HTTP 200 is returned for all valid JSON-RPC messages, including tool-level errors. HTTP 202 may be returned for notifications like `notifications/initialized`. HTTP 400 is returned only for malformed JSON at the transport level.

### Health Endpoint

```
GET http://localhost:8000/health
```

Returns:
```json
{"status": "ok"}
```

Used by Docker `HEALTHCHECK` and external orchestrators to verify the server is accepting requests.

### Tool: `get_current_weather`

**Input schema:**
```json
{
  "type": "object",
  "properties": {
    "city":         { "type": "string", "description": "City name (e.g., 'London', 'Tokyo')" },
    "region":       { "type": "string", "description": "Optional state/region (e.g., 'Georgia')" },
    "country_code": { "type": "string", "description": "Optional ISO country code (e.g., 'US', 'FR')" }
  },
  "required": ["city"]
}
```

**Success output (plain text):**
```
Weather for {City}, {Region}, {Country}, {Postcode}:
Temperature: {C}°C / {F}°F
Feels like: {C}°C / {F}°F
Humidity: {%}%
Wind: {speed} km/h
Conditions: {description}
```

**Error output (plain text, HTTP 200):**
```
City '{name}' not found. Try including a country code, e.g. 'Paris, FR' or 'London, GB'.
```

### Tool: `get_forecast`

**Input schema:** Same as `get_current_weather` (`city` required, `region` and `country_code` optional).

**Success output (plain text):**
```
24-Hour Forecast for {City}, {Region}, {Country}, {Postcode}:
{ISO-timestamp} {TZ}: {C}°C/{F}°F, Precip: {%}%, {condition}
... (24 lines total)
```

**Error output:** Same pattern as `get_current_weather`.

---

## Key Design Decisions

### Decision 1: HTTP 200 for All MCP Responses

**Decision:** Return HTTP 200 from `/mcp` even when a tool fails (city not found, API error).

**Rationale:** The MCP specification requires HTTP 200 for all valid JSON-RPC exchanges. Returning HTTP 4xx/5xx for tool-level errors breaks MCP client sessions. Tool failures are expressed as human-readable text in the `content[].text` field.

### Decision 2: FastMCP with `stateless_http=True` and `json_response=True`

**Decision:** Configure FastMCP to operate stateless and respond with plain JSON (not SSE).

**Rationale:** MCP supports SSE streaming for long-running operations, but weather queries are short and synchronous. Stateless HTTP is simpler to implement, test, debug, and proxy. Clients that support standard HTTP POST work without modification.

### Decision 3: `/health` Inserted at Route Index 0

**Decision:** Insert the `/health` `Route` at position 0 in the Starlette router, not appended.

**Rationale:** FastMCP's `streamable_http_app()` registers a catch-all `/mcp` route. Appending `/health` after it would cause `/health` requests to be matched by the `/mcp` handler first. Inserting at index 0 ensures the health check is always reachable.

### Decision 4: Geocoding with Optional Region and Country Code

**Decision:** Accept `city`, `region`, and `country_code` as separate optional parameters instead of a single combined string.

**Rationale:** Geocoding a plain city name can return the wrong result when multiple cities share a name (e.g., "Paris, TX" vs "Paris, France"). Separate parameters allow unambiguous resolution while keeping the common case (`city` only) simple. The geocoder fetches up to 10 candidates and filters by `admin1` (region) client-side before taking the first result.

### Decision 5: Resolved Location in Every Response

**Decision:** Every tool response header includes the fully resolved `City, Region, Country, Postcode`.

**Rationale:** Without confirmation of which city was resolved, users receive plausible-looking data for the wrong location with no indication of the mismatch. Including the resolved location makes disambiguation errors immediately visible.

### Decision 6: Explicit HTTP Timeouts on All Outbound Calls

**Decision:** Use `httpx.Timeout(connect=5.0, read=10.0, write=5.0, pool=5.0)` on all API clients.

**Rationale:** Without timeouts, a slow or degraded Open-Meteo API hangs the MCP server indefinitely. Explicit per-phase timeouts (connect vs. read) allow fast failure on connection problems while tolerating slower response reads on good connections.

### Decision 7: Two-Stage Docker Build

**Decision:** Use a multi-stage Dockerfile with a separate builder stage for dependency installation.

**Rationale:** Copying `requirements.txt` and running `pip install` in the builder stage before copying source code means the dependency layer is cached across code-only changes. Rebuilding after a code edit does not reinstall all packages.

### Decision 8: WMO Code Mapping as a Static Dictionary

**Decision:** Map WMO weather codes to human-readable strings via a static Python dictionary (`src/wmo_codes.py`).

**Rationale:** Open-Meteo returns numeric WMO 4680 weather codes. Raw codes (e.g., `61`) are meaningless to users and LLMs. The mapping is a closed set (~30 distinct codes in practice) that never changes, making a static dict the simplest correct solution.

### Decision 9: Structured Logging

**Decision:** Emit structured JSON logs by default.

**Rationale:** JSON logs are the standard for container platforms and enterprise log pipelines.

### Decision 10: Ruff as the Python Linter

**Decision:** Use Ruff (configured in `pyproject.toml`) as the single linting and import-sorting tool.

**Rationale:** Ruff enforces the code style already in use (Google docstrings, type hints, import order, Python 3.14 idioms) with a single fast tool. It replaces flake8, isort, and pyupgrade in one binary. Configuring it in `pyproject.toml` keeps all project metadata in one place and makes the rules explicit and reviewable. Dev-only dependency lives in `requirements-dev.txt` and is not included in the production Docker image.

### Decision 11: Non-Root User in Docker Runtime Stage

**Decision:** Create a dedicated `appuser` (uid 1001, gid 1001) in the runtime stage and drop to that user before `EXPOSE`.

**Rationale:** Running a container as root violates the principle of least privilege and is flagged by container security scanners (e.g., Trivy). A non-root user limits blast radius if the container is compromised. The `curl` HEALTHCHECK still works because curl is world-executable. `chown` runs before `USER appuser` since the unprivileged user cannot chown after switching.

### Decision 12: Separate `unit` and `integration` Pytest Markers

**Decision:** Tag every test with either `@pytest.mark.unit` (mocked, no I/O) or `@pytest.mark.integration` (live Open-Meteo API), enforced via `--strict-markers` in `pyproject.toml`.

**Rationale:** Unit tests run in ~0.3 s and are safe for every commit; integration tests require internet access and take several seconds. Separating them lets CI gate coverage on the deterministic unit suite while integration tests are run locally only. `--strict-markers` prevents untagged tests from accumulating silently.

### Decision 13: GitHub Actions CI/CD Pipeline

**Decision:** Implement three parallel CI jobs (lint, unit tests with coverage gate, security scan) and a separate Docker build/push workflow gated on CI success.

**Rationale:** Parallel jobs maximize feedback speed. Coverage is gated only on the unit job (deterministic). Integration tests are excluded from CI — they call live Open-Meteo APIs not accessible from GitHub Actions runners; run locally with `pytest -m integration`. The Docker workflow uses `workflow_run` to block image publishing until CI passes on `main`, while tag pushes bypass the gate (tags are already validated commits). Multi-platform builds use QEMU emulation for `linux/arm64`.

### Decision 14: Pre-Commit Hooks for Local Dev Ergonomics

**Decision:** Provide `.pre-commit-config.yaml` with trailing-whitespace, end-of-file, YAML/TOML validation, and ruff + ruff-format hooks. No pytest or bandit hook.

**Rationale:** Catching whitespace and formatting issues before commit avoids noisy CI failures. Bandit is a CI gate (not per-commit) to avoid slowing down rapid iteration. Integration tests are excluded entirely — running live API calls on every commit would be slow and brittle on flaky networks.

### Decision 15: SARIF Upload for Container Vulnerability Scanning

**Decision:** Run Trivy against the published GHCR image after push, output SARIF, and upload to the GitHub Security tab via `codeql-action/upload-sarif`. Set `exit-code: "0"` initially (advisory).

**Rationale:** Trivy findings are visible in the Security tab alongside code scanning results without requiring a separate dashboard. Advisory mode (`exit-code: "0"`) avoids blocking releases on base image vulnerabilities outside the project's control; this can be tightened once a clean baseline is established.

### Decision 16: Dependabot for Automated Dependency Updates

**Decision:** Configure Dependabot for pip, GitHub Actions, and Docker on a weekly Monday schedule.

**Rationale:** Automated dependency PRs reduce the risk of falling behind on security patches and keep CI action versions current. Separate ecosystems (pip / actions / docker) allow different reviewers and rate limits. Labels (`dependencies`, `python`, `github-actions`, `docker`) enable filtering.

---

## Error Handling Strategy

| Error Scenario | Behavior |
|----------------|----------|
| City name not found | Return helpful string: "City '...' not found. Try including a country code..." |
| Geocoding API timeout | Return `None` from geocoder → tool returns city-not-found message |
| Weather API timeout | Raise `RuntimeError` → tool catches and returns error string |
| Weather API non-200 response | Raise `RuntimeError` → tool catches and returns error string |
| Malformed JSON in MCP request | FastMCP returns HTTP 400 (transport-level error, not a tool error) |

All errors at the tool level result in a human-readable string returned as MCP content — never a Python exception propagated to the caller, never an HTTP error status from `/mcp`.

---

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `8000` | TCP port the server listens on. Set at container runtime: `docker run -e PORT=9000 ...` |
| `LOG_LEVEL` | `INFO` | Log verbosity: `DEBUG`, `INFO`, `WARN`, `ERROR` |
| `LOG_FORMAT` | `json` | Log format. `json` is the default for container aggregation |

No other runtime configuration is supported. All external API endpoints are hardcoded constants in the client modules.

> **Note:** The Docker `HEALTHCHECK` directive hardcodes port 8000. Changing `PORT` at runtime does not update the health check probe — this is a known Docker limitation.
