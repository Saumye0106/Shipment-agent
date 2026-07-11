
import asyncio
import hashlib
import random
from typing import Optional
import os

from .models import PricingResult, PricingQuote, WeatherResult, CongestionResult


class ToolError(Exception):
    """Custom exception for tool failures."""
    pass


async def _call_with_retry(tool_func, max_retries: int = 3, **kwargs):
    """Execute a tool call with exponential backoff retry logic."""
    last_error = None
    for attempt in range(max_retries):
        try:
            return await tool_func(**kwargs)
        except Exception as e:
            last_error = e
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
    raise ToolError(f"Tool failed after {max_retries} retries: {last_error}")


def _deterministic_random(seed: int, *values: str) -> str:
    """Select a deterministic value based on seed."""
    rng = random.Random(seed)
    return rng.choice(values)


def _stable_seed(*values: str) -> int:
    payload = "|".join(values).encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    return int(digest[:8], 16)


# Pricing tool
async def pricing_tool(
    origin: str,
    destination: str,
    mode: str,
    weight_kg: float,
    mock: bool = True
) -> PricingResult:
    """
    Get pricing information for a shipment.

    Returns PricingResult with cost and carrier info.
    """
    if not mock:
        # Real implementation would call external API
        raise NotImplementedError("Real pricing API not implemented")

    try:
        # Create deterministic seed from inputs
        seed = _stable_seed(origin, destination, mode, str(weight_kg))

        # Base costs per mode (air is fastest/expensive, sea is slowest/cheap, road is mid)
        base_cost_per_kg = {"air": 3.5, "sea": 1.2, "road": 2.2}
        base_cost = base_cost_per_kg.get(mode, 2.5)

        # Add some variation
        rng = random.Random(seed)
        variation = rng.uniform(0.95, 1.05)
        cost_usd = base_cost * weight_kg * variation

        # Select carrier
        carriers = {
            "air": ["SkyExpress", "AirFast", "FlyGlobal"],
            "sea": ["OceanLine", "SeaCargo", "MaritimePro"],
            "road": ["TruckRight", "RoadWay", "HighwayLogistics"]
        }
        carrier = _deterministic_random(seed, *carriers.get(mode, ["GenericCarrier"]))

        return PricingResult(
            mode=mode,
            quotes=[
                PricingQuote(
                    carrier=carrier,
                    service="Standard",
                    cost_usd=round(cost_usd, 2),
                    transit_days=0,
                )
            ],
        )
    except Exception as e:
        raise ToolError(f"Pricing tool failed: {e}")


# Weather tool
async def weather_tool(
    origin: str,
    destination: str,
    mode: str,
    mock: bool = True
) -> WeatherResult:
    """
    Get weather risk assessment for a shipment route.

    Returns WeatherResult with risk level and description.
    """
    if not mock:
        raise NotImplementedError("Real weather API not implemented")

    try:
        seed = _stable_seed(origin, destination, mode, "weather")
        rng = random.Random(seed)

        # Weighted risk selection (more likely to be low risk)
        risk = rng.choices(
            ["low", "medium", "high"],
            weights=[60, 25, 15],
            k=1
        )[0]

        descriptions = {
            "low": f"Clear skies expected for {origin} to {destination}",
            "medium": f"Moderate weather conditions may cause minor delays",
            "high": f"Severe weather warning for {mode} transport"
        }

        return WeatherResult(
            mode=mode,
            risk_level=risk,
            description=descriptions[risk]
        )
    except Exception as e:
        raise ToolError(f"Weather tool failed: {e}")


# Congestion tool
async def congestion_tool(
    origin: str,
    destination: str,
    mode: str,
    mock: bool = True
) -> CongestionResult:
    """
    Get congestion/delay information for a route.

    Returns CongestionResult with delay days and status.
    """
    if not mock:
        raise NotImplementedError("Real congestion API not implemented")

    try:
        seed = _stable_seed(origin, destination, mode, "congestion")
        rng = random.Random(seed)

        # Mode-specific base delays
        base_delays = {"air": 0, "sea": 3, "road": 1}
        delay_days = base_delays.get(mode, 1) + rng.randint(0, 2)

        status = "clear" if delay_days == 0 else "moderate" if delay_days <= 2 else "severe"
        port_code = f"PORT-{mode[:1].upper()}{seed % 100}"

        return CongestionResult(
            mode=mode,
            port_name=f"{destination} Port",
            port_code=port_code,
            delay_days=delay_days,
            status=status,
        )
    except Exception as e:
        raise ToolError(f"Congestion tool failed: {e}")