import { api, $, el, usd, title, initChrome } from './common.js';
import { countTo } from './motion.js';
initChrome();
let rows = [], firstStats = true;
const fmt = iso => new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });

function stats() {
  const ok = rows.filter(r => r.result.selected_route), modes = {};
  ok.forEach(r => { modes[r.result.selected_route.mode] = (modes[r.result.selected_route.mode] || 0) + 1; });
  const top = Object.entries(modes).sort((a, b) => b[1] - a[1])[0], pct = rows.length ? Math.round(100 * ok.length / rows.length) : null;
  const cells = [['plans saved', rows.length, v => v], ['found a route', pct, v => v + '%'], ['most chosen mode', top ? title(top[0]) : null, null]];
  $('#stats').replaceChildren(...cells.map(([label, val, f]) => {
    const b = el('b', { text: val == null ? 'n/a' : f ? f(val) : val });
    if (firstStats && typeof val === 'number') countTo(b, val, { suffix: label === 'found a route' ? '%' : '', ms: 1000 });
    return el('div', {}, b, label);
  }));
  firstStats = false;
}
function list() {
  const q = $('#filter').value.trim().toLowerCase(), st = $('#state').value, box = $('#list'); box.replaceChildren();
  const shown = rows.filter(r => (!st || (st === 'ok') === !!r.result.selected_route) && (!q || `${r.result.request.origin} ${r.result.request.destination}`.includes(q)));
  if (!shown.length) { box.append(el('div', { class: 'empty' }, el('h3', { text: rows.length ? 'Nothing matches' : 'No plans yet' }), el('p', { text: rows.length ? 'Try a different filter.' : 'Evaluate a shipment in the planner and it will appear here.' }), rows.length ? null : el('a', { class: 'btn', href: '/planner', text: 'Open the planner' }))); return; }
  shown.forEach((r, i) => {
    const req = r.result.request, s = r.result.selected_route;
    const del = el('button', { class: 'btn small ghost btn-delete', type: 'button', text: 'Delete' });
    del.addEventListener('click', async () => {
      if (del.dataset.armed) { await api('history/' + r.id, undefined, 'DELETE'); rows = rows.filter(x => x.id !== r.id); stats(); list(); return; }
      del.dataset.armed = 1; del.textContent = 'Confirm delete'; setTimeout(() => { del.textContent = 'Delete'; delete del.dataset.armed; }, 3000);
    });
    // Task 10: copy-link button
    const copyBtn = el('button', { class: 'btn small ghost', type: 'button', text: 'Copy link', 'aria-label': 'Copy link to this plan' });
    copyBtn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(location.origin + '/planner?id=' + r.id);
        copyBtn.textContent = 'Copied!';
        copyBtn.setAttribute('aria-label', 'Link copied to clipboard');
        setTimeout(() => { copyBtn.textContent = 'Copy link'; copyBtn.setAttribute('aria-label', 'Copy link to this plan'); }, 1500);
      } catch { copyBtn.textContent = 'Copy failed'; setTimeout(() => { copyBtn.textContent = 'Copy link'; }, 1500); }
    });
    const row = el('div', { class: 'row' },
      el('div', {}, el('h3', { text: `${title(req.origin)} to ${title(req.destination)}` }), el('div', { class: 'meta', text: `${req.weight_kg} kg · ${usd(req.budget_usd)} budget · ${req.deadline_days} days · ${fmt(r.created)}` })),
      s ? el('span', { class: 'tag ok', text: `${s.mode} · ${usd(s.cost_usd)} · ${s.eta_days} d` }) : el('span', { class: 'tag bad', text: 'no feasible route' }),
      el('div', { class: 'acts', role: 'status', 'aria-live': 'polite' }, el('a', { class: 'btn small', href: '/planner?id=' + r.id, text: 'Open' }), copyBtn, del));
    row.style.setProperty('--i', Math.min(i, 8)); row.classList.add('rv', 'in'); box.append(row);
  });
}
$('#filter').addEventListener('input', list); $('#state').addEventListener('change', list);
$('#export-all').addEventListener('click', async () => { const full = await api('history?full=1'); const url = URL.createObjectURL(new Blob([JSON.stringify(full, null, 2)], { type: 'application/json' })); el('a', { href: url, download: 'shipment-archive.json' }).click(); setTimeout(() => URL.revokeObjectURL(url), 1000); });
(async () => { try { rows = await api('history'); stats(); list(); } catch (e) { $('#list').textContent = e.message; } })();
