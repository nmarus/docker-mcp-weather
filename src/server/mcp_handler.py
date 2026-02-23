"""MCP protocol handler for the weather server.

Configures a FastMCP instance named 'weather-server' and registers both
Phase 1 weather tool functions as MCP tools. FastMCP automatically generates
JSON schemas from type hints and docstrings, handles JSON-RPC 2.0 compliance,
tool introspection, and input validation.

Exports:
    mcp: The configured FastMCP instance with get_current_weather and
         get_forecast tools registered. Imported by app.py for HTTP transport.
"""

from mcp.server.fastmcp import FastMCP

from src.tools.current_weather import get_current_weather as _get_current_weather
from src.tools.forecast import get_forecast as _get_forecast

mcp = FastMCP("weather-server", json_response=True, stateless_http=True)


@mcp.tool()
async def get_current_weather(
    city: str,
    region: str | None = None,
    country_code: str | None = None,
) -> str:
    """Get current weather conditions for a city.

    Returns temperature in Celsius and Fahrenheit, feels-like temperature,
    humidity, wind speed, and weather conditions. Optionally accepts region
    and country_code to resolve ambiguous city names.

    Args:
        city: City name to query (e.g., "London", "Tokyo", "Paris").
        region: Optional state/region/province name (e.g., "Georgia").
        country_code: Optional ISO country code (e.g., "US", "FR").
    """
    return await _get_current_weather(city, region=region, country_code=country_code)


@mcp.tool()
async def get_forecast(
    city: str,
    region: str | None = None,
    country_code: str | None = None,
) -> str:
    """Get a 24-hour hourly weather forecast for a city.

    Returns 24 hourly entries with temperature, precipitation probability,
    and conditions, each timestamped in the city's local timezone. Optionally
    accepts region and country_code to resolve ambiguous city names.

    Args:
        city: City name to query (e.g., "Tokyo", "New York", "Berlin").
        region: Optional state/region/province name (e.g., "Georgia").
        country_code: Optional ISO country code (e.g., "US", "DE").
    """
    return await _get_forecast(city, region=region, country_code=country_code)
