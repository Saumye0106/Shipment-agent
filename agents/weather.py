import logging
from typing import List

import httpx

from config import OPENWEATHER_CURRENT_URL, WEATHER_KEY
from orchestrator.models import WeatherResult
from orchestrator.tools import weather_tool


logger = logging.getLogger(__name__)


class WeatherAgent:
    """
    Weather Agent

    Responsibilities
    ----------------
    1. Assess weather risk for shipment modes.
    2. Use OpenWeatherMap when available.
    3. Fall back to mock weather tool.
    4. Return WeatherResult for each transport mode.
    """

    SUPPORTED_MODES = [
        "air",
        "sea",
        "road",
    ]

    def __init__(self):

        self.api_key = WEATHER_KEY

        self.base_url = OPENWEATHER_CURRENT_URL

        self.timeout = httpx.Timeout(20)

    # PUBLIC API
    async def run(
        self,
        origin: str,
        destination: str,
    ) -> List[WeatherResult]:

        logger.info(
            "Fetching weather for %s -> %s",
            origin,
            destination,
        )

        if self.api_key:

            try:

                return await self._fetch_weather(
                    origin,
                    destination,
                )

            except Exception as exc:

                logger.warning(
                    "Weather API failed. Using mock data. %s",
                    exc,
                )

        return await self._mock_weather(
            origin,
            destination,
        )

    # MOCK
    async def _mock_weather(
        self,
        origin: str,
        destination: str,
    ) -> List[WeatherResult]:

        results = []

        for mode in self.SUPPORTED_MODES:

            result = await weather_tool(
                origin=origin,
                destination=destination,
                mode=mode,
                mock=True,
            )

            results.append(result)

        return results

    # OPENWEATHER
    async def _fetch_weather(
        self,
        origin: str,
        destination: str,
    ) -> List[WeatherResult]:

        destination_weather = await self._city_weather(destination)

        return [
            self._build_weather_result("air", destination_weather),
            self._build_weather_result("sea", destination_weather),
            self._build_weather_result("road", destination_weather),
        ]

    # CITY WEATHER
    async def _city_weather(
        self,
        city: str,
    ) -> dict:

        params = {
            "q": city,
            "appid": self.api_key,
            "units": "metric",
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:

            response = await client.get(
                self.base_url,
                params=params,
            )

        response.raise_for_status()

        return response.json()
    
    # BUILD RESULT
    def _build_weather_result(
        self,
        mode: str,
        weather: dict,
    ) -> WeatherResult:

        risk = self._calculate_risk(weather, mode)

        description = self._generate_description(
            weather,
            risk,
            mode,
        )

        return WeatherResult(
            mode=mode,
            risk_level=risk,
            description=description,
        )

    # RISK ENGINE
    def _calculate_risk(
        self,
        weather: dict,
        mode: str,
    ) -> str:

        wind_speed = weather.get("wind", {}).get("speed", 0)
        visibility = weather.get("visibility", 10000)
        weather_data = weather.get("weather", [])

        weather_type = ""

        if weather_data:
            weather_type = weather_data[0].get("main", "").lower()

        score = 0

        # Rain
        if weather_type in ["rain", "drizzle"]:
            score += 2

        # Thunderstorm
        if weather_type == "thunderstorm":
            score += 5

        # Snow
        if weather_type == "snow":
            score += 4

        # Fog / Mist
        if weather_type in [
            "mist",
            "fog",
            "haze",
            "smoke",
        ]:
            score += 3

        # Wind
        if wind_speed > 20:
            score += 4

        elif wind_speed > 12:
            score += 2

        # Visibility
        if visibility < 1000:
            score += 4

        elif visibility < 4000:
            score += 2

        # Mode Adjustments
        if mode == "air":
            score += 2

        elif mode == "sea":
            score += 1

        # Final Risk
        if score >= 8:
            return "high"

        if score >= 4:
            return "medium"

        return "low"

    # DESCRIPTION
    def _generate_description(
        self,
        weather: dict,
        risk: str,
        mode: str,
    ) -> str:

        condition = "Unknown"

        if weather.get("weather"):

            condition = weather["weather"][0]["description"].capitalize()

        wind = weather.get(
            "wind",
            {},
        ).get(
            "speed",
            0,
        )

        temp = weather.get(
            "main",
            {},
        ).get(
            "temp",
            "N/A",
        )

        return (
            f"{condition}. "
            f"Temperature {temp}°C, "
            f"Wind {wind} m/s. "
            f"Estimated {risk} weather risk for {mode} transport."
        )

    # VALIDATION
    def validate(
        self,
        results: List[WeatherResult],
    ) -> None:

        if not results:
            raise ValueError(
                "No weather results returned."
            )

        valid_risks = {
            "low",
            "medium",
            "high",
        }

        for result in results:

            if result.mode not in self.SUPPORTED_MODES:

                raise ValueError(
                    f"Unsupported mode '{result.mode}'."
                )

            if result.risk_level not in valid_risks:

                raise ValueError(
                    f"Invalid weather risk "
                    f"'{result.risk_level}'."
                )

    # ENTRY POINT
    async def get_weather(
        self,
        origin: str,
        destination: str,
    ) -> List[WeatherResult]:

        results = await self.run(
            origin,
            destination,
        )

        self.validate(results)

        logger.info(
            "Weather assessment completed for %d transport modes.",
            len(results),
        )

        return results