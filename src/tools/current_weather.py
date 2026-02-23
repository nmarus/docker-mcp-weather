"""Tool function for retrieving current weather conditions by city name.

get_current_weather(city, region=None, country_code=None) -> str
    Accepts a city name with optional region and ISO country code for
    disambiguation (e.g., city="Atlanta", region="Georgia", country_code="US").
    Geocodes the city to coordinates, fetches current conditions from the
    Open-Meteo API, and returns a formatted multi-line string ready for
    MCP content responses.

Output format:
    Weather for {Name}, {Country}:
    Temperature: {C}°C / {F}°F
    Feels like: {C}°C / {F}°F
    Humidity: {%}%
    Wind: {speed} km/h
    Conditions: {description}

Error handling:
    Unknown cities return a helpful error string; no exceptions propagate
    to the caller. API errors are also caught and returned as strings.
"""

from src.clients.geocoder import geocode_location
from src.clients.weather import fetch_current_weather
from src.wmo_codes import WMO_CODES


async def get_current_weather(
    city: str,
    region: str | None = None,
    country_code: str | None = None,
) -> str:
    """Return a formatted string with current weather conditions for the given city.

    Args:
        city: City name to query (e.g., "London", "Tokyo", "Paris").
        region: Optional state/region/province name (e.g., "Georgia").
        country_code: Optional ISO country code (e.g., "US", "FR").

    Returns:
        A formatted multi-line string containing temperature (°C and °F),
        feels-like temperature, humidity, wind speed, and weather conditions.
        Returns a helpful error string if the city is not found or the API
        call fails — never raises an exception.
    """
    location = await geocode_location(city, region=region, country_code=country_code)
    if location is None:
        return (
            f"City '{city}' not found. "
            "Try including a country code, e.g. 'Paris, FR' or 'London, GB'."
        )

    try:
        weather = await fetch_current_weather(
            location["latitude"], location["longitude"]
        )
    except RuntimeError as e:
        return f"Could not retrieve weather for '{city}': {e}"

    celsius = weather["temperature_2m"]
    fahrenheit = round((celsius * 9 / 5) + 32, 1)
    feels_like_c = weather["apparent_temperature"]
    feels_like_f = round((feels_like_c * 9 / 5) + 32, 1)
    condition = WMO_CODES.get(weather["weather_code"], "Unknown conditions")

    return (
        f"Weather for {location['city']}, {location['region']}, "
        f"{location['country']}, {location['postcode']}:\n"
        f"Temperature: {celsius}°C / {fahrenheit}°F\n"
        f"Feels like: {feels_like_c}°C / {feels_like_f}°F\n"
        f"Humidity: {weather['relative_humidity_2m']}%\n"
        f"Wind: {weather['wind_speed_10m']} km/h\n"
        f"Conditions: {condition}"
    )
