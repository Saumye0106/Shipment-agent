import { api, $, el, usd, title, createChart, streamTrace, initChrome, reduced } from './common.js';
import { countTo } from './motion.js';
initChrome();
const F = ['origin', 'destination', 'weight_kg', 'volume_m3', 'budget_usd', 'deadline_days', 'cargo', 'objective', 'ship_month'];
const NUM = new Set(['weight_kg', 'volume_m3', 'budget_usd', 'deadline_days', 'ship_month']);
const chart = createChart($('#chart')); let current = null, runId = 0;
const status = msg => { $('#status').textContent = msg; };
const SLICES = { cost: ['freight', 'fuel_surcharge', 'handling', 'insurance_allowance'], eta: ['transit', 'handling_buffer', 'congestion', 'weather'] };
const plotOpts = (r, sel) => r.alternatives.filter(o => !o.blocked).map(o => ({ mode: o.mode, path: o.path, selected: sel && o.mode === sel.mode }));

// AbortController for in-flight /api/ship requests.
// If the user submits while one is already running, the previous fetch is
// cancelled so it cannot race the new one or write a stale result to the DB.
let _shipAbort = null;

function stack(parts, keys, unit) {
  const total = keys.reduce((s, k) => s + (parts[k] || 0), 0) || 1, bar = el('div', { class: 'stack', role: 'img', 'aria-label': keys.map(k => `${k.replaceAll('_', ' ')} ${parts[k]}`).join(', ') });
  for (const k of keys) { const i = el('i'); i.style.setProperty('--w', '0%'); bar.append(i); requestAnimationFrame(() => requestAnimationFrame(() => i.style.setProperty('--w', (100 * (parts[k] || 0) / total).toFixed(1) + '%'))); }
  return [bar, el('div', { class: 'legend' }, keys.map(k => el('span', { text: `${k.replaceAll('_', ' ')} ${unit === '$' ? usd(parts[k]) : parts[k] + ' d'}` })))];
}

// Task 6: render a horizontal leg timeline
function renderLegTimeline(legs) {
  if (!legs || !legs.length) return null;
  const total = legs.reduce((s, l) => s + (l.eta_days || 0), 0) || 1;
  const wrap = el('div', { class: 'leg-timeline', role: 'img', 'aria-label': 'Route leg breakdown: ' + legs.map(l => `${l.mode} ${l.eta_days}d`).join(', ') });
  for (const leg of legs) {
    const seg = el('div', { class: `leg-seg leg-${leg.mode}` });
    seg.style.setProperty('--w', '0%');
    const lbl = el('span', { class: 'leg-label', text: `${leg.mode}: ${title(leg.origin)} → ${title(leg.destination)}, ${leg.eta_days}d, ${usd(leg.cost_usd)}` });
    seg.append(lbl);
    wrap.append(seg);
    requestAnimationFrame(() => requestAnimationFrame(() =>
      seg.style.setProperty('--w', (100 * (leg.eta_days || 0) / total).toFixed(1) + '%')
    ));
  }
  return wrap;
}

function modeCard(o, selected) {
  const card = el('article', { class: `mode${selected ? ' sel' : ''}${o.blocked ? ' off' : ''}` });
  card.append(el('header', {}, el('h3', { text: o.mode }), el('span', { class: `tag ${o.feasible ? 'ok' : 'bad'}`, text: selected ? 'selected' : o.feasible ? 'feasible' : o.blocked ? 'not available' : 'misses limits' })));
  if (o.blocked) { card.append(el('p', { class: 'small', text: o.violations.join('. ') + '.' })); return card; }
  // Use dynamic breakdown keys — intermodal uses different keys than air/sea/road
  const costKeys = o.mode === 'intermodal' ? Object.keys(o.cost_breakdown) : SLICES.cost;
  const etaKeys  = o.mode === 'intermodal' ? Object.keys(o.eta_breakdown)  : SLICES.eta;
  card.append(el('div', { class: 'readouts' }, el('div', {}, 'Cost', el('b', { text: usd(o.cost_usd) })), el('div', {}, 'Transit', el('b', { text: o.eta_days + ' d' })), el('div', {}, 'CO₂e', el('b', { text: o.emissions_kg_co2e + ' kg' }))),
    ...stack(o.cost_breakdown, costKeys, '$'), ...stack(o.eta_breakdown, etaKeys, 'd'),
    el('p', { class: 'small' }, el('span', { class: `tag ${o.risk.weather.level}`, text: `weather ${o.risk.weather.level}` }), ' ', o.risk.weather.reasons.join('; '), ' ', el('span', { text: `(${o.risk.weather.source})` })));
  if (o.violations.length) card.append(el('p', { class: 'small', text: `${o.violations.join(' and ')}: over budget by ${usd(o.gap.budget_over_usd)}, late by ${o.gap.deadline_over_days} days.` }));
  return card;
}
function setGhost(text) { const g = $('#ghost'); g.textContent = text; }

