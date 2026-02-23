"""Async weather API client using the Open-Meteo Forecast API.

Provides two functions for fetching weather data from Open-Meteo:

fetch_current_weather(lat, lon) -> dict
    Returns current conditions with keys:
    temperature_2m, relative_humidity_2m, apparent_temperature,
    weather_code, wind_speed_10m, time
    Raises RuntimeError on API or timeout errors.

fetch_hourly_forecast(lat, lon) -> dict
    Returns a dict with keys:
    - 'hourly': dict of 24-item arrays (time, temperature_2m,
                precipitation_probability, weather_code, wind_speed_10m)
    - 'timezone': IANA timezone string (e.g., "Europe/London")
    - 'timezone_abbreviation': short label (e.g., "GMT")
    Raises RuntimeError on API or timeout errors.

Both functions use comma-joined strings for field selection params
to avoid repeated-param ambiguity with the Open-Meteo API.
"""

import httpx

FORECAST_BASE_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT = httpx.Timeout(connect=5.0, read=10.0, write=5.0, pool=5.0)


async def fetch_current_weather(lat: float, lon: float) -> dict:
    """Fetch current weather conditions for the given coordinates.

    Args:
        lat: Latitude of the location.
        lon: Longitude of the location.

    Returns:
        A dict with keys: temperature_2m, relative_humidity_2m,
        apparent_temperature, weather_code, wind_speed_10m, time.

    Raises:
        RuntimeError: If the Open-Meteo API returns an error or times out.
    """
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.get(
                FORECAST_BASE_URL,
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": (
                        "temperature_2m,relative_humidity_2m,"
                        "apparent_temperature,weather_code,wind_speed_10m"
                    ),
                },
            )
            response.raise_for_status()
            data = response.json()
        return data["current"]
    except (httpx.TimeoutException, httpx.HTTPStatusError) as e:
        raise RuntimeError(f"Weather API error: {e}") from e


async def fetch_hourly_forecast(lat: float, lon: float) -> dict:
    """Fetch a 24-hour hourly forecast for the given coordinates.

    Args:
        lat: Latitude of the location.
        lon: Longitude of the location.

    Returns:
        A dict with keys:
        - 'hourly': dict of arrays (24 items each) with keys: time,
          temperature_2m, precipitation_probability, weather_code,
          wind_speed_10m.
        - 'timezone': IANA timezone string (e.g., "Europe/London").
        - 'timezone_abbreviation': timezone label (e.g., "GMT").

    Raises:
        RuntimeError: If the Open-Meteo API returns an error or times out.
    """
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.get(
                FORECAST_BASE_URL,
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "hourly": (
                        "temperature_2m,precipitation_probability,"
                        "weather_code,wind_speed_10m"
                    ),
                    "forecast_hours": 24,
                    "timezone": "auto",
                },
            )
            response.raise_for_status()
            data = response.json()
        return {
            "hourly": data["hourly"],
            "timezone": data.get("timezone", ""),
            "timezone_abbreviation": data.get("timezone_abbreviation", ""),
        }
    except (httpx.TimeoutException, httpx.HTTPStatusError) as e:
        raise RuntimeError(f"Weather API error: {e}") from e
