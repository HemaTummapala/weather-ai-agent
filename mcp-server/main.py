"""
Weather MCP Server
==================
Wraps the Open-Meteo free weather API (https://open-meteo.com/).
No API key required — Open-Meteo is completely free and open.

Exposes three MCP tools via SSE on port 8001:
  - search_location        : Geocode a city name to lat/lng coordinates
  - get_current_weather    : Fetch real-time weather conditions
  - get_weather_forecast   : Fetch a multi-day (1–7 day) forecast

Start with:
    python main.py
"""

import json
import os

import httpx
from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Server configuration — read from env vars with sensible defaults
# ---------------------------------------------------------------------------
_HOST = os.getenv("MCP_HOST", "0.0.0.0")
_PORT = int(os.getenv("MCP_PORT", "8001"))

# ---------------------------------------------------------------------------
# Initialise FastMCP server
# host="0.0.0.0" binds to all interfaces (required for Docker / LAN access)
# ---------------------------------------------------------------------------
mcp = FastMCP(
    name="WeatherMCP",
    instructions=(
        "Provides real-time and forecast weather data worldwide "
        "using the Open-Meteo API. No API key required."
    ),
    host=_HOST,
    port=_PORT,
)

# ---------------------------------------------------------------------------
# Open-Meteo endpoints (free, no auth)
# ---------------------------------------------------------------------------
OPEN_METEO_BASE = "https://api.open-meteo.com/v1"
GEOCODING_BASE  = "https://geocoding-api.open-meteo.com/v1"

# WMO Weather interpretation codes → human-readable descriptions
# Ref: https://open-meteo.com/en/docs#weathervariables
WMO_CODES: dict[int, str] = {
    0:  "Clear sky",
    1:  "Mainly clear",       2:  "Partly cloudy",        3:  "Overcast",
    45: "Fog",                48: "Depositing rime fog",
    51: "Light drizzle",      53: "Moderate drizzle",     55: "Dense drizzle",
    56: "Light freezing drizzle",                         57: "Dense freezing drizzle",
    61: "Slight rain",        63: "Moderate rain",        65: "Heavy rain",
    66: "Light freezing rain",                            67: "Heavy freezing rain",
    71: "Slight snow fall",   73: "Moderate snow fall",   75: "Heavy snow fall",
    77: "Snow grains",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


# ---------------------------------------------------------------------------
# Tool 1: search_location
# ---------------------------------------------------------------------------
@mcp.tool()
async def search_location(name: str) -> str:
    """
    Geocode a city or place name and return its geographic coordinates.

    Always call this tool first when the user provides a location by name
    instead of coordinates.  Returns the top matching results.

    Args:
        name: City or place name to search for (e.g. "London", "New York").

    Returns:
        JSON array of up to 3 matching locations, each with:
        name, region, country, country_code, latitude, longitude.
    """
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            f"{GEOCODING_BASE}/search",
            params={"name": name, "count": 5, "language": "en", "format": "json"},
        )
        resp.raise_for_status()
        data = resp.json()

    results = data.get("results", [])
    if not results:
        return json.dumps(
            {"error": f"No location found for '{name}'. Try a different spelling or nearby city."}
        )

    locations = [
        {
            "name":         r["name"],
            "region":       r.get("admin1", ""),
            "country":      r.get("country", "Unknown"),
            "country_code": r.get("country_code", ""),
            "latitude":     r["latitude"],
            "longitude":    r["longitude"],
        }
        for r in results[:3]
    ]
    return json.dumps({"locations": locations}, indent=2)


