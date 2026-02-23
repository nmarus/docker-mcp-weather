# Requirements — Docker Weather MCP Server

## Document Purpose

- This is a "living" document that defines the functional and non-functional Project Requirements for this project.
- This document is updated as requirements are added, removed, or implemented.
- Requirement status in this document is the source of truth; other documentation should reference it.

## Requirements Status Lifecycle

A requirement is set to **"None"** when it is first added.

A requirement is set to **"Planned"** when it is:
- Reflected in the Project Design document (`docs/DESIGN.md`)

A requirement is set to **"Complete"** when it is:
- Reflected in the Project Design document (`docs/DESIGN.md`)
- Reflected in Project Architecture document (`docs/ARCHITECTURE.md`)
- Considered in Project README document (`README.md`)
- Implemented in code (`src/`)
- Covered by automated tests (`src/tests/`), or where automated testing is not practical, verified by an equivalent objective mechanism documented in the traceability table

---

## Functional Requirements

| ID | Requirement | Priority | Status | Version |
|----|-------------|----------|--------|---------|
| REQ-001 | MCP client can connect to the server via plain HTTP POST to `/mcp` | Required | Complete | V1.0 |
| REQ-002 | Server responds to `initialize` handshake with capabilities and server info | Required | Complete | V1.0 |
| REQ-003 | Server responds to `tools/list` with available tools and their JSON schemas | Required | Complete | V1.0 |
| REQ-004 | Server responds to `tools/call` by executing the requested tool and returning results | Required | Complete | V1.0 |
| REQ-005 | All `/mcp` responses return HTTP 200 regardless of tool-level errors | Required | Complete | V1.0 |
| REQ-006 | Tool inputs are validated against JSON schema before execution | Required | Complete | V1.0 |
| REQ-007 | MCP client can call `get_current_weather` with a city name and receive current conditions | Required | Complete | V1.0 |
| REQ-008 | `get_current_weather` returns temperature in both °C and °F | Required | Complete | V1.0 |
| REQ-009 | `get_current_weather` returns relative humidity, wind speed, and weather condition description | Required | Complete | V1.0 |
| REQ-010 | `get_current_weather` returns apparent ("feels like") temperature | Required | Complete | V1.0 |
| REQ-011 | MCP client can call `get_forecast` with a city name and receive an hourly forecast | Required | Complete | V1.0 |
| REQ-012 | `get_forecast` returns 24 hours of hourly data including temperature, precipitation probability, and conditions | Required | Complete | V1.0 |
| REQ-013 | `get_forecast` hourly timestamps include timezone label (local time for the requested location) | Required | Complete | V1.0 |
| REQ-014 | Both tools automatically geocode city name to coordinates (no manual lat/lon required) | Required | Complete | V1.0 |
| REQ-015 | Both tools include resolved city name and country in every response | Required | Complete | V1.0 |
| REQ-016 | Both tools return a helpful error message (not a crash) when city name is not found | Required | Complete | V1.0 |
| REQ-017 | Docker image builds successfully from source with `docker build` | Required | Complete | V1.0 |
| REQ-018 | Container starts and serves the MCP HTTP endpoint with `docker run` | Required | Complete | V1.0 |
| REQ-019 | Exposed port is configurable via the `PORT` environment variable at runtime | Required | Complete | V1.0 |
| REQ-020 | Container exposes a `/health` HTTP endpoint returning 200 OK | Required | Complete | V1.0 |
| REQ-021 | Dockerfile includes a `HEALTHCHECK` directive using the `/health` endpoint | Required | Complete | V1.0 |
| REQ-022 | Logging levels can be configured to control console detail (e.g., DEBUG/INFO/WARN/ERROR) | Required | Planned | V1.0 |
| REQ-023 | Server logs inbound MCP `/mcp` calls including tool name, latency, and outcome | Required | Planned | V1.0 |
| REQ-024 | Server logs outbound API calls to external endpoints including target host, latency, and status | Required | Planned | V1.0 |
| REQ-025 | Logging output supports structured JSON for container-friendly aggregation | Required | Planned | V1.0 |
| REQ-026 | `get_current_weather` returns sunrise and sunset times for the location | None | Planned | V1.1 |
| REQ-027 | `get_current_weather` returns wind direction in compass notation (N, NE, SW, etc.) | None | Planned | V1.1 |
| REQ-028 | Both tools accept `city, country_code` format as a combined string input | None | Planned | V1.1 |
| REQ-029 | `get_forecast` supports an extended forecast beyond 24 hours (up to 7 days) | None | Planned | V1.1 |
| REQ-030 | Multi-arch Docker image (linux/amd64 + linux/arm64) | None | Complete | V1.1 |
| REQ-031 | Published to Docker Hub for `docker pull` without building from source | None | Planned | V1.1 |
| REQ-032 | Metrics export (Prometheus or OpenTelemetry) for request rates and latency | None | Planned | V1.1 |
| REQ-033 | Distributed tracing with OpenTelemetry for inbound/outbound calls | None | Planned | V1.1 |
| REQ-034 | Logging integrates with AWS logging systems (e.g., CloudWatch) via optional configuration | None | Planned | V1.1 |
| REQ-035 | Logging integrates with Azure logging systems (e.g., Azure Monitor/Log Analytics) via optional configuration | None | Planned | V1.1 |
| REQ-036 | Logging integrates with Docker Enterprise and Kubernetes logging via stdout and metadata conventions | None | Planned | V1.1 |
| REQ-037 | Logging integrates with common enterprise third-party solutions (e.g., Splunk, ELK/Elastic, Datadog) via optional configuration | None | Planned | V1.1 |
| REQ-038 | Python source code passes Ruff linting with project-defined rules and configuration | Required | Complete | V1.0 |
| REQ-039 | Automated CI pipeline runs lint, unit tests (with ≥80% coverage gate), integration tests, and security scan on every push and PR to `main` | Required | Complete | V1.1 |
| REQ-040 | Docker image is automatically built and published to GHCR for `linux/amd64` and `linux/arm64` on CI success | Required | Complete | V1.1 |
| REQ-041 | Published Docker image is scanned for CRITICAL and HIGH CVEs and results are visible in the GitHub Security tab | Required | Complete | V1.1 |
| REQ-042 | Docker runtime stage runs as a non-root user (uid 1001) to limit container attack surface | Required | Complete | V1.1 |
| REQ-043 | Static application security testing (SAST) via Bandit runs on every CI execution | Required | Complete | V1.1 |
| REQ-044 | Dependency vulnerability checking via Safety runs on every CI execution | Required | Complete | V1.1 |
| REQ-045 | Automated dependency update PRs are opened weekly for pip, GitHub Actions, and Docker base image via Dependabot | None | Complete | V1.1 |
| REQ-046 | Pre-commit hooks enforce code formatting and basic file hygiene before commits reach CI | None | Complete | V1.1 |

