# orchestrator.py
# Example usage:
#   curl -X POST http://localhost:8002/orchestrate \
#        -H "Content-Type: application/json" \
#        -d '{"origin":"NYC","destination":"London","weight_kg":500,"deadline_days":7,"budget_usd":8000,"cargo_type":"electronics","raw_query":"Ship 500kg of electronics from NYC to London within a week"}'
#   curl http://localhost:8002/health

"""Intelligent Shipment Orchestrator

This module implements a FastAPI service that receives a ``ShipmentQuery`` and runs a
ReAct‑style reasoning loop for three transport modes (air, sea, road).  For each
mode the service:

1. Generates a *thought* using NVIDIA NIM (LLAMA‑3.1‑70B‑INSTRUCT).
2. Calls the three mock tools – ``pricing_tool``, ``weather_tool`` and
   ``congestion_tool`` – in that order.
3. Records the observation and builds a ``TraceStep``.

After all modes are evaluated the ``score_route`` function assigns a numeric score
to each mode, the best mode is selected, a final reasoning string is generated
with NIM, and a ``ShipmentResult`` is returned.

All I/O is async and the service runs on port 8002.
"""

import os
import asyncio
from typing import List, Dict

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import AsyncOpenAI

from .models import (
    ShipmentQuery,
    PricingResult,
    WeatherResult,
    CongestionResult,
    TraceStep,
    ShipmentResult,
    SelectedRoute,
    CostBreakdown,
)
from .tools import pricing_tool, weather_tool, congestion_tool, ToolError
from .scorer import score_route, select_best

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI()

# ---------------------------------------------------------------------------
# NIM client – LLM used for thought generation and final reasoning
# ---------------------------------------------------------------------------
nim_client = AsyncOpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
)

# ---------------------------------------------------------------------------
# Helper – generate a single‑sentence thought via NIM
# ---------------------------------------------------------------------------
async def generate_thought(state: dict) -> str:
    """Ask NIM to produce a one‑sentence thought.

    The system prompt forces the model to start the sentence with "I should...".
    """
    try:
        response = await nim_client.chat.completions.create(
            model="meta/llama-3.1-70b-instruct",
            messages=[
                {"role": "system", "content": "You are a logistics AI reasoning about which shipment tool to call next. Return only a single sentence starting with 'I should...'"},
                {"role": "user", "content": f"Current state: {state}"},
            ],
            temperature=0.0,
        )
        thought = response.choices[0].message.content.strip()
        return thought
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Thought generation failed: {e}")

# ---------------------------------------------------------------------------
# Core ReAct loop for a single mode
# ---------------------------------------------------------------------------
async def evaluate_mode(mode: str, query: ShipmentQuery) -> Dict:
    trace: List[TraceStep] = []
    state = {"mode": mode, "query": query.dict()}

    # 1. Thought
    thought = await generate_thought(state)
    step = 1
    # 2‑4. Tools – pricing → weather → congestion
    # Helper to record each step
    async def record(action_name: str, coro):
        nonlocal step
        try:
            result = await coro
            observation = str(result)
        except ToolError as te:
            observation = f"ToolError: {te}"
        except Exception as ex:
            observation = f"Unexpected error: {ex}"
        trace.append(TraceStep(step=step, thought=thought if step == 1 else "", action=action_name, observation=observation))
        step += 1
        return result

    # Pricing
    pricing = await record("pricing_tool", pricing_tool(
        origin=query.origin,
        destination=query.destination,
        mode=mode,
        weight_kg=query.weight_kg,
        mock=True,
    ))
    # Weather
    weather = await record("weather_tool", weather_tool(
        origin=query.origin,
        destination=query.destination,
        mode=mode,
        mock=True,
    ))
    # Congestion
    congestion = await record("congestion_tool", congestion_tool(
        origin=query.origin,
        destination=query.destination,
        mode=mode,
        mock=True,
    ))

    return {"mode": mode, "pricing": pricing, "weather": weather, "congestion": congestion, "trace": trace}

# ---------------------------------------------------------------------------
# Endpoint implementation
# ---------------------------------------------------------------------------
@app.post("/orchestrate", response_model=ShipmentResult)
async def orchestrate(query: ShipmentQuery):
    # Run the three modes concurrently – each returns its own trace
    modes = ["air", "sea", "road"]
    results = await asyncio.gather(*(evaluate_mode(m, query) for m in modes))

    # Build score dict
    scores: Dict[str, float] = {}
    route_data: Dict[str, dict] = {}
    for res in results:
        mode = res["mode"]
        pricing: PricingResult = res["pricing"]
        weather: WeatherResult = res["weather"]
        congestion: CongestionResult = res["congestion"]
        score = score_route(pricing, weather, congestion, query)
        scores[mode] = score
        route_data[mode] = {
            "pricing": pricing,
            "weather": weather,
            "congestion": congestion,
        }

    # Choose best mode
    best_mode = select_best(scores)
    best = route_data[best_mode]
    pricing: PricingResult = best["pricing"]
    congestion: CongestionResult = best["congestion"]

    # Build SelectedRoute
    selected = SelectedRoute(
        mode=best_mode,
        carrier=pricing.carrier,
        origin=query.origin,
        destination=query.destination,
        eta_days=congestion.delay_days,
        cost_usd=pricing.cost_usd,
    )

    # Simple cost breakdown – mock values based on pricing
    cost_breakdown = CostBreakdown(
        freight=pricing.cost_usd * 0.7,
        handling=pricing.cost_usd * 0.2,
        insurance=pricing.cost_usd * 0.1,
    )

    # Final reasoning LLM call
    reasoning_prompt = (
        f"Given the shipment query {query.dict()} and the evaluated routes, explain in 2-3 sentences why the selected route ({best_mode}) was chosen over the others."
    )
    try:
        resp = await nim_client.chat.completions.create(
            model="meta/llama-3.1-70b-instruct",
            messages=[
                {"role": "system", "content": "You are a logistics AI summarizing the decision. Produce a short, plain‑English paragraph."},
                {"role": "user", "content": reasoning_prompt},
            ],
            temperature=0.0,
        )
        reasoning = resp.choices[0].message.content.strip()
    except Exception as e:
        reasoning = f"Reasoning generation failed: {e}"

    # Aggregate all traces
    all_trace: List[TraceStep] = []
    for res in results:
        all_trace.extend(res["trace"])

    # Determine fallback flag – true if selected score is -999
    fallback = scores[best_mode] <= -999

    return ShipmentResult(
        selected_route=selected,
        cost_breakdown=cost_breakdown,
        reasoning=reasoning,
        risk_flags=[],  # could be filled with any tool failures
        agent_trace=all_trace,
        fallback=fallback,
    )

@app.get("/health")
async def health():
    return {"status": "ok"}
