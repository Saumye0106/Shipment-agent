import { api, $, el, svgEl, usd, title, initChrome, MONTHS } from './common.js';
initChrome();
const ids = ['origin', 'destination', 'weight_kg', 'budget_usd', 'deadline_days', 'ship_month', 'objective'];
const COLORS = { air: '#1d070d', sea: '#f0306a', road: '#8a2848' }, INK = '#2a0f16';
let timer = 0, token = 0;
const status = m => { $('#status').textContent = m; };

function read() {
  const o = Object.fromEntries(ids.map(i => [i, $('#' + i).value]));
  for (const k of ['weight_kg', 'budget_usd', 'deadline_days', 'ship_month']) o[k] = Number(o[k]);
  return { ...o, save: false };
}
function labels() {
  $('#budget-out').textContent = usd(Number($('#budget_usd').value)); $('#deadline-out').textContent = $('#deadline_days').value + ' days';
  $('#month-out').textContent = MONTHS[Number($('#ship_month').value) - 1];
}
function draw(r) {
  const W = 640, H = 360, m = { l: 64, r: 20, t: 16, b: 44 }, pts = r.alternatives.filter(o => !o.blocked);
  const bud = r.request.budget_usd, dl = r.request.deadline_days;
  const xMax = Math.max(dl * 1.25, ...pts.map(p => p.eta_days * 1.15), 2), yMax = Math.max(bud * 1.25, ...pts.map(p => p.cost_usd * 1.15), 100);
  const X = v => m.l + v / xMax * (W - m.l - m.r), Y = v => H - m.b - v / yMax * (H - m.t - m.b);
  const svg = svgEl('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': 'Cost versus transit time for each mode. The shaded box is the feasible region.' });
  svg.append(svgEl('defs', {}, svgEl('filter', { id: 'bl', x: '-100%', y: '-100%', width: '300%', height: '300%' }, svgEl('feGaussianBlur', { stdDeviation: 8 }))));
  svg.append(svgEl('rect', { x: X(0), y: Y(bud), width: X(dl) - X(0), height: Y(0) - Y(bud), fill: '#f0306a24', stroke: '#b3103f', 'stroke-dasharray': '4 3' }));
  for (let i = 0; i <= 4; i++) {
    const v = yMax * i / 4, w = xMax * i / 4;
    svg.append(svgEl('path', { d: `M${m.l} ${Y(v)}H${W - m.r}`, stroke: '#2a0f161f' }), svgEl('text', { x: m.l - 8, y: Y(v) + 4, 'text-anchor': 'end', 'font-size': 11, 'font-family': 'Plex Mono, monospace', fill: INK }, document.createTextNode('$' + Math.round(v).toLocaleString())),
      svgEl('text', { x: X(w), y: H - m.b + 18, 'text-anchor': 'middle', 'font-size': 11, 'font-family': 'Plex Mono, monospace', fill: INK }, document.createTextNode(w.toFixed(0) + ' d')));
  }
  svg.append(svgEl('text', { x: X(dl) - 6, y: Y(bud) - 6, 'text-anchor': 'end', 'font-size': 19, 'font-style': 'italic', 'font-family': 'Instrument Serif, serif', fill: '#b3103f' }, document.createTextNode('feasible region')));
  for (const p of pts) {
    const sel = r.selected_route && r.selected_route.mode === p.mode, x = X(p.eta_days), y = Y(p.cost_usd);
    if (sel) svg.append(svgEl('circle', { cx: x, cy: y, r: 22, fill: '#f0306a', opacity: .55, filter: 'url(#bl)' }));
    svg.append(svgEl('circle', { cx: x, cy: y, r: sel ? 11 : 7, fill: COLORS[p.mode], stroke: sel ? '#1d070d' : '#fff', 'stroke-width': sel ? 3 : 2 }),
      svgEl('text', { x: x + 14, y: y + 4, 'font-size': 13, 'font-weight': 900, 'font-family': 'Unbounded, sans-serif', fill: INK }, document.createTextNode(`${title(p.mode)}${p.feasible ? '' : ' (misses)'}`)));
  }
  svg.append(svgEl('text', { x: (W + m.l) / 2, y: H - 6, 'text-anchor': 'middle', 'font-size': 14, 'font-family': 'Instrument Serif, serif', 'font-style': 'italic', fill: INK }, document.createTextNode('Transit time')), svgEl('text', { x: 14, y: H / 2, 'text-anchor': 'middle', 'font-size': 14, 'font-family': 'Instrument Serif, serif', 'font-style': 'italic', fill: INK, transform: `rotate(-90 14 ${H / 2})` }, document.createTextNode('Cost')));
  $('#plot').replaceChildren(svg);
  const sel = r.selected_route;
  $('#verdict').textContent = sel ? `${title(sel.mode)} wins on ${r.request.objective}: ${usd(sel.cost_usd)}, ${sel.eta_days} days.` : (r.nearest_miss ? `Nothing fits. ${r.nearest_miss.suggestion}` : r.reasoning);
  const tb = $('#table tbody'); tb.replaceChildren();
  for (const o of r.alternatives) tb.append(el('tr', {}, el('td', { text: title(o.mode) }), el('td', { class: 'num', text: usd(o.cost_usd) }), el('td', { class: 'num', text: o.eta_days == null ? 'n/a' : o.eta_days + ' d' }),
    el('td', { class: 'num', text: o.emissions_kg_co2e == null ? 'n/a' : o.emissions_kg_co2e + ' kg' }), el('td', { text: o.blocked ? o.violations[0] : o.risk.weather.level + ' weather' }), el('td', { text: sel && sel.mode === o.mode ? 'selected' : o.feasible ? 'feasible' : 'no' })));
}
async function run() {
  const mine = ++token; labels();
  try { const r = await api('ship', read()); if (mine === token) { draw(r); status('Live what-if. Nothing here is saved.'); } }
  catch (e) { if (mine === token) status(e.message); }
}
for (const i of ids) $('#' + i).addEventListener('input', () => { labels(); clearTimeout(timer); timer = setTimeout(run, 160); });
(async () => {
  const cities = await api('cities');
  for (const c of cities) for (const id of ['origin', 'destination']) $('#' + id).append(el('option', { value: c, text: title(c) }));
  const q = new URLSearchParams(location.search), defaults = { origin: 'dubai', destination: 'rotterdam', weight_kg: 500, budget_usd: 4000, deadline_days: 30, ship_month: new Date().getMonth() + 1, objective: 'cost' };
  for (const i of ids) $('#' + i).value = q.get(i) || defaults[i];
  run();
})();
