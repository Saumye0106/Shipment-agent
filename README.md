# Shipment Agent 3.1

[![Checks](https://github.com/Saumye0106/Shipment-agent/actions/workflows/test.yml/badge.svg)](https://github.com/Saumye0106/Shipment-agent/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blueviolet.svg)](LICENSE.md)

A local, free freight-planning agent with a cinematic interface. Describe a shipment; it compares air, sea and road, checks weather and port delays, and shows every step of its reasoning. Five pages, a 3D-perspective harbour scene, a tool-using backend and 94 automated tests.

Python 3.10+ and a modern browser are all you need. No API keys, accounts or paid services, and no build step.

## Run

```sh
python -m backend.server          # then open http://127.0.0.1:8000   (Windows: py -m backend.server)
```

Optional live weather (free, no key): `SHIPMENT_LIVE=1 python -m backend.server`. It uses Open-Meteo for the next 7 days and falls back to the built-in seasonal model if the network fails. Open-Meteo asks for attribution and non-commercial use; the footer and header chip credit it. `PORT` changes the port. History lives in `data/shipments.db`.

## Pages

| Page | What it does |
|---|---|
| `/` | Poster hero that scales with the window: eclipse rays, a 3D container ship at dusk, live sample lanes that drive the giant numeral, and a real agent trace that streams in as you scroll |
| `/planner` | Plain-English or form input, a dim-maroon route map with glowing routes, count-up decision, cost and ETA breakdowns, streaming trace, nearest-miss with one-click retry |
| `/compare` | Sliders for budget, deadline and month; the cost-vs-time chart and the winner update live; nothing is saved |
| `/archive` | Count-up stats, search, open, delete and export of every saved plan |
| `/how-it-works` | The loop drawn as an eclipse, the data sources, and what the estimates cannot claim |

## Design language: "Alignment"

One idea: cost, time and risk line up like an eclipse. Colour: Shadow `#1D070D`, Signal `#F0306A`, Flush `#FF7A9E`, Blush `#FFC9D6`, Paper `#FFF1F4`, Ink `#2A0F16`. Type: Unbounded (titles), Instrument Serif italic (glowing accents and captions), IBM Plex Mono (every figure). Motifs: split horizon, eclipse rays, glow sphere with halftone, a perspective-projected ship, ghost numerals, grain and dust. All fonts are bundled under the SIL OFL.

## Motion

Letter-by-letter headline rise, staggered blur-in reveals, depth parallax on the hero layers and a cursor light (fine pointers only), count-up numerals, a streaming agent trace, route draw plus a travelling ship on the map, cross-page View Transitions with a persistent header, and press states on every control. Everything stops under `prefers-reduced-motion`. Parallax is transform-only and its loop idles when nothing moves.

## Tests

```sh
python -m unittest discover -s tests -v                       # 94 fast tests, no extra installs
pip install -r requirements-dev.txt && playwright install chromium
python -m unittest tests.test_browser -v                      # 17 real-browser end-to-end tests (about 2 minutes)
```

Browser tests fail on any console error or Content-Security-Policy violation, and also check: mobile overflow, accessible names, reduced motion, contrast, parallax, header state, streaming trace, and that what-if never saves. CI (`.github/workflows/test.yml`) runs both suites.

## Rebuilding assets

`make pages` regenerates the HTML from one shell (`tools/build_pages.py`). `make scenes` regenerates the 3D harbour art (`tools/build_scenes.py`, deterministic). `make chart` rebuilds the Mercator coastlines from Natural Earth.

## Architecture

Browser (static HTML, CSS, ES modules) → Python stdlib HTTP server → agent loop (`backend/engine.py`) → tools (`backend/tools.py`: pricing, weather, congestion) and maritime network (`backend/seagraph.py`) → SQLite. Sea routes come from a simplified network (Suez, Malacca, Panama, the Cape), within about 5% of published distances on five benchmark lanes.

## API

`GET /api/health | meta | cities | catalog | history | history/<id>`, `DELETE /api/history/<id>`, `POST /api/parse {raw_query}`, `POST /api/ship {...}` (add `"save": false` to skip storing). Responses include `agent_trace`, `alternatives` (with `path` for sea), `nearest_miss`, `risk_flags`, `data_status`, `data_sources`. Invalid input returns 422.

## Honest limits

Planning estimates, not quotes. Rates, congestion and offline weather are models. Live weather covers only the next 7 days. Carrier schedules, customs and booking are not checked. The harbour scene is illustration, not data. The parser is rule-based. No authentication: the server binds to loopback only, rejects non-local `Host` headers, and must not be exposed publicly. The Home hero is a poster scaled to the window (capped at 2200px wide) with a simplified stacked layout below 980px.

## More

`docs/REVIEW.md` (the code review: findings, fixes, evidence), `docs/proposed-cleanup.patch` (dead code, not applied), `docs/ACTION-PLAN.md` (status, next steps, quality gates, risks), `docs/design-v3.md`, `docs/Original-PDR.docx`.

## Licence

MIT — see [LICENSE.md](LICENSE.md). Bundled fonts are under the SIL Open Font Licence 1.1; Open-Meteo is CC BY 4.0 (non-commercial) when live mode is on.
