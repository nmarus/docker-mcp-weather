"""Tests for src/tools/forecast.py — the get_forecast tool.

Integration tests hit the live Open-Meteo API (geocoding + forecast endpoints)
and require internet access. Unit tests mock geocode_location and
fetch_hourly_forecast to validate output formatting and error-handling branches
in isolation.

Mock fixtures:
    MOCK_LOCATION — Athens, GA coordinates and metadata
    MOCK_FORECAST — 24-hour forecast with deterministic values for assertions
"""

from unittest.mock import AsyncMock, patch

import pytest

from src.tools.forecast import get_forecast

MOCK_LOCATION = {
    "latitude": 33.9609,
    "longitude": -83.3831,
    "city": "Athens",
    "region": "Georgia",
    "country": "United States",
    "country_code": "US",
    "postcode": "30601",
}

# 24 hourly entries with known values for deterministic output assertions.
# temperature_2m: 10.0°C at hour 0, increasing by 0.5°C each hour.
# precipitation_probability: cycles 0, 5, 10, 15, 20, 0, 5, ... (5 * (h % 5)).
MOCK_FORECAST = {
    "timezone_abbreviation": "EST",
    "hourly": {
        "time": [f"2026-02-20T{h:02d}:00" for h in range(24)],
        "temperature_2m": [10.0 + h * 0.5 for h in range(24)],
        "precipitation_probability": [5 * (h % 5) for h in range(24)],
        "weather_code": [1] * 24,
    },
}


# ---------------------------------------------------------------------------
# Integration tests (live API)
# ---------------------------------------------------------------------------


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_forecast_returns_string():
    """Tool always returns a string (the MCP content type for text results)."""
    result = await get_forecast("Athens", region="Georgia", country_code="US")
    assert isinstance(result, str)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_forecast_has_25_lines():
    """Output is exactly 25 lines: 1 header + 24 hourly entries."""
    result = await get_forecast("Athens", region="Georgia", country_code="US")
    lines = result.splitlines()
    assert len(lines) == 25


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_forecast_header_format():
    """First line starts with the expected '24-Hour Forecast for' prefix."""
    result = await get_forecast("Athens", region="Georgia", country_code="US")
    assert result.splitlines()[0].startswith("24-Hour Forecast for ")


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_forecast_hourly_line_format():
    """Every hourly line includes temperature in both °C and °F, and precipitation."""
    result = await get_forecast("Athens", region="Georgia", country_code="US")
    for line in result.splitlines()[1:]:
        assert "°C" in line and "°F" in line
        assert "Precip:" in line
        assert "%" in line


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_forecast_city_only():
    """Calling with just a city name (no region/country) still returns a result."""
    result = await get_forecast("Tokyo")
    assert isinstance(result, str)
    assert result.startswith("24-Hour Forecast for ")


# ---------------------------------------------------------------------------
# Unit tests (mocked)
# ---------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_forecast_unknown_city_returns_error():
    """geocode_location returning None produces a user-readable 'not found' string."""
    with patch("src.tools.forecast.geocode_location", new=AsyncMock(return_value=None)):
        result = await get_forecast("xyznotacity")
    assert "not found" in result.lower()
    assert "xyznotacity" in result


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_forecast_api_error_returns_error():
    """RuntimeError from fetch_hourly_forecast is caught and returned as a string."""
    with (
        patch(
            "src.tools.forecast.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.forecast.fetch_hourly_forecast",
            new=AsyncMock(side_effect=RuntimeError("API down")),
        ),
    ):
        result = await get_forecast("Athens")
    assert "Could not retrieve forecast" in result
    assert "Athens" in result


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_forecast_location_header():
    """Header line uses city, region, country, and postcode from the geocoder."""
    with (
        patch(
            "src.tools.forecast.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.forecast.fetch_hourly_forecast",
            new=AsyncMock(return_value=MOCK_FORECAST),
        ),
    ):
        result = await get_forecast("Athens")
    assert result.startswith(
        "24-Hour Forecast for Athens, Georgia, United States, 30601:"
    )


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_forecast_exactly_24_hourly_lines():
    """Exactly 24 data lines follow the header (one per forecast hour)."""
    with (
        patch(
            "src.tools.forecast.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.forecast.fetch_hourly_forecast",
            new=AsyncMock(return_value=MOCK_FORECAST),
        ),
    ):
        result = await get_forecast("Athens")
    lines = result.splitlines()
    assert len(lines) == 25  # 1 header + 24 entries


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_forecast_timezone_label_in_lines():
    """Timezone abbreviation from the API is embedded in every hourly line."""
    with (
        patch(
            "src.tools.forecast.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.forecast.fetch_hourly_forecast",
            new=AsyncMock(return_value=MOCK_FORECAST),
        ),
    ):
        result = await get_forecast("Athens")
    for line in result.splitlines()[1:]:
        assert "EST" in line


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_forecast_fahrenheit_conversion():
    """Temperature at hour 0 is 10.0°C — converted to 50.0°F in the output line."""
    with (
        patch(
            "src.tools.forecast.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.forecast.fetch_hourly_forecast",
            new=AsyncMock(return_value=MOCK_FORECAST),
        ),
    ):
        result = await get_forecast("Athens")
    # First hourly line (index 1): temp is 10.0°C → 50.0°F
    first_hourly = result.splitlines()[1]
    assert "10.0°C" in first_hourly
    assert "50.0°F" in first_hourly


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_forecast_wmo_fallback_for_unmapped_code():
    """Weather codes not in WMO_CODES map produce 'Unknown conditions' per line."""
    unknown_forecast = {
        **MOCK_FORECAST,
        "hourly": {**MOCK_FORECAST["hourly"], "weather_code": [9999] * 24},
    }
    with (
        patch(
            "src.tools.forecast.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.forecast.fetch_hourly_forecast",
            new=AsyncMock(return_value=unknown_forecast),
        ),
    ):
        result = await get_forecast("Athens")
    for line in result.splitlines()[1:]:
        assert "Unknown conditions" in line


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_forecast_precipitation_values_in_lines():
    """Precipitation probability from mock data appears correctly in output lines.

    MOCK_FORECAST precipitation cycles: 0, 5, 10, 15, 20, 0, 5, ... (5 * (h % 5))
    Hour 0 → 0%, hour 1 → 5%, hour 4 → 20%.
    """
    with (
        patch(
            "src.tools.forecast.geocode_location",
            new=AsyncMock(return_value=MOCK_LOCATION),
        ),
        patch(
            "src.tools.forecast.fetch_hourly_forecast",
            new=AsyncMock(return_value=MOCK_FORECAST),
        ),
    ):
        result = await get_forecast("Athens")
    lines = result.splitlines()
    assert "Precip: 0%" in lines[1]  # hour 0: 5 * (0 % 5) = 0
    assert "Precip: 5%" in lines[2]  # hour 1: 5 * (1 % 5) = 5
    assert "Precip: 20%" in lines[5]  # hour 4: 5 * (4 % 5) = 20
