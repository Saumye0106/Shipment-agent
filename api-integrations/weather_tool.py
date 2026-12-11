"""
weather_tool.py — OpenWeatherMap integration for the Shipment Agent.

Called by the LangChain ReAct agent to assess weather risk along a route.
Falls back to mock data when MOCK_WEATHER=true or when the API key is absent.

Usage (backend team wires this into LangChain tools):
    from api_integrations.weather_tool import weather_tool
    risk = weather_tool(["Dubai", "Suez Canal", "Rotterdam"])
"""

import os
import httpx
from typing import Literal

RiskLevel = Literal["low", "medium", "high"]

OPENWEATHER_KEY = os.getenv("OPENWEATHER_API_KEY", "")
OPENWEATHER_URL = os.getenv("OPENWEATHER_BASE_URL", "https://api.openweathermap.org/data/2.5")
USE_MOCK = os.getenv("MOCK_WEATHER", "false").lower() == "true" or not OPENWEATHER_KEY

# ── Mock data ──────────────────────────────────────────────────────────────────
MOCK_WEATHER: dict[str, dict] = {
    "default": {"risk_level": "low", "description": "Clear skies, no significant weather events"},
    "arabian sea": {"risk_level": "medium", "description": "Moderate swells, seasonal monsoon activity"},
    "north atlantic": {"risk_level": "medium", "description": "Choppy conditions, 2–3m waves forecast"},
    "suez canal": {"risk_level": "low", "description": "Calm conditions, transit unrestricted"},
    "english channel": {"risk_level": "low", "description": "Light winds, good visibility"},
}


def _mock_risk(waypoints: list[str]) -> dict:
    """Return mock weather risk for the given waypoints."""
    for wp in waypoints:
        key = wp.lower()
        for known, data in MOCK_WEATHER.items():
            if known in key:
                return {"risk_level": data["risk_level"], "waypoints": waypoints, "description": data["description"]}
    return {"risk_level": "low", "waypoints": waypoints, "description": MOCK_WEATHER["default"]["description"]}


def _score_wind_speed(speed_ms: float) -> RiskLevel:
    if speed_ms < 8:
        return "low"
    elif speed_ms < 15:
        return "medium"
    return "high"


async def _live_risk(waypoints: list[str]) -> dict:
    """Fetch real weather from OpenWeatherMap for each waypoint, return aggregate risk."""
    risk_scores = []
    descriptions = []
    async with httpx.AsyncClient(timeout=10) as client:
        for city in waypoints:
            try:
                r = await client.get(
                    f"{OPENWEATHER_URL}/weather",
                    params={"q": city, "appid": OPENWEATHER_KEY, "units": "metric"},
                )
                r.raise_for_status()
                data = r.json()
                wind_speed = data.get("wind", {}).get("speed", 0)
                weather_main = data.get("weather", [{}])[0].get("main", "Clear")
                risk = _score_wind_speed(wind_speed)
                risk_scores.append(risk)
                descriptions.append(f"{city}: {weather_main}, wind {wind_speed} m/s → {risk} risk")
            except Exception:
                risk_scores.append("low")  # fail-safe

    # Aggregate: any "high" wins, else any "medium" wins
    aggregate: RiskLevel = "low"
    if "high" in risk_scores:
        aggregate = "high"
    elif "medium" in risk_scores:
        aggregate = "medium"

    return {"risk_level": aggregate, "waypoints": waypoints, "description": "; ".join(descriptions)}


def weather_tool(waypoints: list[str]) -> dict:
    """
    Synchronous wrapper used by LangChain tool definitions.
    Returns: { risk_level: "low"|"medium"|"high", waypoints: [...], description: str }
    """
    if USE_MOCK:
        return _mock_risk(waypoints)

    import asyncio
    return asyncio.run(_live_risk(waypoints))