# ---------------------------------------------------------------------------
# Tool 2: get_current_weather
# ---------------------------------------------------------------------------
@mcp.tool()
async def get_current_weather(
    latitude: float,
    longitude: float,
    location_name: str = "",
) -> str:
    """
    Fetch the current real-time weather for a geographic coordinate.

    Use search_location first if you only have a city name.

    Args:
        latitude:      Decimal latitude of the location.
        longitude:     Decimal longitude of the location.
        location_name: Optional human-readable label for display.

    Returns:
        JSON object containing temperature (°C), feels-like, humidity,
        wind speed/direction, precipitation, pressure, and sky conditions.
    """
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            f"{OPEN_METEO_BASE}/forecast",
            params={
                "latitude":  latitude,
                "longitude": longitude,
                "current": (
                    "temperature_2m,relative_humidity_2m,apparent_temperature,"
                    "precipitation,weather_code,wind_speed_10m,wind_direction_10m,"
                    "surface_pressure,cloud_cover"
                ),
                "timezone":     "auto",
                "forecast_days": 1,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    c    = data.get("current", {})
    code = int(c.get("weather_code", 0))

    return json.dumps(
        {
            "location":           location_name or f"{latitude}°, {longitude}°",
            "observed_at":        c.get("time"),
            "timezone":           data.get("timezone"),
            "conditions":         WMO_CODES.get(code, "Unknown"),
            "temperature_c":      c.get("temperature_2m"),
            "feels_like_c":       c.get("apparent_temperature"),
            "humidity_pct":       c.get("relative_humidity_2m"),
            "wind_speed_kmh":     c.get("wind_speed_10m"),
            "wind_direction_deg": c.get("wind_direction_10m"),
            "precipitation_mm":   c.get("precipitation"),
            "pressure_hpa":       c.get("surface_pressure"),
            "cloud_cover_pct":    c.get("cloud_cover"),
        },
        indent=2,
    )


# ---------------------------------------------------------------------------
# Tool 3: get_weather_forecast
# ---------------------------------------------------------------------------
@mcp.tool()
async def get_weather_forecast(
    latitude: float,
    longitude: float,
    days: int = 7,
    location_name: str = "",
) -> str:
    """
    Fetch a multi-day weather forecast (1–7 days) for a geographic coordinate.

    Returns daily high/low temperatures, precipitation, UV index, sunrise/sunset.

    Args:
        latitude:      Decimal latitude of the location.
        longitude:     Decimal longitude of the location.
        days:          Number of forecast days to retrieve (1–7, default 7).
        location_name: Optional human-readable label for display.

    Returns:
        JSON object with a 'forecast' array of daily records.
    """
    days = max(1, min(days, 7))

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            f"{OPEN_METEO_BASE}/forecast",
            params={
                "latitude":     latitude,
                "longitude":    longitude,
                "daily": (
                    "weather_code,temperature_2m_max,temperature_2m_min,"
                    "precipitation_sum,wind_speed_10m_max,uv_index_max,"
                    "sunrise,sunset"
                ),
                "forecast_days": days,
                "timezone":      "auto",
            },
        )
        resp.raise_for_status()
        data = resp.json()

    daily = data.get("daily", {})

    def _get(key: str, idx: int):
        lst = daily.get(key, [])
        return lst[idx] if idx < len(lst) else None

    forecast = [
        {
            "date":             _get("time", i),
            "conditions":       WMO_CODES.get(int(_get("weather_code", i) or 0), "Unknown"),
            "temp_max_c":       _get("temperature_2m_max", i),
            "temp_min_c":       _get("temperature_2m_min", i),
            "precipitation_mm": _get("precipitation_sum", i),
            "max_wind_kmh":     _get("wind_speed_10m_max", i),
            "uv_index_max":     _get("uv_index_max", i),
            "sunrise":          _get("sunrise", i),
            "sunset":           _get("sunset", i),
        }
        for i in range(len(daily.get("time", [])))
    ]

    return json.dumps(
        {
            "location":      location_name or f"{latitude}°, {longitude}°",
            "days_returned": len(forecast),
            "forecast":      forecast,
        },
        indent=2,
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print(f"Starting Weather MCP Server on http://{_HOST}:{_PORT}/sse")
    mcp.run(transport="sse")
