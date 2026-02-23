# docker-mcp-weather

A Model Context Protocol (MCP) server that provides real-time weather data via external API. Ships as a Docker image with a single exposed HTTP endpoint.

- **Transport:** FastMCP streamable HTTP over Starlette + uvicorn
- **Weather data:** [Open-Meteo](https://open-meteo.com/) (free, no key required)
- **Geocoding:** [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api)

## Tools

| Tool | Description |
|------|-------------|
| `get_current_weather` | Current temperature, feels-like, humidity, wind speed, and conditions for any city |
| `get_forecast` | 24-hour hourly forecast with temperature, precipitation probability, and conditions |

Both tools accept `city` (required), `region` (optional), and `country_code` (optional, ISO 3166-1 alpha-2) for disambiguation.

## Quick Start

### Docker

```bash
docker build -t mcp-weather .
docker run -d -p 8000:8000 mcp-weather
```

The MCP endpoint is available at `http://localhost:8000/mcp`.

### Local

**Python Virtual Environment (recommended):**
```bash
python -m venv .venv
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
python main.py
```

The MCP endpoint is available at `http://localhost:8000/mcp`.

### Testing

```bash
pytest src/tests/
```

### Linting

```bash
pip install -r requirements-dev.txt
ruff check src/          # check for lint errors
ruff format --check src/ # check formatting without modifying
ruff check --fix src/    # auto-fix fixable issues
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/mcp` | MCP JSON-RPC 2.0 endpoint |
| `GET` | `/health` | Health check — returns `{"status": "ok"}` |

**Required header for `/mcp` requests:**

```
Accept: application/json, text/event-stream
```

## Example

```bash
curl -s -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "get_current_weather",
      "arguments": {"city": "London"}
    }
  }'
```

## MCP Client Setup

```json
{
  "mcpServers": {
    "weather": {
      "url": "http://localhost:8000/mcp"
    }
  }
}
```

## The MIT License (MIT)

Copyright 2026 Nick Marus (nmarus@gmail.com)

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
