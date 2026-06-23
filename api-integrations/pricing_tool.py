"""
pricing_tool.py — Freight pricing integration (Freightos API / mock).

Returns USD cost estimates for air, sea, and road shipments.
Set MOCK_PRICING=true to demo without a live Freightos key.
"""

import os
import httpx
from typing import Literal

TransportMode = Literal["air", "sea", "road"]

FREIGHTOS_KEY  = os.getenv("FREIGHTOS_API_KEY", "")
FREIGHTOS_URL  = os.getenv("FREIGHTOS_BASE_URL", "https://api.freightos.com/api/v1")
USE_MOCK       = os.getenv("MOCK_PRICING", "true").lower() == "true" or not FREIGHTOS_KEY

# ── Mock pricing model ─────────────────────────────────────────────────────────
# Base rates (USD per kg) — approximate market rates
BASE_RATES: dict[TransportMode, float] = {
    "air":  5.50,   # ~$5.50/kg for air
    "sea":  0.80,   # ~$0.80/kg for sea (FCL equivalent)
    "road": 1.20,   # ~$1.20/kg for road
}
# Fixed handling + fuel surcharges per mode
FIXED_FEES: dict[TransportMode, float] = {
    "air":  450,
    "sea":  380,
    "road": 200,
}

def _mock_price(origin: str, destination: str, mode: TransportMode, weight_kg: float) -> dict:
    """Realistic mock freight pricing based on weight and mode."""
    base = BASE_RATES[mode] * weight_kg + FIXED_FEES[mode]

    # Distance multiplier heuristic
    cross_continental = any(
        pair in f"{origin.lower()}{destination.lower()}"
        for pair in ["dubairotterdam", "shanghaiNewYork", "mumbaLondon", "beijinglos"]
    )
    multiplier = 1.3 if cross_continental else 1.0

    freight = round(base * multiplier, 2)
    handling = round(freight * 0.11, 2)
    insurance = round(freight * 0.06, 2)

    return {
        "mode": mode,
        "origin": origin,
        "destination": destination,
        "weight_kg": weight_kg,
        "freight_usd": freight,
        "handling_usd": handling,
        "insurance_usd": insurance,
        "total_usd": round(freight + handling + insurance, 2),
        "carrier": _mock_carrier(mode),
        "transit_days": _mock_transit(mode, cross_continental),
    }

def _mock_carrier(mode: TransportMode) -> str:
    return {"air": "Emirates SkyCargo", "sea": "Maersk Line", "road": "DHL Freight"}[mode]

def _mock_transit(mode: TransportMode, long_haul: bool) -> int:
    base = {"air": 2, "sea": 14, "road": 7}[mode]
    return base + (2 if long_haul else 0)


def _live_price(origin: str, destination: str, mode: TransportMode, weight_kg: float) -> dict:
    """Call Freightos API (requires a valid API key)."""
    with httpx.Client(timeout=15) as client:
        r = client.post(
            f"{FREIGHTOS_URL}/quotes",
            headers={"Authorization": f"Bearer {FREIGHTOS_KEY}"},
            json={
                "origin": {"city": origin},
                "destination": {"city": destination},
                "cargo": {"weight": {"value": weight_kg, "unit": "kg"}},
                "mode": mode,
            },
        )
        r.raise_for_status()
        return r.json()


def pricing_tool(origin: str, destination: str, mode: TransportMode, weight_kg: float) -> dict:
    """
    LangChain-compatible synchronous tool.
    Returns: { mode, freight_usd, handling_usd, insurance_usd, total_usd, carrier, transit_days }
    """
    if USE_MOCK:
        return _mock_price(origin, destination, mode, weight_kg)
    return _live_price(origin, destination, mode, weight_kg)
