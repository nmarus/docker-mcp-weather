# Requirements — Docker Weather MCP Server

**Version:** 1.0
**Status:** Complete
**Last Updated:** 2026-02-20

---

## Overview

This document defines the functional and non-functional requirements for the Docker Weather MCP Server — a containerized Model Context Protocol server that exposes real-time weather data to any MCP-compatible client over plain HTTP.

---

## Functional Requirements

### MCP Transport (MCP-xx)

| ID | Requirement | Priority | Status |
|----|-------------|----------|--------|
| MCP-01 | MCP client can connect to the server via plain HTTP POST to `/mcp` | Must Have | Complete |
| MCP-02 | Server responds to `initialize` handshake with capabilities and server info | Must Have | Complete |
| MCP-03 | Server responds to `tools/list` with available tools and their JSON schemas | Must Have | Complete |
| MCP-04 | Server responds to `tools/call` by executing the requested tool and returning results | Must Have | Complete |
| MCP-05 | All `/mcp` responses return HTTP 200 regardless of tool-level errors | Must Have | Complete |
| MCP-06 | Tool inputs are validated against JSON schema before execution | Must Have | Complete |

### Weather Tools (TOOL-xx)

| ID | Requirement | Priority | Status |
|----|-------------|----------|--------|
| TOOL-01 | MCP client can call `get_current_weather` with a city name and receive current conditions | Must Have | Complete |
| TOOL-02 | `get_current_weather` returns temperature in both °C and °F | Must Have | Complete |
| TOOL-03 | `get_current_weather` returns relative humidity, wind speed, and weather condition description | Must Have | Complete |
| TOOL-04 | `get_current_weather` returns apparent ("feels like") temperature | Must Have | Complete |
| TOOL-05 | MCP client can call `get_forecast` with a city name and receive an hourly forecast | Must Have | Complete |
| TOOL-06 | `get_forecast` returns 24 hours of hourly data including temperature, precipitation probability, and conditions | Must Have | Complete |
| TOOL-07 | `get_forecast` hourly timestamps include timezone label (local time for the requested location) | Must Have | Complete |
| TOOL-08 | Both tools automatically geocode city name to coordinates (no manual lat/lon required) | Must Have | Complete |
| TOOL-09 | Both tools include resolved city name and country in every response | Must Have | Complete |
| TOOL-10 | Both tools return a helpful error message (not a crash) when city name is not found | Must Have | Complete |

### Docker Packaging (DOCK-xx)

| ID | Requirement | Priority | Status |
|----|-------------|----------|--------|
| DOCK-01 | Docker image builds successfully from source with `docker build` | Must Have | Complete |
| DOCK-02 | Container starts and serves the MCP HTTP endpoint with `docker run` | Must Have | Complete |
| DOCK-03 | Exposed port is configurable via the `PORT` environment variable at runtime | Must Have | Complete |
| DOCK-04 | Container exposes a `/health` HTTP endpoint returning 200 OK | Must Have | Complete |
| DOCK-05 | Dockerfile includes a `HEALTHCHECK` directive using the `/health` endpoint | Must Have | Complete |

### Logging and Monitoring (LOG-xx)

| ID | Requirement | Priority | Status |
|----|-------------|----------|--------|
| LOG-01 | Logging levels can be configured to control console detail (e.g., DEBUG/INFO/WARN/ERROR) | Must Have | Planned |
| LOG-02 | Server logs inbound MCP `/mcp` calls including tool name, latency, and outcome | Must Have | Planned |
| LOG-03 | Server logs outbound API calls to external endpoints including target host, latency, and status | Must Have | Planned |
| LOG-04 | Logging output supports structured JSON for container-friendly aggregation | Must Have | Planned |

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
| Zero credentials | Open-Meteo APIs require no API key; the project must remain zero-config |
| Docker-first | Primary packaging is Docker; no assumptions about the host Python environment |
| MCP spec compliance | Must conform to the MCP JSON-RPC 2.0 protocol so standard clients work without modification |
| HTTP 200 always | All `/mcp` endpoint responses must return HTTP 200; errors are expressed in the response body |
| Plain HTTP only | No TLS termination inside the container; handled by an external reverse proxy if required |
| Logging defaults | Default log level is INFO and output is stdout (JSON) unless configured otherwise |

---

## Future Requirements (v2)

These requirements are deferred but planned:

| ID | Requirement |
|----|-------------|
| TOOL-V2-01 | `get_current_weather` returns sunrise and sunset times for the location |
| TOOL-V2-02 | `get_current_weather` returns wind direction in compass notation (N, NE, SW, etc.) |
| TOOL-V2-03 | Both tools accept `city, country_code` format as a combined string input |
| TOOL-V2-04 | `get_forecast` supports an extended forecast beyond 24 hours (up to 7 days) |
| DOCK-V2-01 | Multi-arch Docker image (linux/amd64 + linux/arm64) |
| DOCK-V2-02 | Published to Docker Hub for `docker pull` without building from source |
| LOG-V2-01 | Metrics export (Prometheus or OpenTelemetry) for request rates and latency |
| LOG-V2-02 | Distributed tracing with OpenTelemetry for inbound/outbound calls |
| LOG-V2-03 | Logging integrates with AWS logging systems (e.g., CloudWatch) via optional configuration |
| LOG-V2-04 | Logging integrates with Azure logging systems (e.g., Azure Monitor/Log Analytics) via optional configuration |
| LOG-V2-05 | Logging integrates with Docker Enterprise and Kubernetes logging via stdout and metadata conventions |
| LOG-V2-06 | Logging integrates with common enterprise third-party solutions (e.g., Splunk, ELK/Elastic, Datadog) via optional configuration |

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
| 7-day / extended forecast | User specified 24-hour hourly only for v1 |
| Docker Hub publishing | v1 success is local build/run; registry distribution is v2 |

---

## Requirement Traceability

| Requirement | File(s) |
|-------------|---------|
| MCP-01 – MCP-06 | `src/server/app.py`, `src/server/mcp_handler.py` |
| TOOL-01 – TOOL-10 | `src/tools/`, `src/clients/`, `src/wmo_codes.py` |
| DOCK-01 – DOCK-05 | `Dockerfile`, `src/server/app.py` |
| LOG-01 – LOG-04 | `src/server/app.py`, `src/server/mcp_handler.py`, `src/clients/` |

**v1 Coverage:** 25 requirements defined — 21 implemented — 4 planned.
