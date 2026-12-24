# Shipment Agent 3.2 — design and roadmap

## Intent
Turn the offline planner into a believable, free, tool-using logistics agent that explains itself, and give it a multi-page, motion-rich interface. Ongoing improvement project, not a hackathon deliverable.

## Goals / non-goals
Goals: real agent trace (thought/action/observation); weather, congestion and pricing as separate tools; nearest-miss when nothing fits; clarification on incomplete input; every data point labeled with its source; zero cost; intermodal (road → sea → road) routing with per-leg breakdown.
Non-goals: carrier booking, paid APIs, accounts, public deployment. Anti-goal: presenting simulated numbers as live quotes.

## Constraints
Python stdlib only for the core. Free sources only. Offline must always work; live data is opt-in.

## Free data sources
| Need | Source | Status |
|---|---|---|
| Weather + sea waves | Open-Meteo forecast and marine APIs (no key, CC BY 4.0, non-commercial; attribution required) | Built, opt-in with SHIPMENT_LIVE=1, falls back offline; confirmed with `make smoke` |
| Sea distance and path | Built-in maritime network (`backend/seagraph.py`), no dependency | Done, within about 5% of published distances |
| Maps (frontend) | Natural Earth 110m coastlines, Mercator SVG | Done |
| Port congestion, freight rates | No free reliable API exists | Seeded models with per-port monthly calendar, labeled "offline" |

## Phases
1. DONE — Backend: tools, ReAct trace, nearest-miss, clarification, risk-adjusted ETA, seasonal pricing, 40-city catalog, static multi-page serving. 43 tests.
2. DONE — Multi-page frontend: Home, Planner (live trace), Compare, Archive, How it works. Motion, CSP-compliant.
3. DONE (3.2) — Multi-leg intermodal routes, smarter parser, CO₂ bubble chart, URL sharing, port-specific congestion seasonality, expanded 52-city catalog, packaging (run.bat, run.sh, Dockerfile), live-weather smoke test. 140+ tests.
4. Next — Multi-currency display, mobile PWA, real carrier API integration, Lighthouse polish.

## Leg model (3.2)

The `Leg` namedtuple in `backend/engine.py`:

```python
Leg = namedtuple('Leg', 'mode origin destination km cost_usd eta_days co2_kg')
```

`legs_for_mode(mode, a, b, route_km, price_total, eta, co2)` returns a single-element list for air/sea/road.

For intermodal, `evaluate()` builds three legs directly after `nearest_port()` finds the closest same-region port for each endpoint:

```
Leg('road', origin, port_a, km1,    price1, eta1, co2_1)   # truck to departure port
Leg('sea',  port_a, port_b, sea_km, price2, eta2, co2_2)   # sea crossing via seagraph
Leg('road', port_b, dest,   km3,    price3, eta3, co2_3)   # truck to destination
```

`legs_to_dict(legs)` converts to JSON-serialisable dicts. Each alternative in the API response has a `legs` array. For non-intermodal modes it is a single-element array; for intermodal it has three. All existing flat fields (`cost_usd`, `eta_days`, `emissions_kg_co2e`) remain backward-compatible sums.

`nearest_port(city, cities_dict)` finds the closest city with `port=True` in the same `region`, falling back to same `country` for cities with `region=None`.

## Parser improvements (3.2)

New weight units: `pallets` (≈ 500 kg), `TEUs` (≈ 20 000 kg), `lbs/pounds` (÷ 2.205), `short tons` (× 907 kg), `metric tonnes` (× 1 000 kg).

New deadline patterns: `by next week` → 7 days, `by next month` → 30 days, `in N weeks` → N × 7, `in N months` → N × 30, `by <month name>` → days until that month. Non-USD currency symbols (£, €, ¥) are detected and noted in `parse_notes`.

## Congestion model (3.2)

`CONGESTION_CALENDAR` in `tools.py` overrides the flat per-port base multiplier for documented peak months:
- Shanghai Jan–Feb (Chinese New Year), Dec
- Los Angeles Sep–Nov (retail peak)
- Rotterdam Oct–Nov (Q4 surge)
- Mumbai Jun–Aug (monsoon)
- Hamburg Dec–Jan (winter)
- New York Oct–Nov (pre-holiday)

The congestion result now includes a `seasonal_detail` list naming which ports used the calendar.

## Design language (3.2)
Concept "Alignment": cost, time and risk line up like an eclipse. Intermodal mode uses `#6b2060` (deep purple) on charts and in the leg timeline. The leg timeline is a flex row of `.leg-seg` elements with CSS `--w` custom property, animated via `requestAnimationFrame` and respecting `prefers-reduced-motion`.

## Honest limits
Pricing, congestion and the offline weather model are illustrative. Live weather covers only the next 7 days. Intermodal leg times are additive estimates; real intermodal schedules have fixed departure windows. Carrier schedules, customs and booking are not checked.
