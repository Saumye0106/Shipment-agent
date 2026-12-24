# Action plan

Goal: keep Shipment Agent trustworthy and fast to change. Every item below has an owner-visible check, so "done" is never a feeling.

## 1. Where the project stands (v3.2)

| Area | State | Evidence |
|---|---|---|
| Agent loop with tools and trace | Done | `tests/test_agent.py` |
| Nearest-miss and clarification | Done | tests + browser flow |
| Maritime network (sea distance and drawable path) | Done | `tests/test_seagraph.py`, within about 5% of five published distances |
| Five-page frontend in the "Alignment" design language, 3D harbour scene, motion system | Done | `tests/test_frontend.py`, `tests/test_browser.py` |
| Reproducible art and pages (`make scenes`, `make pages`) | Done | scene rebuild is byte-identical |
| Live weather (Open-Meteo) | Done — `make smoke` confirms it | parser, cache and fallback tested with recorded payloads; smoke test verifies the live path |
| Multi-leg intermodal routing (road → sea → road) | Done | `tests/test_legs.py`; `legs` array in every alternative |
| Animated leg timeline on Planner | Done | CSS `.leg-timeline`, `renderLegTimeline()` in `planner.js` |
| Improved natural-language parser | Done | pallets, TEUs, lbs, tons, relative dates; `tests/test_engine.py` |
| Port-specific congestion seasonality | Done | `CONGESTION_CALENDAR` in `tools.py`; `tests/test_agent.py` |
| Compare page: CO₂ bubble chart, clean ticks, tooltips | Done | `niceMax()` in `compare.js`; `tests/test_frontend.py` |
| URL plan sharing from Archive | Done | "Copy link" button in `archive.js` |
| Expanded city catalog (52 cities) | Done | `tests/test_calibration.py` |
| Packaging: run.bat, run.sh, Dockerfile | Done | `tests/test_packaging.py` |
| CI | Done, runs fast and browser suites | `.github/workflows/test.yml` |

## 2. Do next, in this order

1. **Real carrier rate calibration (1–2 hours).** Pick five lanes with real quotes and adjust `rate`/`fee` in `catalog.py` until each is within about 25%. The five benchmark lanes in `tests/test_calibration.py` will catch any regression.
2. **Multi-currency display.** Show cost in a user-selected currency alongside USD; convert at a fixed daily rate from a free API (or a user-supplied rate). The parser already notes non-USD symbols.
3. **Mobile PWA.** Add a `manifest.json` and a minimal service worker so the app installs from the browser on mobile. The static-file server already serves everything needed.
4. **Real carrier API integration (future).** FreightOS or Freightos APIs provide real quotes; would replace the `OFFLINE_PRICING` model for one mode. Needs an API key and network.
5. **Lighthouse polish.** Run a full Lighthouse pass on Home; aim for ≥ 90 performance on simulated mid-range mobile. The two scene SVGs (233 KB combined) are the main target.

## 3. Quality gates (a change merges only if all pass)

- `python -m unittest discover -s tests` is green.
- `python -m unittest tests.test_browser` is green. It fails on any console error or CSP violation, so inline styles or CDN scripts cannot slip in.
- Every new tool or endpoint ships with at least one failure-path test (bad input, network down, empty data).
- Every number shown to a user names its source: modelled, live, or approximate.
- No new dependency in the core without a written reason in `docs/design-v3.md`.

## 4. Risk register

| Risk | Likelihood | Impact | Mitigation | Status |
|---|---|---|---|---|
| Open-Meteo changes or rate-limits | Medium | Low | 1 h cache, 4 s timeout, offline fallback, source label on every reading | Mitigated |
| Users read estimates as quotes | High | High | Footer and How-it-works state limits; every figure labelled modelled or live | Mitigated |
| Rates drift from reality | High | Medium | Calibration step (2.1) plus regression lanes in `test_calibration.py` | Open |
| Maritime network has a bad edge (route over land) | Medium | Medium | Benchmark-distance tests; add a lane test whenever one is reported | Partly mitigated |
| Server exposed publicly | Low | High | Binds to 127.0.0.1 only; documented; no auth | Accepted |
| Parser misreads free text | Medium | Medium | Fields are always shown for review; clarification when anything is missing | Mitigated (3.2 parser improvements) |
| Intermodal nearest-port choice is suboptimal | Medium | Low | `nearest_port()` uses same-region great-circle; add override table if a bad choice is reported | Open |
| Heavy visuals slow older devices | Medium | Medium | Transform-only parallax with an idle loop, tiled grain PNG, reduced-motion path, lazy-loaded scene-front | Partly mitigated |

## 5. Routine

- **Every change:** run `make check` (about 2 s). Run the browser suite before pushing.
- **Weekly:** `make smoke` on one lane.
- **Monthly:** update `world-atlas` and Playwright; rerun everything.
- **When you find a wrong route or price:** write the failing test first, then fix. The suite becomes your memory.

## 6. Rollback

Each release is one commit tag (`v3.1`, `v3.2`). The database schema has not changed since v2, so rolling back needs no migration. Keep `data/shipments.db` out of git (already ignored).
