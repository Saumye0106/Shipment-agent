# Data models
from pydantic import BaseModel

class ShipmentQuery(BaseModel):
    origin: str
    destination: str
    weight_kg: float
    deadline_days: int
    budget_usd: float
    cargo_type: str
    raw_query: str

class PricingResult(BaseModel):
    mode: str  # "air" | "sea" | "road"
    cost_usd: float
    carrier: str

class WeatherResult(BaseModel):
    mode: str  # "low" | "medium" | "high"
    risk_level: str  # "low" | "medium" | "high"
    description: str

class CongestionResult(BaseModel):
    port_code: str
    delay_days: int
    status: str  # "clear" | "moderate" | "severe"

class CostBreakdown(BaseModel):
    freight: float  # Fuel/transport costs
    handling: float  # Labor/cargo handling fees
    insurance: float  # Insurance coverage costs

class SelectedRoute(BaseModel):
    mode: str
    carrier: str
    origin: str
    destination: str
    eta_days: int  # Estimated arrival time in days
    cost_usd: float

class ShipmentResult(BaseModel):
    selected_route: SelectedRoute
    cost_breakdown: CostBreakdown
    reasoning: str  # 2-3 sentence rationale
    risk_flags: list[str]  # Identified safety risks
    fallback: bool = False  # If no route fully satisfied constraints