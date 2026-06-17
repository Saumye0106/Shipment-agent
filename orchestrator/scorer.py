from .models import PricingResult, WeatherResult, CongestionResult, ShipmentQuery


def score_route(
    pricing: PricingResult,
    weather: WeatherResult,
    congestion: CongestionResult,
    query: ShipmentQuery
) -> float:
    """
    Score a route based on cost, time, and risk factors.

    Scoring logic:
    - Start from 100 points
    - Deduct ((cost_usd / budget_usd) - 1) * 50 if over budget
    - Hard disqualifier if > 1.3x budget (score = -999)
    - Deduct ((eta_days / deadline_days) - 1) * 40 if over deadline
    - Hard disqualifier if > 1.2x deadline (score = -999)
    - Deduct 15 pts for weather "high" risk, 7 pts for "medium"
    - Deduct delay_days * 5 for congestion
    """
    score = 100.0

    # Cost penalty
    cost_ratio = pricing.cost_usd / query.budget_usd if query.budget_usd > 0 else float('inf')
    if cost_ratio > 1.0:
        score -= (cost_ratio - 1.0) * 50

    # Hard constraint: budget exceeded by more than 30%
    if cost_ratio > 1.3:
        return -999.0

    # Time penalty (using congestion delay as ETA proxy)
    eta_days = congestion.delay_days
    time_ratio = eta_days / query.deadline_days if query.deadline_days > 0 else float('inf')
    if time_ratio > 1.0:
        score -= (time_ratio - 1.0) * 40

    # Hard constraint: deadline exceeded by more than 20%
    if time_ratio > 1.2:
        return -999.0

    # Weather risk penalty
    weather_penalty = {"low": 0, "medium": 7, "high": 15}
    score -= weather_penalty.get(weather.risk_level.lower(), 0)

    # Congestion penalty
    score -= congestion.delay_days * 5

    return score


def select_best(scores: dict[str, float]) -> str:
    """
    Select the best route mode based on scores.

    Returns the mode key with highest score.
    If all scores are negative (failed constraints), returns the least-negative score.
    """
    if not scores:
        raise ValueError("Empty scores dictionary")

    # Filter out failed routes (score = -999)
    valid_scores = {k: v for k, v in scores.items() if v > -999}

    if valid_scores:
        # Return the highest scoring valid route
        return max(valid_scores.keys(), key=lambda k: valid_scores[k])
    else:
        # Fallback: return the least-negative score (closest to satisfying constraints)
        return min(scores.keys(), key=lambda k: scores[k])