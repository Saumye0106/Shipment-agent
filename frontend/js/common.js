// Shared helpers: API, DOM, nautical-chart component. No dependencies; CSP-safe (no inline styles/scripts).
import { reduced, initMotion } from './motion.js';
export { reduced };
export const $ = (sel, root = document) => root.querySelector(sel);
export const sleep = ms => new Promise(r => setTimeout(r, ms));
export const title = s => String(s).replace(/\b\w/g, c => c.toUpperCase());
export const usd = x => x == null ? 'n/a' : new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(x);
export const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

export async function api(path, data, method, signal) {
  const opt = data === undefined ? { method: method || 'GET', signal } : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data), signal };
  const res = await fetch('/api/' + path, opt);
  const body = await res.json();
  if (!res.ok) throw new Error(body.error || 'Request failed');
  return body;
}

export function el(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? '' : v);
  }
  e.append(...kids.flat().filter(x => x != null && x !== false)); return e;
}
const NS = 'http://www.w3.org/2000/svg';
export function svgEl(tag, attrs = {}, ...kids) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  e.append(...kids.flat().filter(Boolean)); return e;
}

// ---- chrome: nav state, data-mode chip -------------------------------------
export async function initChrome() {
  initMotion();
  const here = location.pathname.replace(/\/$/, '') || '/';
  document.querySelectorAll('.site nav a').forEach(a => { if (a.getAttribute('href') === here || (here === '/index.html' && a.getAttribute('href') === '/')) a.setAttribute('aria-current', 'page'); });
  const chip = $('#mode-chip');
  try {
    const meta = await api('meta');
    chip.textContent = meta.live_weather ? 'Live weather on' : 'Offline models';
    chip.classList.toggle('live', meta.live_weather);
    chip.title = meta.live_weather ? 'Weather from Open-Meteo.com (CC BY 4.0)' : 'Weather, congestion and rates come from built-in models';
  } catch { chip.textContent = 'Server unreachable'; }
}

// ---- Mercator chart (matches tools/build_chart.py) --------------------------
const W = 1000, LAT_MAX = 80, LAT_MIN = -58;
const my = lat => Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360)) * W / (2 * Math.PI);
export const CH = my(LAT_MAX) - my(LAT_MIN);
export const project = (lon, lat) => [(lon + 180) * W / 360, my(LAT_MAX) - my(Math.max(LAT_MIN, Math.min(LAT_MAX, lat)))];
const BEND = { air: .26, sea: .09, road: .035, intermodal: .12 };

