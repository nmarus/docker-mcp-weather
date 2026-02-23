"""Tool function for retrieving a 24-hour hourly weather forecast by city name.

get_forecast(city, region=None, country_code=None) -> str
    Accepts a city name with optional region and ISO country code for
    disambiguation (e.g., city="Atlanta", region="Georgia", country_code="US").
    Geocodes the city to coordinates, fetches a 24-hour hourly forecast from
    the Open-Meteo API, and returns a formatted multi-line string ready for
    MCP content responses.

Output format:
    24-Hour Forecast for {Name}, {Country}:
    {ISO-timestamp} {TZ}: {C}°C/{F}°F, Precip: {%}%, {condition}
    ... (24 hourly lines total)

Each hourly line includes:
    - Local timestamp with timezone abbreviation label
    - Temperature in both °C and °F
    - Precipitation probability as a percentage
    - Human-readable weather condition from WMO code

Error handling:
    Unknown cities return a helpful error string; no exceptions propagate
    to the caller. API errors are also caught and returned as strings.
"""

from src.clients.geocoder import geocode_location
from src.clients.weather import fetch_hourly_forecast
from src.wmo_codes import WMO_CODES


async def get_forecast(
    city: str,
    region: str | None = None,
    country_code: str | None = None,
) -> str:
    """Return a formatted 24-hour hourly forecast string for the given city.

    Args:
        city: City name to query (e.g., "Tokyo", "New York", "Berlin").
        region: Optional state/region/province name (e.g., "Georgia").
        country_code: Optional ISO country code (e.g., "US", "DE").

    Returns:
        A formatted string with a header line followed by exactly 24 hourly
        forecast lines, each containing local timestamp (with timezone label),
        temperature in °C and °F, precipitation probability, and weather
        conditions. Returns a helpful error string if the city is not found or
        the API call fails — never raises an exception.
    """
    location = await geocode_location(city, region=region, country_code=country_code)
    if location is None:
        return (
            f"City '{city}' not found. "
            "Try including a country code, e.g. 'Paris, FR' or 'London, GB'."
        )

    try:
        forecast_data = await fetch_hourly_forecast(
            location["latitude"], location["longitude"]
        )
    except RuntimeError as e:
        return f"Could not retrieve forecast for '{city}': {e}"

    hourly = forecast_data["hourly"]
    tz_abbr = forecast_data.get("timezone_abbreviation", "")
    times = hourly["time"]
    temps = hourly["temperature_2m"]
    precips = hourly["precipitation_probability"]
    codes = hourly["weather_code"]

    header = (
        f"24-Hour Forecast for {location['city']}, {location['region']}, "
        f"{location['country']}, {location['postcode']}:"
    )
    entries = []
    for i in range(24):
        f_temp = round((temps[i] * 9 / 5) + 32, 1)
        condition = WMO_CODES.get(codes[i], "Unknown conditions")
        line = (
            f"{times[i]} {tz_abbr}: {temps[i]}°C/{f_temp}°F, "
            f"Precip: {precips[i]}%, {condition}"
        )
        entries.append(line)

    return header + "\n" + "\n".join(entries)
