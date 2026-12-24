import { api, $, el, svgEl, usd, title, initChrome, MONTHS } from './common.js';
initChrome();
const ids = ['origin', 'destination', 'weight_kg', 'budget_usd', 'deadline_days', 'ship_month', 'objective'];
// Task 7: intermodal colour added; Task 9: niceMax for clean axes
const COLORS = { air: '#1d070d', sea: '#f0306a', road: '#8a2848', intermodal: '#6b2060' }, INK = '#2a0f16';
let timer = 0, token = 0;
const status = m => { $('#status').textContent = m; };

// Task 9: round up to a clean axis maximum (1 / 2 / 2.5 / 5 × 10^n)
function niceMax(val) {
  if (!val || val <= 0) return 1;
  const exp = Math.floor(Math.log10(val));
  const base = Math.pow(10, exp);
  for (const f of [1, 2, 2.5, 5, 10]) {
    if (f * base >= val) return f * base;
  }
  return 10 * base;
}

function read() {
  const o = Object.fromEntries(ids.map(i => [i, $('#' + i).value]));
  for (const k of ['weight_kg', 'budget_usd', 'deadline_days', 'ship_month']) o[k] = Number(o[k]);
  return { ...o, save: false };
}
function labels() {
  $('#budget-out').textContent = usd(Number($('#budget_usd').value));
  $('#deadline-out').textContent = $('#deadline_days').value + ' days';
  $('#month-out').textContent = MONTHS[Number($('#ship_month').value) - 1];
}
function draw(r) {
  const W = 640, H = 360, m = { l: 64, r: 20, t: 16, b: 44 };
  const pts = r.alternatives.filter(o => !o.blocked);
  const bud = r.request.budget_usd, dl = r.request.deadline_days;

  // Task 9: clean axis ticks
  const xMax = niceMax(Math.max(dl * 1.1, ...pts.map(p => p.eta_days * 1.1), 2));
  const yMax = niceMax(Math.max(bud * 1.1, ...pts.map(p => p.cost_usd * 1.1), 100));

  // Task 9: CO₂ bubble sizing — radius proportional to sqrt(emissions / median)
  const emVals = pts.map(p => p.emissions_kg_co2e || 1).filter(v => v > 0);
  const medEmissions = emVals.length
    ? emVals.slice().sort((a, b) => a - b)[Math.floor(emVals.length / 2)]
    : 1;
  const bubbleR = p => Math.min(20, Math.max(5, 7 * Math.sqrt((p.emissions_kg_co2e || 1) / (medEmissions || 1))));

  const X = v => m.l + v / xMax * (W - m.l - m.r);
  const Y = v => H - m.b - v / yMax * (H - m.t - m.b);

  const svg = svgEl('svg', {
    viewBox: `0 0 ${W} ${H}`, role: 'img',
    'aria-label': 'Cost versus transit time for each mode. Shaded box is the feasible region. Bubble size indicates CO₂ emissions.',
  });
  svg.append(svgEl('defs', {},
    svgEl('filter', { id: 'bl', x: '-100%', y: '-100%', width: '300%', height: '300%' },
      svgEl('feGaussianBlur', { stdDeviation: 8 }))));

  // Feasible region box
  svg.append(svgEl('rect', {
    x: X(0), y: Y(bud), width: X(dl) - X(0), height: Y(0) - Y(bud),
    fill: '#f0306a24', stroke: '#b3103f', 'stroke-dasharray': '4 3',
  }));

  // Grid lines and labels (4 intervals each axis)
  for (let i = 0; i <= 4; i++) {
    const v = yMax * i / 4, w = xMax * i / 4;
    svg.append(
      svgEl('path', { d: `M${m.l} ${Y(v)}H${W - m.r}`, stroke: '#2a0f161f' }),
      svgEl('text', { x: m.l - 8, y: Y(v) + 4, 'text-anchor': 'end', 'font-size': 11, 'font-family': 'Plex Mono, monospace', fill: INK },
        document.createTextNode('$' + Math.round(v).toLocaleString())),
      svgEl('text', { x: X(w), y: H - m.b + 18, 'text-anchor': 'middle', 'font-size': 11, 'font-family': 'Plex Mono, monospace', fill: INK },
        document.createTextNode(w.toFixed(0) + ' d')),
    );
  }
  svg.append(svgEl('text', {
    x: X(dl) - 6, y: Y(bud) - 6, 'text-anchor': 'end', 'font-size': 19,
    'font-style': 'italic', 'font-family': 'Instrument Serif, serif', fill: '#b3103f',
  }, document.createTextNode('feasible region')));

  // Data points — sorted so selected draws on top
  for (const p of [...pts].sort((a, b) => {
    const selA = r.selected_route && r.selected_route.mode === a.mode;
    const selB = r.selected_route && r.selected_route.mode === b.mode;
    return selA ? 1 : selB ? -1 : 0;
  })) {
    const sel = r.selected_route && r.selected_route.mode === p.mode;
    const x = X(p.eta_days), y = Y(p.cost_usd);
    const rv = sel ? Math.max(11, bubbleR(p)) : bubbleR(p);
    // Task 9: tooltip via <title> for a11y / hover
    const tooltipText = `${title(p.mode)}: ${usd(p.cost_usd)}, ${p.eta_days} days, ${p.emissions_kg_co2e != null ? p.emissions_kg_co2e + ' kg CO₂e' : 'CO₂ n/a'}`;
    if (sel) svg.append(svgEl('circle', { cx: x, cy: y, r: rv + 11, fill: '#f0306a', opacity: .55, filter: 'url(#bl)' }));
    const circle = svgEl('circle', {
      cx: x, cy: y, r: rv,
      fill: COLORS[p.mode] || '#6b2060',
      stroke: sel ? '#1d070d' : '#fff',
      'stroke-width': sel ? 3 : 2,
    });
    circle.append(svgEl('title', {}, document.createTextNode(tooltipText)));
    svg.append(circle,
      svgEl('text', {
        x: x + rv + 5, y: y + 4, 'font-size': 13, 'font-weight': 900,
        'font-family': 'Unbounded, sans-serif', fill: INK,
      }, document.createTextNode(`${title(p.mode)}${p.feasible ? '' : ' (misses)'}`)));
  }

  // Axis labels
  svg.append(
    svgEl('text', { x: (W + m.l) / 2, y: H - 6, 'text-anchor': 'middle', 'font-size': 14, 'font-family': 'Instrument Serif, serif', 'font-style': 'italic', fill: INK },
      document.createTextNode('Transit time')),
    svgEl('text', { x: 14, y: H / 2, 'text-anchor': 'middle', 'font-size': 14, 'font-family': 'Instrument Serif, serif', 'font-style': 'italic', fill: INK, transform: `rotate(-90 14 ${H / 2})` },
      document.createTextNode('Cost')),
  );

  // Task 9: CO₂ legend note
  $('#plot').replaceChildren(svg, el('p', { class: 'co2-legend', text: 'Bubble size = CO₂ emissions' }));

  const sel = r.selected_route;
  $('#verdict').textContent = sel
    ? `${title(sel.mode)} wins on ${r.request.objective}: ${usd(sel.cost_usd)}, ${sel.eta_days} days.`
    : (r.nearest_miss ? `Nothing fits. ${r.nearest_miss.suggestion}` : r.reasoning);

  const tb = $('#table tbody'); tb.replaceChildren();
  for (const o of r.alternatives) {
    tb.append(el('tr', {},
      el('td', { text: title(o.mode) }),
      el('td', { class: 'num', text: usd(o.cost_usd) }),
      el('td', { class: 'num', text: o.eta_days == null ? 'n/a' : o.eta_days + ' d' }),
      el('td', { class: 'num', text: o.emissions_kg_co2e == null ? 'n/a' : o.emissions_kg_co2e + ' kg' }),
      el('td', { text: o.blocked ? o.violations[0] : o.risk.weather.level + ' weather' }),
      el('td', { text: sel && sel.mode === o.mode ? 'selected' : o.feasible ? 'feasible' : 'no' }),
    ));
  }
}
async function run() {
  const mine = ++token; labels();
  try {
    const r = await api('ship', read());
    if (mine === token) { draw(r); status('Live what-if. Nothing here is saved.'); }
  } catch (e) { if (mine === token) status(e.message); }
}
for (const i of ids) $('#' + i).addEventListener('input', () => { labels(); clearTimeout(timer); timer = setTimeout(run, 160); });
(async () => {
  const cities = await api('cities');
  for (const c of cities) for (const id of ['origin', 'destination']) $('#' + id).append(el('option', { value: c, text: title(c) }));
  const q = new URLSearchParams(location.search);
  const defaults = { origin: 'dubai', destination: 'rotterdam', weight_kg: 500, budget_usd: 4000, deadline_days: 30, ship_month: new Date().getMonth() + 1, objective: 'cost' };
  for (const i of ids) $('#' + i).value = q.get(i) || defaults[i];
  run();
})();
