import logging
from typing import List

import httpx

from config import MARINETRAFFIC_KEY, MARINETRAFFIC_URL
from orchestrator.models import CongestionResult
from orchestrator.tools import congestion_tool


logger = logging.getLogger(__name__)


class CongestionAgent:
    """
    Port Congestion Agent

    Responsibilities
    ----------------
    1. Assess destination port congestion.
    2. Use MarineTraffic (or similar provider) when available.
    3. Fall back to mock congestion tool.
    4. Return congestion information for each transport mode.
    """

    SUPPORTED_MODES = [
        "air",
        "sea",
        "road",
    ]

    def __init__(self):
        self.api_key = MARINETRAFFIC_KEY
        self.base_url = MARINETRAFFIC_URL
        self.timeout = httpx.Timeout(20)

    async def run(
        self,
        origin: str,
        destination: str,
    ) -> List[CongestionResult]:

        logger.info(
            "Fetching congestion information for %s -> %s",
            origin,
            destination,
        )

        if self.api_key:

            try:

                return await self._fetch_congestion(
                    origin,
                    destination,
                )

            except Exception as exc:

                logger.warning(
                    "Congestion API failed. Using mock data. %s",
                    exc,
                )

        return await self._mock_congestion(
            origin,
            destination,
        )

    async def _mock_congestion(
        self,
        origin: str,
        destination: str,
    ) -> List[CongestionResult]:

        results = []

        for mode in self.SUPPORTED_MODES:

            result = await congestion_tool(
                origin=origin,
                destination=destination,
                mode=mode,
                mock=True,
            )

            results.append(
                CongestionResult(
                    mode=mode,
                    port_name=f"{destination} Port",
                    port_code=result.port_code,
                    delay_days=result.delay_days,
                    status=result.status,
                )
            )

        return results

    async def _fetch_congestion(
        self,
        origin: str,
        destination: str,
    ) -> List[CongestionResult]:

        params = {
            "api_key": self.api_key,
            "destination": destination,
        }

        async with httpx.AsyncClient(
            timeout=self.timeout
        ) as client:

            response = await client.get(
                self.base_url,
                params=params,
            )

        response.raise_for_status()

        data = response.json()

        return self._parse_response(data)

    def _parse_response(
        self,
        data: dict,
    ) -> List[CongestionResult]:
        """
        Expected response (replace according to your provider)

        {
            "ports":[
                {
                    "mode":"sea",
                    "port_name":"Singapore Port",
                    "port_code":"SGSIN",
                    "delay_days":2
                }
            ]
        }
        """

        results: List[CongestionResult] = []

        ports = data.get("ports", [])

        for port in ports:

            delay_days = int(
                port.get("delay_days", 0)
            )

            results.append(
                CongestionResult(
                    mode=port.get("mode", "sea"),
                    port_name=port.get(
                        "port_name",
                        "Unknown Port",
                    ),
                    port_code=port.get(
                        "port_code",
                        "UNKNOWN",
                    ),
                    delay_days=delay_days,
                    status=self._classify_status(delay_days),
                )
            )

        return results

    def _classify_status(
        self,
        delay_days: int,
    ) -> str:

        if delay_days <= 1:
            return "clear"

        if delay_days <= 3:
            return "moderate"

        return "severe"

    def validate(
        self,
        results: List[CongestionResult],
    ) -> None:

        if not results:
            raise ValueError(
                "No congestion results returned."
            )

        valid_status = {
            "clear",
            "moderate",
            "severe",
        }

        for result in results:

            if result.status not in valid_status:
                raise ValueError(
                    f"Invalid congestion status '{result.status}'."
                )

            if result.delay_days < 0:
                raise ValueError(
                    "Delay days cannot be negative."
                )

            if not result.port_code:
                raise ValueError(
                    "Missing port code."
                )

            if not result.port_name:
                raise ValueError(
                    "Missing port name."
                )

    def highest_delay(
        self,
        results: List[CongestionResult],
    ) -> CongestionResult:

        return max(
            results,
            key=lambda x: x.delay_days,
        )

    def lowest_delay(
        self,
        results: List[CongestionResult],
    ) -> CongestionResult:

        return min(
            results,
            key=lambda x: x.delay_days,
        )

    def average_delay(
        self,
        results: List[CongestionResult],
    ) -> float:

        if not results:
            return 0.0

        total = sum(result.delay_days for result in results)

        return total / len(results)