// ============================================================
// SHIPMENT ORCHESTRATION AGENT — TYPE DEFINITIONS
// ============================================================

export type RouteMode = 'air' | 'sea' | 'road';

export interface ShipmentQuery {
  raw_query: string;
}

export interface RouteOption {
  mode: RouteMode;
  carrier: string;
  origin: string;
  destination: string;
  eta_days: number;
  cost_usd: number;
}

export interface CostBreakdown {
  freight: number;
  handling: number;
  insurance: number;
}

export interface TraceStep {
  step: number;
  thought: string;
  action: string;
  observation: string;
}

export interface ShipmentResult {
  selected_route: RouteOption;
  cost_breakdown: CostBreakdown;
  reasoning: string;
  risk_flags: string[];
  agent_trace: TraceStep[];
}

export interface ShipmentState {
  query: string;
  result: ShipmentResult | null;
  isLoading: boolean;
  error: string | null;
}