function polyPaths(latlons) {           // sea network path; unwrap longitude so Pacific routes cross the edge cleanly
  const pts = []; let prev = null;
  for (const [lat, lon] of latlons) {
    let [x, y] = project(lon, lat);
    if (prev !== null) { while (x - prev > W / 2) x -= W; while (prev - x > W / 2) x += W; }
    pts.push([x, y]); prev = x;
  }
  const d = 'M' + pts.map(p => `${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join('L'), xs = pts.map(p => p[0]), out = [{ d, shift: 0 }];
  if (Math.max(...xs) > W) out.push({ d, shift: -W }); else if (Math.min(...xs) < 0) out.push({ d, shift: W });
  return out;
}

let catalogP;
export const loadCatalog = () => catalogP ||= api('catalog');

function routePaths(p1, p2, bend) {
  let [x1, y1] = p1, [x2, y2] = p2, wrap = 0;
  if (Math.abs(x2 - x1) > W / 2) { wrap = x2 > x1 ? -W : W; x2 += wrap; }       // go the short way across the antimeridian
  const mx = (x1 + x2) / 2, my_ = (y1 + y2) / 2, dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1;
  let nx = -dy / len, ny = dx / len; if (ny > 0) { nx = -nx; ny = -ny; }          // bow upward
  const d = `M${x1.toFixed(1)} ${y1.toFixed(1)}Q${(mx + nx * len * bend).toFixed(1)} ${(my_ + ny * len * bend).toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`;
  return wrap ? [{ d, shift: 0 }, { d, shift: -wrap }] : [{ d, shift: 0 }];
}

export function createChart(box) {
  box.classList.add('chart');
  const svg = svgEl('svg', { viewBox: `0 0 ${W} ${CH.toFixed(1)}`, class: 'chart-overlay', 'aria-hidden': 'true' });
  const grat = svgEl('g');
  for (let lon = -150; lon <= 150; lon += 30) { const [x] = project(lon, 0); grat.append(svgEl('path', { class: 'grat', d: `M${x} 0V${CH}` }), svgEl('text', { class: 'grat-label', x: x + 2, y: CH - 3 }, Object.assign(document.createTextNode(`${Math.abs(lon)}°${lon < 0 ? 'W' : lon > 0 ? 'E' : ''}`))));}
  for (const lat of [60, 30, 0, -30]) { const [, y] = project(0, lat); grat.append(svgEl('path', { class: 'grat', d: `M0 ${y}H${W}` }), svgEl('text', { class: 'grat-label', x: 3, y: y - 2 }, document.createTextNode(`${Math.abs(lat)}°${lat < 0 ? 'S' : lat > 0 ? 'N' : ''}`))); }
  const layer = svgEl('g');
  svg.append(grat, layer);
  box.append(el('img', { src: '/assets/chart-land.svg', alt: '', width: W, height: Math.round(CH) }), svg);
  let raf = 0, seq = 0;

  return {
    /** options: [{mode, selected, path?}]. Sea uses the network path; air and road are schematic arcs. */
    async plot(origin, destination, options, { animate = true } = {}) {
      cancelAnimationFrame(raf); layer.replaceChildren(); const mine = ++seq;
      const cat = await loadCatalog(), a = cat[origin], b = cat[destination];
      if (!a || !b || mine !== seq) return;               // a newer plot() call owns the layer
      const p1 = project(a.lon, a.lat), p2 = project(b.lon, b.lat), copies = [];
      for (const o of [...options].sort((x, y) => (x.selected ? 1 : 0) - (y.selected ? 1 : 0))) {
        for (const { d, shift } of (o.path ? polyPaths(o.path) : routePaths(p1, p2, BEND[o.mode]))) {
          const path = svgEl('path', { d, class: `route route-${o.mode}${o.selected ? ' sel' : ''}`, pathLength: 1 });
          if (shift) path.setAttribute('transform', `translate(${shift} 0)`);
          if (o.selected && animate && !reduced) path.classList.add('draw');
          layer.append(path); if (o.selected) copies.push({ path, shift });
        }
      }
      for (const [city, p] of [[origin, p1], [destination, p2]]) {
        const label = svgEl('text', { class: 'port-label', x: p[0] + 8, y: p[1] - 8 }, document.createTextNode(title(city)));
        layer.append(svgEl('circle', { class: 'port', cx: p[0], cy: p[1], r: 4.5 }), label);
        if (p[0] > W - 80) label.setAttribute('x', p[0] - 8), label.setAttribute('text-anchor', 'end');
      }
      if (animate && !reduced && copies.length) {
        const ships = copies.map(() => layer.appendChild(svgEl('circle', { class: 'ship', r: 5, cx: -20, cy: -20 })));
        const t0 = performance.now() + 250, dur = 2600;
        const tick = now => {
          const t = Math.min(1, Math.max(0, (now - t0) / dur)), e = 1 - Math.pow(1 - t, 3);
          copies.forEach(({ path, shift }, i) => { const pt = path.getPointAtLength(path.getTotalLength() * e); ships[i].setAttribute('cx', pt.x + shift); ships[i].setAttribute('cy', pt.y); });
          if (t < 1) raf = requestAnimationFrame(tick);
        };
        raf = requestAnimationFrame(tick);
      }
    },
    clear() { cancelAnimationFrame(raf); layer.replaceChildren(); },
  };
}

// ---- agent trace: streams steps like a console, honours reduced motion -------
export async function streamTrace(list, steps, { speed = 150, signal = { skip: false } } = {}) {
  list.replaceChildren();
  for (let i = 0; i < steps.length; i++) {
    const s = steps[i];
    const li = el('li', { class: i === steps.length - 1 ? 'last' : '' }, el('div', { class: 'act', text: `${s.step}. ${s.action}` }), el('div', { class: 'th', text: s.thought }), el('div', { class: 'ob', text: s.observation }));
    list.append(li);
    if (!reduced && !signal.skip) await sleep(speed);
  }
}
