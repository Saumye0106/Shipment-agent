"""
congestion_tool.py — Port congestion integration (MarineTraffic API / mock).

Returns estimated delay days for a given port UNLOCODE.
Set MOCK_CONGESTION=true to demo without a live MarineTraffic key.

Common port codes:
    AEJEA = Dubai (Jebel Ali)
    NLRTM = Rotterdam
    CNSHA = Shanghai
    GBFXT = Felixstowe (UK)
    USLAX = Los Angeles
    SGSIN = Singapore
"""

import os
import httpx

MARINETRAFFIC_KEY = os.getenv("MARINETRAFFIC_API_KEY", "")
MARINETRAFFIC_URL = os.getenv("MARINETRAFFIC_BASE_URL", "https://services.marinetraffic.com/api")
USE_MOCK = os.getenv("MOCK_CONGESTION", "true").lower() == "true" or not MARINETRAFFIC_KEY

# ── Mock congestion data ───────────────────────────────────────────────────────
MOCK_CONGESTION: dict[str, dict] = {
    "AEJEA": {"delay_days": 0, "status": "normal",   "note": "Jebel Ali operating normally"},
    "NLRTM": {"delay_days": 1, "status": "moderate", "note": "Rotterdam: mild congestion at ECT Delta terminal"},
    "CNSHA": {"delay_days": 2, "status": "high",     "note": "Shanghai port: 2-day berthing queue"},
    "GBFXT": {"delay_days": 1, "status": "moderate", "note": "Felixstowe: HGV driver shortage causing delays"},
    "USLAX": {"delay_days": 3, "status": "high",     "note": "LA/LB: anchorage backlog, avg 3-day wait"},
    "SGSIN": {"delay_days": 0, "status": "normal",   "note": "Singapore PSA: clear, 24hr turnaround"},
    "DEFAULT": {"delay_days": 0, "status": "normal", "note": "No congestion data available; assuming normal"},
}


def _mock_congestion(port_code: str) -> dict:
    data = MOCK_CONGESTION.get(port_code.upper(), MOCK_CONGESTION["DEFAULT"])
    return {"port_code": port_code.upper(), **data}


def _live_congestion(port_code: str) -> dict:
    with httpx.Client(timeout=10) as client:
        r = client.get(
            f"{MARINETRAFFIC_URL}/portcalls/{MARINETRAFFIC_KEY}/port_target_id:{port_code}/protocol:json"
        )
        r.raise_for_status()
        raw = r.json()
        # Parse MarineTraffic response — adapt to their actual schema
        delay = raw.get("expected_delay_days", 0)
        return {"port_code": port_code, "delay_days": delay, "status": "live", "note": str(raw)}


def congestion_tool(port_code: str) -> dict:
    """
    LangChain-compatible synchronous tool.
    Returns: { port_code, delay_days, status, note }
    """
    if USE_MOCK:
        return _mock_congestion(port_code)
    return _live_congestion(port_code)
