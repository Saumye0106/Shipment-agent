# Data models
from pydantic import BaseModel


class TraceStep(BaseModel):
    step: int
    thought: str
    action: str
    observation: str

class ShipmentQuery(BaseModel):
    origin: str
    destination: str
    weight_kg: float
    deadline_days: int
    budget_usd: float
    cargo_type: str
    raw_query: str

# class PricingResult(BaseModel):
#     mode: str  # "air" | "sea" | "road"
#     cost_usd: float
#     carrier: str

# added service and currency 
class PricingQuote(BaseModel):
    carrier: str
    service: str
    cost_usd: float
    transit_days: int
    currency: str = "USD"

class PricingResult(BaseModel):
    mode: str
    quotes: list[PricingQuote]

class WeatherResult(BaseModel):
    mode: str  # "low" | "medium" | "high"
    risk_level: str  # "low" | "medium" | "high"
    description: str

# added the port name so the UI can display it
class CongestionResult(BaseModel):
    mode: str
    port_name: str
    port_code: str
    delay_days: int
    status: str  # "clear" | "moderate" | "severe"

class CostBreakdown(BaseModel):
    freight: float  # Fuel/transport costs
    handling: float  # Labor/cargo handling fees
    insurance: float  # Insurance coverage costs

# added the weather risk and congestion delay so the decision agent can reason better
class SelectedRoute(BaseModel):
    mode: str
    carrier: str
    origin: str
    destination: str
    eta_days: int  # Estimated arrival time in days
    cost_usd: float
    service:str
    weather_risk:str
    congestion_delay:int
    
class ShipmentResult(BaseModel):
    selected_route: SelectedRoute
    cost_breakdown: CostBreakdown
    reasoning: str  # 2-3 sentence rationale
    risk_flags: list[str]  # Identified safety risks
    agent_trace: list[TraceStep]  # ReAct-style trace
    fallback: bool = False  # If no route fully satisfied constraints