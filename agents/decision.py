import json
import importlib
import logging

from dataclasses import dataclass
from typing import List, Optional

from config import CLAUDE_KEY, OPENAI_KEY

try:
    anthropic_module = importlib.import_module("anthropic")
except ImportError:
    anthropic_module = None

from orchestrator.models import (
    PricingResult,
    PricingQuote,
    WeatherResult,
    CongestionResult,
    ShipmentQuery,
)

logger = logging.getLogger(__name__)


# ============================================================
# Route Candidate
@dataclass
class RouteCandidate:
    """
    Represents one possible shipment option.

    One candidate = One carrier/service for one transport mode.
    """

    mode: str

    quote: PricingQuote

    weather: WeatherResult

    congestion: CongestionResult

    score: float = 0.0


# ============================================================
# Candidate Builder
class CandidateBuilder:

    def build(
        self,
        pricing: List[PricingResult],
        weather: List[WeatherResult],
        congestion: List[CongestionResult],
    ) -> List[RouteCandidate]:

        weather_map = {
            w.mode: w
            for w in weather
        }

        congestion_map = {
            c.mode: c
            for c in congestion
        }

        candidates: List[RouteCandidate] = []

        for pricing_result in pricing:

            mode = pricing_result.mode

            if mode not in weather_map:
                continue

            if mode not in congestion_map:
                continue

            for quote in pricing_result.quotes:

                candidates.append(

                    RouteCandidate(
                        mode=mode,
                        quote=quote,
                        weather=weather_map[mode],
                        congestion=congestion_map[mode],
                    )

                )

        return candidates


# ============================================================
# Scoring Engine
class ScoringEngine:

    COST_WEIGHT = 0.40
    ETA_WEIGHT = 0.30
    WEATHER_WEIGHT = 0.15
    CONGESTION_WEIGHT = 0.15

    WEATHER_SCORE = {
        "low": 100,
        "medium": 70,
        "high": 30,
    }

    CONGESTION_SCORE = {
        "clear": 100,
        "moderate": 70,
        "severe": 30,
    }

    def score(
        self,
        candidates: List[RouteCandidate],
        query: ShipmentQuery,
    ) -> List[RouteCandidate]:

        if not candidates:
            return []

        max_cost = max(
            c.quote.cost_usd
            for c in candidates
        )

        min_cost = min(
            c.quote.cost_usd
            for c in candidates
        )

        max_eta = max(
            c.quote.transit_days
            for c in candidates
        )

        min_eta = min(
            c.quote.transit_days
            for c in candidates
        )

        cost_range = max(max_cost - min_cost, 1)
        eta_range = max(max_eta - min_eta, 1)

        for candidate in candidates:

            # Budget Constraint
            if (
                query.budget_usd is not None
                and candidate.quote.cost_usd > query.budget_usd
            ):
                candidate.score = -1
                continue

            # Deadline Constraint
            if (
                query.deadline_days is not None
                and candidate.quote.transit_days >
                query.deadline_days
            ):
                candidate.score = -1
                continue

            # Cost Score
            cost_score = (
                (max_cost - candidate.quote.cost_usd)
                / cost_range
            ) * 100

            # ETA Score
            eta_score = (
                (max_eta - candidate.quote.transit_days)
                / eta_range
            ) * 100

            # Weather Score
            weather_score = self.WEATHER_SCORE[
                candidate.weather.risk_level
            ]

            # Congestion Score
            congestion_score = self.CONGESTION_SCORE[
                candidate.congestion.status
            ]

            # Final Weighted Score
            candidate.score = round(

                cost_score * self.COST_WEIGHT +

                eta_score * self.ETA_WEIGHT +

                weather_score * self.WEATHER_WEIGHT +

                congestion_score * self.CONGESTION_WEIGHT,

                2,

            )

        return sorted(
            candidates,
            key=lambda c: c.score,
            reverse=True,
        )
    
from orchestrator.models import (
    CostBreakdown,
    SelectedRoute,
    TraceStep,
)


# ============================================================
# Route Selector
class RouteSelector:

    def select(
        self,
        candidates: List[RouteCandidate],
    ) -> tuple[Optional[RouteCandidate], bool]:

        valid = [
            c
            for c in candidates
            if c.score >= 0
        ]

        if valid:
            return valid[0], False

        if candidates:
            return max(
                candidates,
                key=lambda x: x.score,
            ), True

        return None, True


# ============================================================
# Cost Calculator
class CostCalculator:

    def calculate(
        self,
        freight_cost: float,
    ) -> CostBreakdown:

        handling = round(
            freight_cost * 0.08,
            2,
        )

        insurance = round(
            freight_cost * 0.05,
            2,
        )

        return CostBreakdown(
            freight=round(freight_cost, 2),
            handling=handling,
            insurance=insurance,
        )


# ============================================================
# Risk Analyzer
class RiskAnalyzer:

    def analyze(
        self,
        candidate: RouteCandidate,
    ) -> List[str]:

        risks: List[str] = []

        if candidate.weather.risk_level == "high":
            risks.append(
                "High weather risk."
            )

        elif candidate.weather.risk_level == "medium":
            risks.append(
                "Moderate weather risk."
            )

        if candidate.congestion.status == "severe":
            risks.append(
                f"Severe congestion at {candidate.congestion.port_name}."
            )

        elif candidate.congestion.status == "moderate":
            risks.append(
                f"Moderate congestion at {candidate.congestion.port_name}."
            )

        if not risks:
            risks.append(
                "No significant operational risks."
            )

        return risks


