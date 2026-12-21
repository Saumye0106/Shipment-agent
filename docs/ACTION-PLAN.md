# Action plan

Goal: keep Shipment Agent trustworthy and fast to change. Every item below has an owner-visible check, so "done" is never a feeling.

## 1. Where the project stands (v3.1)

| Area | State | Evidence |
|---|---|---|
| Agent loop with tools and trace | Done | `tests/test_agent.py` |
| Nearest-miss and clarification | Done | tests + browser flow |
| Maritime network (sea distance and drawable path) | Done | `tests/test_seagraph.py`, within about 5% of five published distances |
| Five-page frontend in the "Alignment" design language, 3D harbour scene, motion system | Done | `tests/test_frontend.py`, `tests/test_browser.py` (13 real-browser tests) |
| Reproducible art and pages (`make scenes`, `make pages`) | Done | scene rebuild is byte-identical |
| Live weather (Open-Meteo) | Built, **not yet verified against the live service** | parser, cache and fallback tested with recorded payloads |
| CI | Done, runs fast and browser suites | `.github/workflows/test.yml` |

## 2. Do next, in this order

1. **Verify live weather on your machine (15 min).** Run `SHIPMENT_LIVE=1 python -m backend.server`, plan Shanghai to Los Angeles, open the trace. The weather line should say "Open-Meteo live 7-day forecast". If it says "live fetch failed", send me the console output. This is the only unverified piece.
2. **Push and confirm CI is green (10 min).** The old workflow referenced a deleted file; the new one is fixed.
3. **Calibrate the model (1 to 2 hours).** Pick five lanes you know real quotes for. Compare cost and days. Adjust `rate` and `fee` in `backend/catalog.py` until each is within about 25%. Add the five lanes as a test so the calibration cannot drift.
4. **Multi-leg routes (largest feature).** Truck to port, sea, truck to destination, priced as three legs. The maritime network already supplies the sea leg. Needs: leg model in `engine.py`, `legs` array in the API, a leg timeline in the planner.
5. **Polish.** Round the Compare axes to clean ticks; add hover readouts; run a Lighthouse pass (Home loads about 410 KB of static assets (233 KB of it the two scene SVGs), which could be trimmed by lowering far-ship detail); consider a lighter hero for low-power devices.
6. **Packaging.** A Dockerfile and a Windows `run.bat` so anyone can start it by double-clicking.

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
| Rates drift from reality | High | Medium | Calibration step (2.3) plus regression lanes | Open |
| Maritime network has a bad edge (route over land) | Medium | Medium | Benchmark-distance tests; add a lane test whenever one is reported | Partly mitigated |
| Server exposed publicly | Low | High | Binds to 127.0.0.1 only; documented; no auth | Accepted |
| Parser misreads free text | Medium | Medium | Fields are always shown for review; clarification when anything is missing | Mitigated |
| Chart or fonts break offline | Low | Low | All assets bundled and licence files included | Mitigated |
| Heavy visuals slow older devices | Medium | Medium | Transform-only parallax with an idle loop, tiled grain PNG instead of a live filter, reduced-motion path, simplified mobile hero | Partly mitigated |
| A CSS class name collides with a behaviour class (this broke the hero once) | Medium | Medium | Regression test forbids `.split` and `.ghost` as layout classes; browser test asserts the ghost button stays opaque | Mitigated |

## 5. Routine

- **Every change:** run `make check` (about 2 s). Run the browser suite before pushing.
- **Weekly:** `SHIPMENT_LIVE=1` smoke run on one lane.
- **Monthly:** update `world-atlas` and Playwright; rerun everything.
- **When you find a wrong route or price:** write the failing test first, then fix. The suite becomes your memory.

## 6. Rollback

Each release is one commit tag (`v3.0`). The database schema has not changed since v2, so rolling back needs no migration. Keep `data/shipments.db` out of git (already ignored).
