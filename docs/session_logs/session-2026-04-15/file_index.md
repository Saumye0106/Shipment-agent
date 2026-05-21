# Frontend File Index — Industrial Skeuomorphism UI

Generated: 2026-04-15 | Build: ✅ PASSING

## Dependency Graph

```
App.tsx
├── pages/LandingPage.tsx
│   ├── components/layout/Navbar.tsx
│   │   └── components/ui/LED.tsx
│   ├── components/ui/Card.tsx
│   ├── components/ui/LED.tsx (Badge)
│   └── components/features/QueryInput.tsx
│       ├── components/ui/Button.tsx
│       ├── components/ui/Input.tsx (Textarea)
│       └── lib/api.ts
│           └── lib/mock.ts
│               └── types/shipment.ts
│
└── pages/ResultsPage.tsx
    ├── components/layout/Navbar.tsx
    ├── components/features/LoadingScreen.tsx
    │   └── lib/api.ts (PROCESSING_STEPS)
    ├── components/features/RouteCard.tsx
    │   ├── components/ui/Card.tsx
    │   └── components/ui/LED.tsx (LED, Badge)
    ├── components/features/CostBreakdown.tsx
    │   └── components/ui/LED.tsx
    ├── components/features/ReActTrace.tsx
    │   └── components/ui/LED.tsx (Badge)
    ├── components/features/RiskFlags.tsx
    │   └── components/ui/Card.tsx
    ├── components/ui/Button.tsx
    └── components/ui/LED.tsx (Badge)
```

## API Contract (for Team Beta)

```
POST /ship
Content-Type: application/json

Body: { "raw_query": string }

Response: {
  "selected_route": {
    "mode": "air" | "sea" | "road",
    "carrier": string,
    "origin": string,
    "destination": string,
    "eta_days": number,
    "cost_usd": number
  },
  "cost_breakdown": {
    "freight": number,
    "handling": number,
    "insurance": number
  },
  "reasoning": string,
  "risk_flags": string[],
  "agent_trace": [
    {
      "step": number,
      "thought": string,
      "action": string,
      "observation": string
    }
  ]
}
```

## Environment Variables

```
# .env (copy from .env.example)
VITE_API_BASE_URL=http://localhost:8000   # Backend URL
VITE_USE_MOCK=true                        # false when backend ready
```

## Dev Commands

```bash
cd frontend
npm install        # Install dependencies
npm run dev        # Start dev server at :3000
npm run build      # Production build
npm run preview    # Preview production build
```
