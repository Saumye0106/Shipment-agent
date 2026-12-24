import { api, $, initChrome, streamTrace, title, usd, sleep } from './common.js';
import { reduced, countTo } from './motion.js';
initChrome();
const LANES = [
  { origin: 'dubai', destination: 'rotterdam', weight_kg: 500, budget_usd: 4000, deadline_days: 30 },
  { origin: 'shanghai', destination: 'los angeles', weight_kg: 800, budget_usd: 6000, deadline_days: 25 },
  { origin: 'mumbai', destination: 'delhi', weight_kg: 1200, budget_usd: 1500, deadline_days: 7 },
];
const ghost = $('#ghost'), cap = $('#livecap');
let results = [], shown = 0;

// Cache lane results in sessionStorage so a page refresh within the same tab
// skips the three POST /api/ship round-trips on the home hero.
const SESSION_KEY = 'home-lanes-v1';
function loadCache() {
  try { const raw = sessionStorage.getItem(SESSION_KEY); return raw ? JSON.parse(raw) : null; } catch { return null; }
}
function saveCache(data) {
  try { sessionStorage.setItem(SESSION_KEY, JSON.stringify(data)); } catch { /* storage full or private mode — silent */ }
}

function show(i) {
  const r = results[i], sel = r && r.selected_route; if (!sel) return;
  const days = Math.round(sel.eta_days);
  cap.replaceChildren(`${title(r.request.origin)} to ${title(r.request.destination)} · ${sel.mode} · ${sel.eta_days} days · ${usd(sel.cost_usd)}`, document.createElement('br'), r.data_status === 'partial_live' ? 'Live weather on · estimates, not quotes' : 'Offline models · estimates, not quotes');
  if (reduced) { ghost.textContent = days; return; }
  const from = Number(ghost.textContent) || 0;
  countTo(ghost, days, { from, ms: 1100 });
}
async function cycle() {
  while (!reduced) { await sleep(6500); if (document.hidden) continue; shown = (shown + 1) % results.length; show(shown); }
}
(async () => {
  try {
    const cached = loadCache();
    if (cached) {
      results = cached;
    } else {
      results = await Promise.all(LANES.map(l => api('ship', { ...l, save: false })));
      saveCache(results);
    }
    show(0); cycle();
    const list = $('#home-trace'), io = new IntersectionObserver(async ([e]) => {
      if (!e.isIntersecting) return; io.disconnect();
      list.classList.add('cursor'); await streamTrace(list, results[0].agent_trace, { speed: 240 }); list.classList.remove('cursor');
    }, { threshold: .3 });
    io.observe(list);
  } catch { cap.textContent = 'Start the server to see live sample lanes (python -m backend.server).'; }
})();
