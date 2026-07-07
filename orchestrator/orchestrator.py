from fastapi import FastAPI, HTTPException

from agents.congestion import CongestionAgent
from agents.decision import DecisionAgent
from agents.pricing import PricingAgent
from agents.weather import WeatherAgent
from orchestrator.models import ShipmentQuery, ShipmentResult


class ShipmentOrchestratorAgent:
    def __init__(self):
        self.pricing_agent = PricingAgent()
        self.weather_agent = WeatherAgent()
        self.congestion_agent = CongestionAgent()
        self.decision_agent = DecisionAgent()

    async def run(self, query: ShipmentQuery) -> ShipmentResult:
        pricing = await self.pricing_agent.run(
            origin=query.origin,
            destination=query.destination,
            weight_kg=query.weight_kg,
        )

        weather = await self.weather_agent.run(
            origin=query.origin,
            destination=query.destination,
        )

        congestion = await self.congestion_agent.run(
            origin=query.origin,
            destination=query.destination,
        )

        return await self.decision_agent.run(
            query=query,
            pricing=pricing,
            weather=weather,
            congestion=congestion,
        )


app = FastAPI(title="Shipment Orchestrator Compatibility API", version="1.0.0")

orchestrator_agent = ShipmentOrchestratorAgent()


@app.post("/orchestrate", response_model=ShipmentResult)
async def orchestrate(query: ShipmentQuery):
    try:
        return await orchestrator_agent.run(query)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Shipment orchestration failed: {exc}")


@app.get("/health")
async def health():
    return {"status": "ok"}
