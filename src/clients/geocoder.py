"""Async geocoding client using the Open-Meteo Geocoding API.

geocode_location(city, region=None, country_code=None) -> dict | None

Returns:
    dict with keys:
        latitude, longitude, city, region, country, country_code, postcode
    or None if no match or request error.
"""

import httpx
from typing import Optional

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
TIMEOUT = httpx.Timeout(connect=5.0, read=10.0, write=5.0, pool=5.0)

async def geocode_location(
    city: str,
    region: Optional[str] = None,
    country_code: Optional[str] = None,
) -> dict | None:
    """Resolve a city name (with optional region and country) to location metadata.

    Args:
        city: City name (e.g. "Atlanta")
        region: Optional state/region/province name (e.g. "Georgia")
        country_code: Optional ISO country code (e.g. "US")

    Returns:
        Dict with location metadata or None if not found/error.
    """
    try:
        params = {
            "name": city,
            "count": 10,
            "language": "en",
        }

        if country_code:
            params["countryCode"] = country_code.upper()

        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.get(GEOCODING_URL, params=params)
            response.raise_for_status()
            data = response.json()

        results = data.get("results", [])
        if not results:
            return None

        # Optional region filtering (case-insensitive admin1 match)
        if region:
            region_lower = region.strip().lower()
            results = [
                r for r in results
                if r.get("admin1", "").strip().lower() == region_lower
            ]

        if not results:
            return None

        loc = results[0]

        return {
            "latitude": loc["latitude"],
            "longitude": loc["longitude"],
            "city": loc["name"],
            "region": loc.get("admin1", ""),
            "country": loc["country"],
            "country_code": loc.get("country_code", ""),
            "postcode": loc.get("postcodes", [""])[0],
        }

    except (httpx.TimeoutException, httpx.HTTPStatusError):
        return None
