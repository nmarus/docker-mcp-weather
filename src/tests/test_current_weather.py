"""Tests for src/tools/current_weather.py — the get_current_weather tool.

Integration tests hit the live Open-Meteo API (geocoding + weather endpoints)
and require internet access. Unit tests mock geocode_location and
fetch_current_weather to validate output formatting and error-handling branches
in isolation.

Mock fixtures:
    MOCK_LOCATION — Athens, GA coordinates and metadata
    MOCK_WEATHER  — fixed weather readings used for deterministic assertions
"""

from unittest.mock import AsyncMock, patch

import pytest

from src.tools.current_weather import get_current_weather

MOCK_LOCATION = {
    "latitude": 33.9609,
    "longitude": -83.3831,
    "city": "Athens",
    "region": "Georgia",
    "country": "United States",
    "country_code": "US",
    "postcode": "30601",
}

MOCK_WEATHER = {
    "temperature_2m": 12.5,
    "apparent_temperature": 10.0,
    "relative_humidity_2m": 70,
    "weather_code": 1,
    "wind_speed_10m": 15.2,
}


# ---------------------------------------------------------------------------
# Integration tests (live API)
# ---------------------------------------------------------------------------


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_current_weather_returns_string():
    """Tool always returns a string (the MCP content type for text results)."""
    result = await get_current_weather("Athens", region="Georgia", country_code="US")
    assert isinstance(result, str)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_current_weather_output_has_six_lines():
    """Output is exactly 6 lines: location header + 5 weather fields."""
    result = await get_current_weather("Athens", region="Georgia", country_code="US")
    lines = result.splitlines()
    assert len(lines) == 6


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_current_weather_output_labels():
    """Each output line carries the expected label for its field."""
    result = await get_current_weather("Athens", region="Georgia", country_code="US")
    lines = result.splitlines()
    assert lines[0].startswith("Weather for ")
    assert "Temperature:" in lines[1]
    assert "°C" in lines[1] and "°F" in lines[1]
    assert "Feels like:" in lines[2]
    assert "Humidity:" in lines[3]
    assert "Wind:" in lines[4] and "km/h" in lines[4]
    assert "Conditions:" in lines[5]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_current_weather_city_only():
    """Calling with just a city name (no region/country) still returns a result."""
    result = await get_current_weather("London")
    assert isinstance(result, str)
    assert result.startswith("Weather for ")


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_current_weather_output_includes_postcode():
    """Location header includes the postcode returned by the geocoder."""
    result = await get_current_weather("Athens", region="Georgia", country_code="US")
    # Header format: "Weather for {city}, {region}, {country}, {postcode}:"
    assert "30601" in result.splitlines()[0]


# ---------------------------------------------------------------------------
# Unit tests (mocked)
# ---------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_current_weather_unknown_city_returns_error():
    """geocode_location returning None produces a user-readable 'not found' string."""
    with patch(
        "src.tools.current_weather.geocode_location", new=AsyncMock(return_value=None)
    ):
        result = await get_current_weather("xyznotacity")
    assert "not found" in result.lower()
    assert "xyznotacity" in result


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_current_weather_api_error_returns_error():
    """RuntimeError from fetch_current_weather is caught and returned as a string."""
    with (
        patch(
            "src.tools.current_weather.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.current_weather.fetch_current_weather",
            new=AsyncMock(side_effect=RuntimeError("API down")),
        ),
    ):
        result = await get_current_weather("Athens")
    assert "Could not retrieve weather" in result
    assert "Athens" in result


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_current_weather_fahrenheit_conversion():
    """Celsius-to-Fahrenheit conversion is correct: 12.5°C → 54.5°F."""
    with (
        patch(
            "src.tools.current_weather.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.current_weather.fetch_current_weather",
            new=AsyncMock(return_value=MOCK_WEATHER),
        ),
    ):
        result = await get_current_weather("Athens")
    assert "12.5°C" in result
    assert "54.5°F" in result


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_current_weather_feels_like_conversion():
    """Feels-like is also converted: MOCK_WEATHER apparent_temperature 10.0°C → 50.0°F."""
    with (
        patch(
            "src.tools.current_weather.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.current_weather.fetch_current_weather",
            new=AsyncMock(return_value=MOCK_WEATHER),
        ),
    ):
        result = await get_current_weather("Athens")
    assert "10.0°C" in result
    assert "50.0°F" in result


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_current_weather_location_header():
    """Location header uses city, region, country, and postcode from geocoder."""
    with (
        patch(
            "src.tools.current_weather.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.current_weather.fetch_current_weather",
            new=AsyncMock(return_value=MOCK_WEATHER),
        ),
    ):
        result = await get_current_weather("Athens")
    assert result.startswith("Weather for Athens, Georgia, United States, 30601:")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_current_weather_wmo_fallback_for_unmapped_code():
    """Weather codes not in WMO_CODES map produce 'Unknown conditions'."""
    unknown_code_weather = {**MOCK_WEATHER, "weather_code": 9999}
    with (
        patch(
            "src.tools.current_weather.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.current_weather.fetch_current_weather",
            new=AsyncMock(return_value=unknown_code_weather),
        ),
    ):
        result = await get_current_weather("Athens")
    assert "Unknown conditions" in result
