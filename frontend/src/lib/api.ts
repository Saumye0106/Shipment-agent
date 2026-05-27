import axios from 'axios';
import type { ShipmentResult } from '../types/shipment';
import { MOCK_RESULT } from './mock';

// ============================================================
// API CLIENT — POST /ship
// Toggle mock mode via VITE_USE_MOCK=true in .env
// ============================================================

const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true' || true; // default mock on
const MOCK_DELAY_MS = 3500; // simulate agent processing time

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  headers: { 'Content-Type': 'application/json' },
  timeout: 60000,
});

// Simulated processing steps for the loading screen
export const PROCESSING_STEPS = [
  'Parsing natural language query...',
  'Extracting origin, destination, weight constraints...',
  'Querying pricing tool for all 3 route modes...',
  'Checking weather risk along waypoints...',
  'Checking port congestion at origin and destination...',
  'Scoring routes against SLA and budget constraints...',
  'Generating decision and reasoning...',
];

export async function postShipment(query: string): Promise<ShipmentResult> {
  if (USE_MOCK) {
    // Simulate realistic agent processing delay
    await new Promise((resolve) => setTimeout(resolve, MOCK_DELAY_MS));
    return MOCK_RESULT;
  }

  const response = await apiClient.post<ShipmentResult>('/ship', {
    raw_query: query,
  });
  return response.data;
}