async function render(r, { stream = true } = {}) {
  current = r; const my = ++runId, sel = r.selected_route, out = $('#result'); out.replaceChildren(); $('#export').disabled = false;
  const dec = el('div', { class: `decision${sel ? '' : ' none'}` });
  if (sel) {
    const cost = el('small', { class: 'num', text: usd(sel.cost_usd) }), days = el('b', { text: sel.eta_days + ' days' });
    dec.append(el('p', { class: 'big' }, title(sel.mode), cost), el('p', { text: r.reasoning }),
      el('div', { class: 'readouts' }, el('div', {}, 'Transit', days), el('div', {}, 'Distance', el('b', { text: sel.distance_km.toLocaleString() + ' km' })), el('div', {}, 'Data', el('b', { text: r.data_status === 'partial_live' ? 'part live' : 'modelled' }))));
    countTo(cost, sel.cost_usd, { dec: 2, prefix: '$', ms: 900 }); countTo(days, sel.eta_days, { dec: 1, suffix: ' days', ms: 900 }); setGhost(Math.round(sel.eta_days));
    // Task 6: leg timeline under the decision heading
    const selOpt = r.alternatives.find(o => o.mode === sel.mode);
    if (selOpt && selOpt.legs && selOpt.legs.length) {
      const timeline = renderLegTimeline(selOpt.legs);
      if (timeline) dec.append(timeline);
    }
  } else { dec.append(el('p', { class: 'big', text: 'No route fits' }), el('p', { text: r.reasoning })); setGhost('?'); }
  out.append(dec);
  if (r.nearest_miss) {
    const nm = r.nearest_miss, apply = el('button', { class: 'btn small', type: 'button', text: 'Apply and re-run' });
    apply.addEventListener('click', () => { $('#budget_usd').value = Math.ceil(r.request.budget_usd + nm.gap.budget_over_usd); $('#deadline_days').value = Math.ceil(r.request.deadline_days + nm.gap.deadline_over_days); $('#plan').requestSubmit(); });
    out.append(el('div', { class: 'nm' }, el('b', { text: `Closest miss: ${nm.mode}` }), el('p', { text: nm.suggestion }), apply));
  }
  out.append(el('div', { class: 'modes' }, r.alternatives.map(o => modeCard(o, sel && o.mode === sel.mode))));
  out.append(el('h2', { text: 'Risk and evidence' }), el('ul', {}, r.risk_flags.map(f => el('li', { text: f }))));
  const list = el('ol', { class: 'trace cursor', 'aria-label': 'Agent trace' }), skip = el('button', { class: 'btn small ghost', type: 'button', text: 'Skip animation' }), signal = { skip: !stream };
  skip.addEventListener('click', () => { signal.skip = true; });
  out.append(el('div', { class: 'bar' }, el('h2', { text: 'How the agent decided' }), stream && !reduced ? skip : null), list);
  chart.plot(r.request.origin, r.request.destination, plotOpts(r, sel), { animate: stream });
  await streamTrace(list, r.agent_trace, { speed: 170, signal }); if (my === runId) list.classList.remove('cursor'); skip.remove();
}
const read = () => {
  const out = {};
  for (const f of F) {
    if (NUM.has(f)) {
      const raw = $('#' + f).value;
      // Guard: empty string → null; avoids Number('') === 0 which the backend rejects
      out[f] = raw === '' ? null : Number(raw);
    } else {
      out[f] = $('#' + f).value;
    }
  }
  // Drop ship_month only when it is genuinely absent (null), not when it is 0
  if (out.ship_month == null) delete out.ship_month;
  return out;
};
const fill = r => { for (const f of F) if (r[f] !== undefined) $('#' + f).value = r[f] ?? ''; };

$('#parse').addEventListener('click', async () => {
  document.querySelectorAll('.need').forEach(n => n.classList.remove('need'));
  try {
    const r = await api('parse', { raw_query: $('#query').value }); fill(r);
    r.missing.forEach(f => $('#' + f).classList.add('need'));
    status(r.clarification || 'Fields filled. Check them, then evaluate.');
    if (r.missing.length) $('#' + r.missing[0]).focus();
  } catch (e) { status(e.message); }
});
$('#plan').addEventListener('submit', async e => {
  e.preventDefault();
  // Cancel any previous in-flight request before starting a new one.
  if (_shipAbort) { _shipAbort.abort(); }
  _shipAbort = new AbortController();
  const signal = _shipAbort.signal;
  $('#submit').disabled = true; status('Evaluating…');
  try {
    const r = await api('ship', read(), undefined, signal);
    if (signal.aborted) return;                       // a newer submit overtook us
    history.replaceState(null, '', '/planner?id=' + r.id); await render(r); status('Saved to your archive.');
  } catch (err) {
    if (err.name === 'AbortError') return;            // silently ignore cancelled requests
    status(err.message);
  } finally { $('#submit').disabled = false; }
});
$('#export').addEventListener('click', () => {
  if (!current) return; const url = URL.createObjectURL(new Blob([JSON.stringify(current, null, 2)], { type: 'application/json' }));
  el('a', { href: url, download: 'shipment-plan.json' }).click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
});
$('#whatif').addEventListener('click', () => { location.href = '/compare?' + new URLSearchParams(read()); });
(async () => {
  try {
    for (const city of await api('cities')) for (const id of ['origin', 'destination']) $('#' + id).append(el('option', { value: city, text: title(city) }));
    $('#origin').value = 'dubai'; $('#destination').value = 'rotterdam';
    const q = new URLSearchParams(location.search);
    if (q.get('id')) { const row = await api('history/' + q.get('id')); fill(row.result.request); await render(row.result, { stream: false }); status('Loaded from your archive.'); }
    else chart.plot('dubai', 'rotterdam', [], { animate: false });
  } catch (e) { status(e.message); }
})();
