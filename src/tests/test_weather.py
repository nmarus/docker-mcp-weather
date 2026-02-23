"""Tests for src/clients/weather.py — the Open-Meteo Forecast API client.

Integration tests hit the live Open-Meteo API and require internet access.
Unit tests mock httpx.AsyncClient to verify error-handling branches without
making network calls.

Coordinates used in integration tests: Alpharetta, GA (34.109, -84.020).
"""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from src.clients.weather import fetch_current_weather, fetch_hourly_forecast

# Alpharetta, GA — stable location used across all integration tests
LAT, LON = 34.10927, -84.01991


def _make_mock_client(side_effect):
    """Return a mock AsyncClient context manager that raises side_effect on get()."""
    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(side_effect=side_effect)
    return mock_client


# ---------------------------------------------------------------------------
# fetch_current_weather — integration tests (live API)
# ---------------------------------------------------------------------------


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetch_current_weather_returns_required_keys():
    """API response includes all fields the tool layer depends on."""
    result = await fetch_current_weather(LAT, LON)
    required = {
        "temperature_2m",
        "apparent_temperature",
        "relative_humidity_2m",
        "weather_code",
        "wind_speed_10m",
    }
    assert required <= result.keys()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetch_current_weather_numeric_values():
    """All numeric fields return Python numeric types (not strings or None)."""
    result = await fetch_current_weather(LAT, LON)
    assert isinstance(result["temperature_2m"], (int, float))
    assert isinstance(result["apparent_temperature"], (int, float))
    assert isinstance(result["relative_humidity_2m"], (int, float))
    assert isinstance(result["wind_speed_10m"], (int, float))
    assert isinstance(result["weather_code"], int)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetch_current_weather_humidity_in_range():
    """Relative humidity is a percentage; must be 0–100."""
    result = await fetch_current_weather(LAT, LON)
    assert 0 <= result["relative_humidity_2m"] <= 100


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetch_current_weather_wind_speed_non_negative():
    """Wind speed is a magnitude; negative values would indicate an API bug."""
    result = await fetch_current_weather(LAT, LON)
    assert result["wind_speed_10m"] >= 0


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetch_current_weather_weather_code_non_negative():
    """WMO weather codes are non-negative integers."""
    result = await fetch_current_weather(LAT, LON)
    assert result["weather_code"] >= 0


# ---------------------------------------------------------------------------
# fetch_current_weather — unit tests (mocked)
# ---------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.asyncio
async def test_fetch_current_weather_raises_on_timeout():
    """TimeoutException from httpx is re-raised as RuntimeError."""
    with patch("src.clients.weather.httpx.AsyncClient") as mock_cls:
        mock_cls.return_value = _make_mock_client(httpx.TimeoutException("timed out"))
        with pytest.raises(RuntimeError, match="Weather API error"):
            await fetch_current_weather(LAT, LON)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_fetch_current_weather_raises_on_http_error():
    """Non-2xx HTTP response (e.g., 500) is re-raised as RuntimeError."""
    with patch("src.clients.weather.httpx.AsyncClient") as mock_cls:
        mock_request = httpx.Request("GET", "https://example.com")
        mock_response = httpx.Response(500, request=mock_request)
        mock_cls.return_value = _make_mock_client(
            httpx.HTTPStatusError(
                "server error", request=mock_request, response=mock_response
            )
        )
        with pytest.raises(RuntimeError, match="Weather API error"):
            await fetch_current_weather(LAT, LON)


# ---------------------------------------------------------------------------
# fetch_hourly_forecast — integration tests (live API)
# ---------------------------------------------------------------------------


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetch_hourly_forecast_top_level_keys():
    """Response dict includes 'hourly' data and timezone info."""
    result = await fetch_hourly_forecast(LAT, LON)
    assert "hourly" in result
    assert "timezone_abbreviation" in result


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetch_hourly_forecast_hourly_keys():
    """hourly sub-dict contains all fields consumed by the forecast tool."""
    result = await fetch_hourly_forecast(LAT, LON)
    required = {"time", "temperature_2m", "precipitation_probability", "weather_code"}
    assert required <= result["hourly"].keys()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetch_hourly_forecast_has_at_least_24_entries():
    """Each hourly array must have at least 24 data points."""
    result = await fetch_hourly_forecast(LAT, LON)
    hourly = result["hourly"]
    assert len(hourly["time"]) >= 24
    assert len(hourly["temperature_2m"]) >= 24
    assert len(hourly["precipitation_probability"]) >= 24
    assert len(hourly["weather_code"]) >= 24


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetch_hourly_forecast_timezone_abbreviation_is_string():
    """Timezone abbreviation is a non-empty string (e.g., 'EST', 'GMT')."""
    result = await fetch_hourly_forecast(LAT, LON)
    assert isinstance(result["timezone_abbreviation"], str)
    assert len(result["timezone_abbreviation"]) > 0


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetch_hourly_forecast_precipitation_in_range():
    """Precipitation probability values are percentages; must be 0–100."""
    result = await fetch_hourly_forecast(LAT, LON)
    for prob in result["hourly"]["precipitation_probability"][:24]:
        assert 0 <= prob <= 100


# ---------------------------------------------------------------------------
# fetch_hourly_forecast — unit tests (mocked)
# ---------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.asyncio
async def test_fetch_hourly_forecast_raises_on_timeout():
    """TimeoutException from httpx is re-raised as RuntimeError."""
    with patch("src.clients.weather.httpx.AsyncClient") as mock_cls:
        mock_cls.return_value = _make_mock_client(httpx.TimeoutException("timed out"))
        with pytest.raises(RuntimeError, match="Weather API error"):
            await fetch_hourly_forecast(LAT, LON)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_fetch_hourly_forecast_raises_on_http_error():
    """Non-2xx HTTP response (e.g., 500) is re-raised as RuntimeError."""
    with patch("src.clients.weather.httpx.AsyncClient") as mock_cls:
        mock_request = httpx.Request("GET", "https://example.com")
        mock_response = httpx.Response(500, request=mock_request)
        mock_cls.return_value = _make_mock_client(
            httpx.HTTPStatusError(
                "server error", request=mock_request, response=mock_response
            )
        )
        with pytest.raises(RuntimeError, match="Weather API error"):
            await fetch_hourly_forecast(LAT, LON)
