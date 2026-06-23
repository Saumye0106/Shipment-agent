# 🚢 Shipment Agent — DeepFrog AI Hackathon · Track 1

AI-powered logistics route optimizer. Type a shipment request in plain English — the agent evaluates air, sea, and road options and returns an optimal route with cost breakdown, ETA, risk flags, and full reasoning.

---

## Quick Start (one command)

```bash
cp .env.example .env   # fill in your API keys (or leave MOCK_*=true for demo)
docker compose up --build
```

| Service  | URL                    |
|----------|------------------------|
| Frontend | http://localhost:3000  |
| Backend  | http://localhost:8000  |
| API Docs | http://localhost:8000/docs |

---

## Team Structure

| Team | Members | Responsibilities |
|------|---------|-----------------|
| **Team Alpha** | Frontend, DevOps & Cloud | React UI · Docker · Jenkins CI · API integrations |
| **Team Beta**  | Backend, Agent & MLOps   | FastAPI · LangChain ReAct loop · Claude 3.5 Sonnet |

---

## Repository Structure

```
shipment-agent/
├── frontend/               ← React 18 + TypeScript + Tailwind (Team Alpha)
│   ├── src/
│   │   ├── components/     ← RouteCard, CostChart, ReActTrace, ShipmentForm
│   │   ├── api/            ← axios client → POST /ship
│   │   ├── hooks/          ← useShipment (loading/error state)
│   │   └── types/          ← TypeScript interfaces matching PDR §8 schema
│   ├── Dockerfile          ← multi-stage: node build → nginx serve
│   └── nginx.conf          ← SPA routing + /ship proxy
│
├── backend/                ← FastAPI + LangChain agent (Team Beta)
│   ├── main.py             ← POST /ship endpoint
│   ├── agent/              ← ReAct loop, scoring, decision engine
│   └── Dockerfile
│
├── api-integrations/       ← External API wrappers (Team Alpha)
│   ├── pricing_tool.py     ← Freightos API (MOCK_PRICING=true for demo)
│   ├── weather_tool.py     ← OpenWeatherMap (MOCK_WEATHER=true for demo)
│   └── congestion_tool.py  ← MarineTraffic (MOCK_CONGESTION=true for demo)
│
├── docker-compose.yml      ← Full stack: backend + frontend + redis
├── Jenkinsfile             ← CI: lint → test → build → smoke test → push
├── .env.example            ← All required env vars (copy to .env)
└── README.md
```

---

## Frontend Development

```bash
cd frontend
npm install
npm run dev        # → http://localhost:3000 with HMR
npm run test       # run Vitest unit tests
npm run build      # production build to dist/
```

The Vite dev server proxies `/ship` and `/health` to `http://localhost:8000` — no CORS issues during development.

---

## API Integrations

All three tools live in `api-integrations/` and are imported by the backend agent:

| Tool | API | Mock Mode |
|------|-----|-----------|
| `pricing_tool` | Freightos | `MOCK_PRICING=true` |
| `weather_tool` | OpenWeatherMap | `MOCK_WEATHER=true` (or no key) |
| `congestion_tool` | MarineTraffic | `MOCK_CONGESTION=true` (or no key) |

All tools include realistic mock data so the demo works without live API keys.

---

## CI/CD (Jenkins)

The `Jenkinsfile` runs on every push:

1. **Backend tests** — `pytest` (Team Beta's coverage)
2. **Frontend tests** — `vitest` + ESLint
3. **Build images** — `docker compose build`
4. **Integration smoke test** — spins up the full stack, hits `POST /ship`, validates the JSON schema
5. **Push to GHCR** — only on `main` branch (requires `ghcr-credentials` in Jenkins)

---

## POST /ship — JSON Schema

```json
{
  "selected_route": {
    "mode": "sea",
    "carrier": "Maersk",
    "origin": "Dubai (AEJEA)",
    "destination": "Rotterdam (NLRTM)",
    "eta_days": 4,
    "cost_usd": 3650.00
  },
  "cost_breakdown": {
    "freight": 3100.00,
    "handling": 350.00,
    "insurance": 200.00
  },
  "reasoning": "Sea via Suez meets 5-day SLA at $3,650 — $350 under budget.",
  "risk_flags": ["Moderate weather risk over Arabian Sea"],
  "agent_trace": [
    { "step": 1, "thought": "...", "action": "pricing_tool", "observation": "..." }
  ]
}
```

---

*DeepFrog AI Hackathon — Track 1 · Intelligent Shipment Orchestration Agent*
