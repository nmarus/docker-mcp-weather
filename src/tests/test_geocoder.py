"""Tests for src/clients/geocoder.py — the Open-Meteo Geocoding API client.

Integration tests hit the live Open-Meteo Geocoding API and require internet
access. Unit tests mock httpx.AsyncClient to test error-handling and filtering
logic (region case-sensitivity, country_code uppercasing, empty results)
without making network calls.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from src.clients.geocoder import geocode_location

EXPECTED_KEYS = {
    "latitude",
    "longitude",
    "city",
    "region",
    "country",
    "country_code",
    "postcode",
}


def _mock_client_with_json(payload: dict):
    """Return a mock AsyncClient context manager that returns payload on get()."""
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json = MagicMock(return_value=payload)
    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=mock_response)
    return mock_client


# ---------------------------------------------------------------------------
# Integration tests (live API)
# ---------------------------------------------------------------------------


@pytest.mark.integration
@pytest.mark.asyncio
async def test_geocode_location_returns_expected_keys():
    """Successful geocode returns a dict with all required location keys."""
    result = await geocode_location("London")
    assert result is not None
    assert EXPECTED_KEYS <= result.keys()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_geocode_location_coordinates_are_numeric():
    """Latitude and longitude are floats, not strings or None."""
    result = await geocode_location("Tokyo")
    assert result is not None
    assert isinstance(result["latitude"], float)
    assert isinstance(result["longitude"], float)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_geocode_location_with_region_and_country_code():
    """Region + country_code filtering resolves to the correct sub-national location."""
    result = await geocode_location("Athens", region="Georgia", country_code="US")
    assert result is not None
    assert result["city"] == "Athens"
    assert result["country_code"] == "US"
    assert result["region"].lower() == "georgia"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_geocode_location_country_code_only():
    """country_code alone is sufficient to disambiguate common city names."""
    result = await geocode_location("Paris", country_code="FR")
    assert result is not None
    assert result["country_code"] == "FR"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_geocode_location_unknown_city_returns_none():
    """Nonsense city names that return zero results produce None, not an exception."""
    result = await geocode_location("xyznotacityxyz12345")
    assert result is None


@pytest.mark.integration
@pytest.mark.asyncio
async def test_geocode_location_region_mismatch_returns_none():
    """Region filter that matches no results returns None rather than a wrong city."""
    # Atlanta exists but no admin1 value matches "Xyzregionxyz"
    result = await geocode_location("Atlanta", region="Xyzregionxyz", country_code="US")
    assert result is None


# ---------------------------------------------------------------------------
# Unit tests (mocked)
# ---------------------------------------------------------------------------


@pytest.mark.unit
@pytest.mark.asyncio
async def test_geocode_location_returns_none_on_timeout():
    """TimeoutException is caught and returns None (not re-raised)."""
    with patch("src.clients.geocoder.httpx.AsyncClient") as mock_cls:
        mock_client = MagicMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(side_effect=httpx.TimeoutException("timed out"))
        mock_cls.return_value = mock_client

        result = await geocode_location("London")
        assert result is None


@pytest.mark.unit
@pytest.mark.asyncio
async def test_geocode_location_returns_none_on_http_error():
    """HTTPStatusError (e.g., 429, 503) is caught and returns None."""
    with patch("src.clients.geocoder.httpx.AsyncClient") as mock_cls:
        mock_request = httpx.Request("GET", "https://example.com")
        mock_response_obj = httpx.Response(503, request=mock_request)
        mock_client = MagicMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(
            side_effect=httpx.HTTPStatusError(
                "error", request=mock_request, response=mock_response_obj
            )
        )
        mock_cls.return_value = mock_client

        result = await geocode_location("London")
        assert result is None


@pytest.mark.unit
@pytest.mark.asyncio
async def test_geocode_location_returns_none_on_empty_results():
    """API response with an empty 'results' list returns None."""
    with patch("src.clients.geocoder.httpx.AsyncClient") as mock_cls:
        mock_cls.return_value = _mock_client_with_json({"results": []})
        result = await geocode_location("London")
        assert result is None


@pytest.mark.unit
@pytest.mark.asyncio
async def test_geocode_location_region_filter_is_case_insensitive():
    """Region matching ignores case so 'GEORGIA' matches 'Georgia' in admin1."""
    payload = {
        "results": [
            {
                "latitude": 33.96,
                "longitude": -83.38,
                "name": "Athens",
                "admin1": "Georgia",
                "country": "United States",
                "country_code": "US",
                "postcodes": ["30601"],
            }
        ]
    }
    with patch("src.clients.geocoder.httpx.AsyncClient") as mock_cls:
        mock_cls.return_value = _mock_client_with_json(payload)
        result = await geocode_location("Athens", region="GEORGIA")
    assert result is not None
    assert result["city"] == "Athens"


@pytest.mark.unit
@pytest.mark.asyncio
async def test_geocode_location_country_code_uppercased():
    """country_code is uppercased before being sent to the API."""
    with patch("src.clients.geocoder.httpx.AsyncClient") as mock_cls:
        mock_cls.return_value = _mock_client_with_json({"results": []})
        await geocode_location("Paris", country_code="fr")
        call_kwargs = mock_cls.return_value.get.call_args
        # params may be positional or keyword depending on call site
        params = call_kwargs[1].get("params") or call_kwargs[0][1]
        assert params["countryCode"] == "FR"
