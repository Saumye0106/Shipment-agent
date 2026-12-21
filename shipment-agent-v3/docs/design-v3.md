# Shipment Agent 3.0 — design and roadmap

## Intent
Turn the offline planner into a believable, free, tool-using logistics agent that explains itself, and give it a multi-page, motion-rich interface. Ongoing improvement project, not a hackathon deliverable.

## Goals / non-goals
Goals: real agent trace (thought/action/observation); weather, congestion and pricing as separate tools; nearest-miss when nothing fits; clarification on incomplete input; every data point labeled with its source; zero cost.
Non-goals: carrier booking, paid APIs, accounts, public deployment. Anti-goal: presenting simulated numbers as live quotes.

## Constraints
Python stdlib only for the core. Free sources only. Offline must always work; live data is opt-in.

## Free data sources
| Need | Source | Status |
|---|---|---|
| Weather + sea waves | Open-Meteo forecast and marine APIs (no key, CC BY 4.0, non-commercial; attribution required) | Built, opt-in with SHIPMENT_LIVE=1, falls back offline |
| Sea distance and path | Built-in maritime network (`backend/seagraph.py`), no dependency | Done, within about 5% of published distances |
| Maps (frontend) | Natural Earth 110m coastlines, Mercator SVG | Done |
| Port congestion, freight rates | No free reliable API exists | Seeded models, labeled "offline" |

## Phases
1. DONE — Backend: tools, ReAct trace, nearest-miss, clarification, risk-adjusted ETA, seasonal pricing, 40-city catalog, static multi-page serving, `/api/meta`, `/api/catalog`, `/api/history/<id>`, DELETE. 43 tests.
2. DONE — Multi-page frontend: Home, Planner (live trace), Compare, Archive, How it works. Motion: route draw, scroll reveals, count-up, reduced-motion safe. CSP-compliant (no inline styles/scripts).
3. Multi-leg intermodal routes (truck to port, then sea), what-if sliders, cost/CO2 trade-off chart.
4. DONE (partly) — Browser E2E tests, CSP and accessibility checks, CI. Remaining: Docker, Windows launcher. See ACTION-PLAN.md.

## Honest limits
Pricing, congestion and the offline weather model are illustrative. Live weather covers only the next 7 days, so it describes departure conditions, not the whole voyage.

## Design language (3.1)
Concept "Alignment": cost, time and risk line up like an eclipse. Reference-driven motifs: split horizon, eclipse rays and halftone sun, a motion-blurred then perspective-projected container ship, ghost numerals, glowing italic accents, fluid gradient fields, grain and dust. The ship is modelled in 3D and projected to SVG polygons (`tools/scene_gen.py`), then split into layers so mouse parallax can move sky, ship and foreground at different speeds. See `README.md` for tokens and motion rules.
