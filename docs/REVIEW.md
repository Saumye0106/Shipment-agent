# Code review: Shipment Agent 3.1

**Mode:** Full Repair (find bugs, fix confirmed ones, verify) · **Scope:** `backend/`, `frontend/`, `tests/`, `tools/`, CI config · **Date:** 14 Dec 2026

Skills applied: code-review (workflow, labels, zero-bloat rules), requesting-code-review (no subagent tool was available, so an independent pass was done from a written checklist), receiving-code-review (every finding verified before any change), ponytail (smallest complete change, with what was skipped named below).

## Bottom line
The planning logic is sound: 1,500 junk payloads caused no crashes, and about 400 scenarios found no violation of "relaxing limits never removes feasibility" or "the nearest-miss advice always works". The real problems were around it: a DNS-rebinding hole in the local server, a live-weather path that could stall every request for ~12 s on a dead network, an archive that silently capped at 100 plans, and three accessibility defects. All are fixed and Tested. One of my own fixes introduced a regression (export), which the new tests caught before it shipped.

## Confirmed findings

### 1. Local server answered any `Host` (DNS rebinding) · high
- Where: `backend/server.py` (all handlers)
- Evidence: `GET /api/history` with `Host: evil.example` returned 200 (`200 != 403`).
- Root cause: no Host validation. A hostile page whose DNS flips to 127.0.0.1 could read and delete a user's saved plans.
- Status: fixed (Tested) by `guard()` allowing only `localhost`, `127.0.0.1`, `[::1]`.

### 2. Dead network stalled every request · medium
- Where: `backend/tools.py` `Toolbox.weather`
- Evidence: with a failing fetch, `evaluate()` made 2 network attempts per request (`2 != 1`); with the real 4 s timeout, up to 12 s per request.
- Root cause: failures were never remembered.
- Status: fixed (Tested): a failed fetch opens a 5-minute circuit; offline model is used meanwhile; it closes again after the cool-down (tested).

### 3. Archive silently capped at 100 and sent full plans · medium
- Where: `backend/server.py` `/api/history`, `frontend/js/archive.js`
- Evidence: 130 saved plans returned 100 (`100 != 130`), so "plans saved" was wrong. Payload for 100 plans: 603 KB.
- Status: fixed (Tested): summaries (308 B per row vs 6,177 B, 95% smaller, 30 KB per 100 plans), limit 500, `?full=1` for export, plan by id stays complete.

### 4. Static files re-downloaded on every page · medium
- Where: `backend/server.py` `send()`
- Evidence: every response carried `Cache-Control: no-store`; Home's static weight is 410 KB, re-sent on each navigation (also slowing view transitions).
- Status: fixed (Tested): static files use ETag + `no-cache`, so repeat requests are `304` with 0 body bytes; API responses stay `no-store`.

### 5. Parser missed common phrasings · low
- Where: `backend/engine.py` `parse`
- Evidence: `500 kgs` → weight `None`; `30-day` → `None`; `2 weeks` → `None`.
- Status: fixed (Tested): `kgs/kilos`, hyphenated days, weeks.

### 6. Focus ring invisible on light surfaces · medium (accessibility)
- Where: `frontend/style.css` `:focus-visible`
- Evidence: ring `rgb(255,201,214)` on paper `#fff1f4` = contrast 1.3:1 (WCAG needs 3:1), on Home/How header links and inside light panels.
- Status: fixed (Tested): wine ring on light surfaces, blush kept on dark.

### 7. Archive heading skipped a level · low (accessibility)
- Evidence: axe-core `heading-order`; levels `[1, 3, 3]`.
- Status: fixed (Tested): hidden "Saved plans" `h2`; a browser test now checks heading levels on every page.

### 8. Rapid chart re-plots stacked routes · low
- Where: `frontend/js/common.js` `plot()`
- Evidence: two quick calls drew 4 ports instead of 2 (`4 != 2`). Not reachable from the current UI (submit is disabled while evaluating), but a latent race.
- Status: fixed (Tested): a sequence token lets only the newest call draw.

### 9. Storage failure dropped the connection · low
- Where: `backend/server.py` `connect()` raised `OSError` uncaught.
- Evidence: unwritable DB path → connection reset instead of a response.
- Status: fixed (Tested): clean `500 {"error": "Local storage unavailable"}` for every route.

### 10. Weak CSP and referrer policy · low
- Status: fixed (Tested): added `base-uri 'none'`, `form-action 'self'`, `object-src 'none'`, `Referrer-Policy: no-referrer`.

## Changes made
- `backend/server.py`: host guard, ETag/304, summaries and limit, storage-error handling, CSP/referrer headers. Verification: **Tested**, `tests/test_review_regressions.py` (13 tests, 9 failed before).
- `backend/tools.py`: weather circuit breaker; removed an unused import. **Tested.**
- `backend/engine.py`: parser units. **Tested.**
- `frontend/`: focus ring, `.sr` class, plot sequence guard, export fetches full history; `tools/build_pages.py` adds the heading. **Tested**, 4 new browser tests (all 4 failed before).
- A regression I introduced (export would have lost `agent_trace` once the list was summarised) was caught by its own test and fixed before release.

## Suspected issues (not demonstrated)
- **Live Open-Meteo path against the real service**: still never run here (sandbox blocks outbound calls). Confirm with `SHIPMENT_LIVE=1` and one lane.
- **Pricing and congestion realism**: models, not data. Needs a few real quotes to confirm; see `docs/ACTION-PLAN.md`.
- **Unbounded database growth**: the list is capped at 500 but rows are never pruned. Fine for personal use; add retention if the file grows large.
- **Phone rendering**: mobile was checked in Chromium at 375/390 px only.

## Proposals (not applied)
- Dead code: `docs/proposed-cleanup.patch` removes an unused variable in `backend/engine.py` and unused imports/params in `tools/`. Safe by two signals (ruff F841/F401 and vulture); tests pass and generated assets are byte-identical with it applied.
- Not worth doing now (ponytail): a package manifest, a Dockerfile and type annotations. The core is stdlib-only, so none is needed to run it.
- Seven `== null` ESLint warnings are intentional (null or undefined) and were left alone.

## Checks run
| Check | Tool | Result |
|---|---|---|
| Tests | unittest + Playwright | 94 pass (baseline 77); 22 new, 13 of them failed on the unfixed code |
| Python lint | ruff (F, B, S, SIM, PL subsets) | 3 dead-code items (proposed above); rest style noise in dev scripts |
| Security scan | bandit | 1 medium (B310 urlopen) reviewed: URL is a hard-coded https constant, false positive; 3 low (`random` in art generator), not security use |
| Dead code | vulture | 1 unused parameter (in patch) |
| JS lint | ESLint 9 | 0 errors, 7 intentional `== null` warnings |
| Accessibility | axe-core 4.14 (WCAG 2.0/2.1 A/AA + best practice) on 5 pages + planner result | 1 finding (fixed); focus-ring contrast checked separately |
| Robustness | fuzz, 1,500 payloads + parser edge cases | 0 crashes |
| Logic | property check, ~400 scenarios | 0 violations |

## Not covered
Authentication (none by design; loopback only), load testing, real devices and Safari/Firefox (only Chromium was run), colour contrast over the animated gradients and images (axe cannot evaluate those), and the correctness of the freight rates themselves.
