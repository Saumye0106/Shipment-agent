import asyncio
import logging
from typing import List, Dict, Any

import httpx

from config import (
    FLEXPORT_KEY,
    FLEXPORT_QUOTES_URL,
    FREIGHTOS_KEY,
    FREIGHTOS_QUOTES_URL,
    PRICING_PROVIDER,
)
from orchestrator.models import (
    PricingQuote,
    PricingResult,
)

from orchestrator.tools import pricing_tool


logger = logging.getLogger(__name__)


class PricingAgent:
    """
    Pricing Agent

    Responsibilities
    ----------------
    1. Fetch freight quotations.
    2. Return multiple quotes for every mode.
    3. Support Freightos/Flexport.
    4. Fallback to mock pricing.
    """

    SUPPORTED_MODES = [
        "air",
        "sea",
        "road",
    ]

    def __init__(self):

        self.provider = PRICING_PROVIDER
        self.freightos_key = FREIGHTOS_KEY
        self.flexport_key = FLEXPORT_KEY

        self.timeout = httpx.Timeout(30)

    # PUBLIC API
    async def get_pricing(
        self,
        origin: str,
        destination: str,
        weight_kg: float,
    ) -> List[PricingResult]:

        logger.info(
            "Fetching freight quotations for %s -> %s",
            origin,
            destination,
        )

        if self.provider == "freightos" and self.freightos_key:

            try:

                return await self._fetch_real_quotes(
                    origin,
                    destination,
                    weight_kg,
                )

            except Exception as exc:

                logger.warning(
                    "Freightos API failed. Using mock pricing. %s",
                    exc,
                )

        elif self.provider == "flexport" and self.flexport_key:

            try:

                return await self._fetch_real_quotes(
                    origin,
                    destination,
                    weight_kg,
                )

            except Exception as exc:

                logger.warning(
                    "Flexport API failed. Using mock pricing. %s",
                    exc,
                )

        return await self._mock_quotes(
            origin,
            destination,
            weight_kg,
        )
    
    # MOCK IMPLEMENTATION

    async def _mock_quotes(
        self,
        origin: str,
        destination: str,
        weight_kg: float,
    ) -> List[PricingResult]:

        tasks = [
            pricing_tool(
                origin=origin,
                destination=destination,
                mode=mode,
                weight_kg=weight_kg,
                mock=True,
            )
            for mode in self.SUPPORTED_MODES
        ]

        responses = await asyncio.gather(*tasks)

        pricing_results = []

        for response in responses:

            base_quote = response.quotes[0]
            base = base_quote.cost_usd
            carrier = base_quote.carrier

            quotes = [

                PricingQuote(
                    carrier=carrier,
                    service="Standard",
                    cost_usd=base,
                    transit_days=self._estimate_days(response.mode),
                ),

                PricingQuote(
                    carrier=f"{carrier} Express",
                    service="Express",
                    cost_usd=round(base * 1.18, 2),
                    transit_days=max(
                        1,
                        self._estimate_days(response.mode) - 1,
                    ),
                ),

                PricingQuote(
                    carrier=f"{carrier} Economy",
                    service="Economy",
                    cost_usd=round(base * 0.92, 2),
                    transit_days=self._estimate_days(response.mode) + 2,
                ),
            ]

            pricing_results.append(

                PricingResult(
                    mode=response.mode,
                    quotes=quotes,
                )

            )

        return pricing_results
    
    # REAL API IMPLEMENTATION
    async def _fetch_real_quotes(
        self,
        origin: str,
        destination: str,
        weight_kg: float,
    ) -> List[PricingResult]:

        if self.freightos_key:

            return await self._fetch_freightos(
                origin,
                destination,
                weight_kg,
            )

        return await self._fetch_flexport(
            origin,
            destination,
            weight_kg,
        )
    
    # FREIGHTOS
    async def _fetch_freightos(
        self,
        origin: str,
        destination: str,
        weight_kg: float,
    ) -> List[PricingResult]:

        headers = {
            "Authorization": f"Bearer {self.freightos_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "origin": origin,
            "destination": destination,
            "weight": {
                "value": weight_kg,
                "unit": "kg",
            },
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:

            response = await client.post(
                FREIGHTOS_QUOTES_URL,
                headers=headers,
                json=payload,
            )

        response.raise_for_status()

        data = response.json()

        return self._parse_api_response(data)

    # FLEXPORT
    async def _fetch_flexport(
        self,
        origin: str,
        destination: str,
        weight_kg: float,
    ) -> List[PricingResult]:

        headers = {
            "Authorization": f"Bearer {self.flexport_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "origin": origin,
            "destination": destination,
            "weight_kg": weight_kg,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:

            response = await client.post(
                FLEXPORT_QUOTES_URL,
                headers=headers,
                json=payload,
            )

        response.raise_for_status()

        data = response.json()

        return self._parse_api_response(data)

    # RESPONSE PARSER
    def _parse_api_response(
        self,
        data: Dict[str, Any],
    ) -> List[PricingResult]:

        """
        Expected API structure

        {
            "routes":[
                {
                    "mode":"air",
                    "quotes":[
                        ...
                    ]
                }
            ]
        }

        Replace this parser if the actual API differs.
        """

        pricing_results: List[PricingResult] = []

        routes = data.get("routes", [])

        for route in routes:

            mode = route.get("mode", "").lower()

            quotes: List[PricingQuote] = []

            for item in route.get("quotes", []):

                quotes.append(

                    PricingQuote(

                        carrier=item.get(
                            "carrier",
                            "Unknown",
                        ),

                        service=item.get(
                            "service",
                            "Standard",
                        ),

                        cost_usd=float(
                            item.get("price", 0)
                        ),

                        transit_days=int(
                            item.get(
                                "transit_days",
                                self._estimate_days(mode),
                            )
                        ),

                        currency=item.get(
                            "currency",
                            "USD",
                        ),
                    )

                )

            pricing_results.append(

                PricingResult(
                    mode=mode,
                    quotes=quotes,
                )

            )

        return pricing_results
        # ---------------------------------------------------------
    # HELPERS
    # ---------------------------------------------------------

    def _estimate_days(self, mode: str) -> int:
        """
        Default ETA used when an API does not provide one.
        """

        estimates = {
            "air": 2,
            "road": 5,
            "sea": 18,
        }

        return estimates.get(mode, 7)

    # ---------------------------------------------------------

    def sort_by_price(
        self,
        pricing_results: List[PricingResult],
    ) -> List[PricingResult]:
        """
        Sort quotes within each transport mode by price.
        """

        sorted_results = []

        for result in pricing_results:

            quotes = sorted(
                result.quotes,
                key=lambda q: q.cost_usd,
            )

            sorted_results.append(
                PricingResult(
                    mode=result.mode,
                    quotes=quotes,
                )
            )

        return sorted_results

    # ---------------------------------------------------------

    def sort_by_transit(
        self,
        pricing_results: List[PricingResult],
    ) -> List[PricingResult]:
        """
        Sort quotes within each mode by ETA.
        """

        sorted_results = []

        for result in pricing_results:

            quotes = sorted(
                result.quotes,
                key=lambda q: q.transit_days,
            )

            sorted_results.append(
                PricingResult(
                    mode=result.mode,
                    quotes=quotes,
                )
            )

        return sorted_results

    # ---------------------------------------------------------

    def cheapest_quote(
        self,
        pricing: PricingResult,
    ) -> PricingQuote | None:

        if not pricing.quotes:
            return None

        return min(
            pricing.quotes,
            key=lambda q: q.cost_usd,
        )

    # ---------------------------------------------------------

    def fastest_quote(
        self,
        pricing: PricingResult,
    ) -> PricingQuote | None:

        if not pricing.quotes:
            return None

        return min(
            pricing.quotes,
            key=lambda q: q.transit_days,
        )

    # ---------------------------------------------------------

    def get_mode(
        self,
        pricing_results: List[PricingResult],
        mode: str,
    ) -> PricingResult | None:

        for pricing in pricing_results:

            if pricing.mode == mode:
                return pricing

        return None

    # ---------------------------------------------------------

    def validate(self, pricing_results: List[PricingResult]) -> None:
        """
        Basic validation before results are passed
        to the Decision Agent.
        """

        if not pricing_results:
            raise ValueError("No pricing results returned.")

        for result in pricing_results:

            if result.mode not in self.SUPPORTED_MODES:
                raise ValueError(
                    f"Unsupported mode '{result.mode}'."
                )

            if not result.quotes:
                raise ValueError(
                    f"No quotations found for mode '{result.mode}'."
                )

            for quote in result.quotes:

                if quote.cost_usd < 0:
                    raise ValueError(
                        f"Negative freight cost detected "
                        f"for carrier '{quote.carrier}'."
                    )

                if quote.transit_days <= 0:
                    raise ValueError(
                        f"Invalid transit time for "
                        f"carrier '{quote.carrier}'."
                    )


    async def run(
        self,
        origin: str,
        destination: str,
        weight_kg: float,
    ) -> List[PricingResult]:
        """
        Main entry point used by the Shipment Orchestrator.
        """

        pricing = await self.get_pricing(
            origin=origin,
            destination=destination,
            weight_kg=weight_kg,
        )

        pricing = self.sort_by_price(pricing)

        self.validate(pricing)

        logger.info(
            "Retrieved pricing for %d transport modes.",
            len(pricing),
        )

        return pricing