# ============================================================
# Trace Builder
class TraceBuilder:

    def build(
        self,
        candidate: RouteCandidate,
    ) -> List[TraceStep]:

        return [

            TraceStep(
                step=1,
                thought="Collected pricing quotations.",
                action="PricingAgent",
                observation=(
                    f"{candidate.quote.carrier} "
                    f"{candidate.quote.service}"
                ),
            ),

            TraceStep(
                step=2,
                thought="Checked weather conditions.",
                action="WeatherAgent",
                observation=(
                    candidate.weather.risk_level
                ),
            ),

            TraceStep(
                step=3,
                thought="Checked congestion.",
                action="CongestionAgent",
                observation=(
                    candidate.congestion.status
                ),
            ),

            TraceStep(
                step=4,
                thought="Calculated weighted score.",
                action="ScoringEngine",
                observation=(
                    f"{candidate.score}"
                ),
            ),

        ]

from orchestrator.models import (
    ShipmentResult,
)

# ============================================================
# Claude Reasoning
class ClaudeReasoningAgent:

    def __init__(self):

        api_key = CLAUDE_KEY or OPENAI_KEY

        if anthropic_module is None or not api_key:
            self.client = None
        else:
            self.client = anthropic_module.AsyncAnthropic(
                api_key=api_key,
            )

        self.model = "claude-sonnet-4-20250514"

    async def generate(
        self,
        candidate: RouteCandidate,
        query: ShipmentQuery,
    ) -> str:

        if self.client is None:
            raise RuntimeError("Anthropic client is unavailable")

        prompt = f"""
You are a logistics decision explanation assistant.

You MUST explain ONLY using the supplied facts.

Do NOT invent information.
Do NOT mention assumptions.
Do NOT recommend another route.

Return ONLY two or three concise sentences.

Shipment Request

Origin:
{query.origin}

Destination:
{query.destination}

Cargo:
{query.cargo_type}

Budget:
{query.budget_usd}

Deadline:
{query.deadline_days} days

Selected Route

Mode:
{candidate.mode}

Carrier:
{candidate.quote.carrier}

Service:
{candidate.quote.service}

Cost:
{candidate.quote.cost_usd}

ETA:
{candidate.quote.transit_days}

Weather Risk:
{candidate.weather.risk_level}

Port Delay:
{candidate.congestion.delay_days} days

Congestion:
{candidate.congestion.status}
"""
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=200,
            temperature=0,
            system="You are a logistics assistant.",
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        )
        return response.content[0].text.strip()


# ============================================================
# Decision Agent
class DecisionAgent:

    def __init__(self):

        self.builder = CandidateBuilder()
        self.scorer = ScoringEngine()
        self.selector = RouteSelector()
        self.cost_calculator = CostCalculator()
        self.risk_analyzer = RiskAnalyzer()
        self.trace_builder = TraceBuilder()
        self.reasoning = ClaudeReasoningAgent()

# ============================================================
# Decision Agent
    async def run(
        self,
        query: ShipmentQuery,
        pricing: List[PricingResult],
        weather: List[WeatherResult],
        congestion: List[CongestionResult],
    ) -> ShipmentResult:

        logger.info(
            "Starting shipment decision workflow."
        )

        # --------------------------------------------
        # Build Candidates
        # --------------------------------------------

        candidates = self.builder.build(
            pricing=pricing,
            weather=weather,
            congestion=congestion,
        )

        if not candidates:
            raise ValueError(
                "No route candidates were generated."
            )

        # Score Candidates
        ranked_candidates = self.scorer.score(
            candidates,
            query,
        )

        # Select Best Candidate
        selected_candidate, fallback = self.selector.select(
            ranked_candidates
        )

        if selected_candidate is None:
            raise ValueError(
                "Unable to select a shipment route."
            )

        logger.info(
            "Selected %s | %s | Score %.2f",
            selected_candidate.mode,
            selected_candidate.quote.carrier,
            selected_candidate.score,
        )

        # --------------------------------------------
        # Calculate Cost Breakdown
        cost_breakdown = self.cost_calculator.calculate(
            selected_candidate.quote.cost_usd
        )

        # --------------------------------------------
        # Analyze Risks
        risk_flags = self.risk_analyzer.analyze(
            selected_candidate
        )

        # --------------------------------------------
        # Build Agent Trace
        trace = self.trace_builder.build(
            selected_candidate
        )

        # --------------------------------------------
        # Generate Reasoning
        try:

            reasoning = await self.reasoning.generate(
                selected_candidate,
                query,
            )

        except Exception as exc:

            logger.exception(exc)

            reasoning = (
                "The selected shipment provides the best "
                "overall balance between transport cost, "
                "delivery time, weather conditions and "
                "operational congestion."
            )

        # --------------------------------------------
        # Build Selected Route
        selected_route = SelectedRoute(
            mode=selected_candidate.mode,
            carrier=selected_candidate.quote.carrier,
            service=selected_candidate.quote.service,
            origin=query.origin,
            destination=query.destination,
            eta_days=selected_candidate.quote.transit_days,
            cost_usd=selected_candidate.quote.cost_usd,
            weather_risk=selected_candidate.weather.risk_level,
            congestion_delay=selected_candidate.congestion.delay_days,
        )
        # -----------------------------------------------------
        # Return Shipment Result
        shipment_result = ShipmentResult(
            selected_route=selected_route,
            cost_breakdown=cost_breakdown,
            reasoning=reasoning,
            risk_flags=risk_flags,
            agent_trace=trace,
            fallback=fallback,

        )
        logger.info(
            "Shipment decision completed successfully."
        )
        return shipment_result