---

## Non-Functional Requirements

### Performance

- All outbound HTTP calls (geocoding, weather API) must have explicit timeouts: 5 s connect, 10 s read.
- Tool response time should be acceptable for interactive MCP client use (typically < 2 s when Open-Meteo APIs are healthy).

### Reliability

- Tool-level errors (city not found, API timeout) must never crash the server or return a non-200 HTTP response from `/mcp`.
- The server must remain responsive while a single tool call is waiting on external APIs.

### Usability

- Every weather response must include the resolved city name and country so the user can confirm the correct location was used.
- Error messages must be actionable (e.g., suggest adding a country code when a city is ambiguous).

### Observability

- Default logging output is structured (JSON) to support aggregation in container platforms.
- Logging must not block request handling; asynchronous or buffered logging is preferred.
- Logging must not include sensitive values; redact or omit any payload fields not required for troubleshooting.

### Security

- No credentials, secrets, or API keys are required at runtime.
- The server does not expose any authentication mechanism; access control is handled externally (e.g., reverse proxy).
- Input city names must be URL-encoded before being sent to the geocoding API.

### Enterprise Compatibility

- Prefer patterns that integrate cleanly with enterprise platforms.

### Portability

- The Docker image must run on any host that can execute `docker build && docker run` with no additional configuration.
- No host dependencies beyond Docker itself.

---

## Constraints

| Constraint | Detail |
|------------|--------|
| Docker-first | Primary packaging is Docker; no assumptions about the host Python environment |
| MCP spec compliance | Must conform to the MCP JSON-RPC 2.0 protocol so standard clients work without modification |
| HTTP 2xx always | All `/mcp` endpoint responses must return HTTP 2xx; errors are expressed in the response body |
| Plain HTTP only | No TLS termination inside the container; handled by an external reverse proxy if required |
| Logging defaults | Default log level is INFO and output is stdout (JSON) unless configured otherwise |

---

## Out of Scope

| Feature | Reason |
|---------|--------|
| SSE / streaming transport | Plain HTTP request/response is sufficient; streaming adds complexity |
| stdio transport | HTTP chosen for flexibility with all MCP clients |
| SSL / HTTPS in-container | Transport security handled externally (reverse proxy) |
| Authentication on `/mcp` | Access control handled externally; explicitly out of scope |
| Weather alerts / severe weather | Requires a separate API; not in v1 scope |
| Historical weather data | Different use case; not in v1 scope |
| Air quality index | Requires a separate third-party API |
| Server-side response caching | Premature for v1; better handled at the proxy layer |
| Rate limiting | Handled externally |
| Multi-language localization | Developer tool; English only is sufficient |
| 7-day / extended forecast | User specified 24-hour hourly only for V1.0 |
| Docker Hub publishing | V1.0 success is local build/run; registry distribution is V1.1 |

---

## Requirement Traceability

| Requirement | File(s) |
|-------------|---------|
| REQ-001 – REQ-006 | `src/server/app.py`, `src/server/mcp_handler.py` |
| REQ-007 – REQ-016 | `src/tools/`, `src/clients/`, `src/wmo_codes.py` |
| REQ-017 – REQ-021 | `Dockerfile`, `src/server/app.py` |
| REQ-022 – REQ-025 | `src/server/app.py`, `src/server/mcp_handler.py`, `src/clients/` |
| REQ-030 | `.github/workflows/docker.yml` — multi-platform `linux/amd64,linux/arm64` build |
| REQ-038 | `pyproject.toml`, `requirements-dev.txt` — verified by `ruff check src/` and `ruff format --check src/` |
| REQ-039 | `.github/workflows/ci.yml` |
| REQ-040 | `.github/workflows/docker.yml` |
| REQ-041 | `.github/workflows/docker.yml` — Trivy + SARIF upload |
| REQ-042 | `Dockerfile` — `appuser` uid/gid 1001, `USER appuser` before `EXPOSE` |
| REQ-043 | `.github/workflows/ci.yml` — `bandit -r src/ -c pyproject.toml` |
| REQ-044 | `.github/workflows/ci.yml` — `safety check -r requirements.txt` |
| REQ-045 | `.github/dependabot.yml` |
| REQ-046 | `.pre-commit-config.yaml` |

**V1.0 Coverage:** 26 requirements defined — 22 complete — 4 planned.
**V1.1 Coverage:** 20 requirements defined — 9 complete — 11 planned.
