import type { ShipmentResult } from '../types/shipment';

// ============================================================
// MOCK SHIPMENT RESULT — Dubai → Rotterdam Sea Route
// Mirrors the exact ShipmentResult Pydantic schema
// ============================================================

export const MOCK_RESULT: ShipmentResult = {
  selected_route: {
    mode: 'sea',
    carrier: 'Maersk Line',
    origin: 'Dubai (AEJEA)',
    destination: 'Rotterdam (NLRTM)',
    eta_days: 14,
    cost_usd: 3650.00,
  },
  cost_breakdown: {
    freight: 3100.00,
    handling: 350.00,
    insurance: 200.00,
  },
  reasoning:
    'Sea route via Suez Canal (Maersk Line) meets the 14-day SLA at $3,650 — $350 under the $4,000 budget. ' +
    'Air freight was evaluated at $8,200 (exceeds budget by 105%). Road transport is not feasible for this ' +
    'origin-destination pair across open water. Weather risk over the Arabian Sea is moderate but does not ' +
    'violate the acceptable threshold. Port congestion at Jebel Ali is estimated at +1 day, absorbed within SLA.',
  risk_flags: [
    'Moderate weather risk over Arabian Sea (risk_level: medium)',
    'Port congestion at Jebel Ali — estimated +1 day delay',
    'Suez Canal transit — scheduling window required',
  ],
  agent_trace: [
    {
      step: 1,
      thought:
        'I need to evaluate all three transport modes for Dubai → Rotterdam, 500kg, budget $4,000, deadline 14 days. ' +
        'Let me start by querying the pricing tool for each mode.',
      action: 'pricing_tool',
      observation:
        'Results: air=$8,200 USD | sea=$3,650 USD | road=N/A (non-contiguous route). ' +
        'Sea is the only option within budget.',
    },
    {
      step: 2,
      thought:
        'Sea route at $3,650 is within budget. Now I need to check weather conditions along the sea route ' +
        'waypoints: Arabian Sea, Gulf of Aden, Red Sea, Suez Canal, Mediterranean.',
      action: 'weather_tool',
      observation:
        'Waypoint risk assessment: Arabian Sea=medium, Gulf of Aden=low, Red Sea=low, ' +
        'Mediterranean=low. Overall route risk_level: medium. Does not breach high-risk threshold.',
    },
    {
      step: 3,
      thought:
        'Weather is acceptable. Let me check port congestion at Jebel Ali (origin port, code AEJEA) ' +
        'and Rotterdam (NLRTM) to confirm delay estimates.',
      action: 'congestion_tool',
      observation:
        'AEJEA (Jebel Ali): delay_days=1 (moderate congestion). ' +
        'NLRTM (Rotterdam): delay_days=0 (normal operations). ' +
        'Total estimated transit: 14 days including congestion buffer.',
    },
    {
      step: 4,
      thought:
        'All constraints checked: cost=$3,650 < $4,000 budget ✓, ETA=14 days ≤ 14-day deadline ✓, ' +
        'weather risk=medium (acceptable) ✓. Sea via Maersk is the optimal and only feasible route. ' +
        'Generating structured output with reasoning.',
      action: 'decision_engine',
      observation:
        'Selected: sea | Maersk Line | Dubai → Rotterdam | ETA=14d | $3,650. ' +
        'Scoring: cost_efficiency=0.91, sla_margin=0.0, risk_penalty=-0.1. Final score=0.81.',
    },
  ],
};

// Additional mock for an air route scenario
export const MOCK_RESULT_AIR: ShipmentResult = {
  selected_route: {
    mode: 'air',
    carrier: 'Emirates SkyCargo',
    origin: 'Dubai (DXB)',
    destination: 'Amsterdam (AMS)',
    eta_days: 2,
    cost_usd: 7800.00,
  },
  cost_breakdown: {
    freight: 6800.00,
    handling: 700.00,
    insurance: 300.00,
  },
  reasoning:
    'Air freight via Emirates SkyCargo is the only route meeting the 2-day SLA. ' +
    'Sea transit (14 days) and road (N/A) do not satisfy the urgent deadline. ' +
    'Budget override flag raised — cost exceeds $4,000 but is closest feasible option.',
  risk_flags: [
    'Budget exceeded: $7,800 vs $4,000 limit — nearest feasible option returned',
    'Low weather risk on DXB → AMS air corridor',
  ],
  agent_trace: [
    {
      step: 1,
      thought: 'Urgent 2-day deadline. Querying pricing for all modes.',
      action: 'pricing_tool',
      observation: 'air=$7,800 | sea=$3,650 (14 days, fails SLA) | road=N/A',
    },
    {
      step: 2,
      thought: 'Only air meets SLA. Checking weather on air corridor.',
      action: 'weather_tool',
      observation: 'DXB → AMS air corridor: risk_level=low. No disruption expected.',
    },
    {
      step: 3,
      thought: 'Air exceeds budget but is only feasible option. Flagging constraint violation.',
      action: 'decision_engine',
      observation: 'Selected air with budget-exceeded flag. Nearest-miss result returned.',
    },
  ],
};
