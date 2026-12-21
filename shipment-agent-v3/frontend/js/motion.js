// Motion layer: letter rise, staggered reveals, cursor glow, depth parallax, count-up. Everything honours reduced motion.
export const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const fine = matchMedia('(pointer: fine)').matches;
const easeOut = t => 1 - Math.pow(1 - t, 4);

export function splitText(root = document) {
  if (reduced) return;
  let base = 200;
  root.querySelectorAll('.split').forEach(el => {
    const text = el.textContent.trim(), words = text.split(/\s+/); let i = 0;
    el.replaceChildren();
    words.forEach((w, wi) => {
      if (wi) el.append(' ');
      const word = document.createElement('span'); word.className = 'w'; word.setAttribute('aria-hidden', 'true');
      for (const c of w) { const s = document.createElement('span'); s.className = 'ch'; s.textContent = c; s.style.setProperty('--i', i++); s.style.setProperty('--d', base + 'ms'); word.append(s); }
      el.append(word);
    });
    base += Math.round(text.length * 36 * .55);
  });
}

export function initReveal() {
  const els = [...document.querySelectorAll('.rv')];
  if (!els.length) return;
  if (reduced || !('IntersectionObserver' in window)) { els.forEach(e => e.classList.add('in')); return; }
  const io = new IntersectionObserver(entries => {
    entries.filter(e => e.isIntersecting).forEach((e, i) => { e.target.style.setProperty('--i', i); e.target.classList.add('in'); io.unobserve(e.target); });
  }, { threshold: .1, rootMargin: '0px 0px -5% 0px' });
  els.forEach(e => io.observe(e));
}

export function initHeader() {
  const h = document.getElementById('site'); if (!h) return;
  const f = () => h.classList.toggle('scrolled', scrollY > 40); f(); addEventListener('scroll', f, { passive: true });
}

/** Cursor light + depth parallax for [data-depth] layers. Transform-only, loop idles when nothing moves. */
export function initPointer() {
  if (reduced || !fine) return;
  const glow = document.createElement('div'); glow.className = 'cursor-glow'; glow.setAttribute('aria-hidden', 'true'); document.body.append(glow);
  const layers = [...document.querySelectorAll('[data-depth]')];
  let tx = innerWidth / 2, ty = innerHeight / 2, x = tx, y = ty, running = false, lastScroll = scrollY;
  const loop = () => {
    x += (tx - x) * .08; y += (ty - y) * .08;
    glow.style.setProperty('--x', x.toFixed(1) + 'px'); glow.style.setProperty('--y', y.toFixed(1) + 'px');
    const nx = (x / innerWidth - .5) * 2, ny = (y / innerHeight - .5) * 2, s = scrollY;
    for (const l of layers) { const d = +l.dataset.depth; l.style.transform = `translate3d(${(-nx * d * 12).toFixed(2)}px,${(-ny * d * 7 - s * d * .05).toFixed(2)}px,0)`; }
    if (Math.abs(tx - x) > .3 || Math.abs(ty - y) > .3 || s !== lastScroll) { lastScroll = s; requestAnimationFrame(loop); } else running = false;
  };
  const kick = () => { if (!running) { running = true; requestAnimationFrame(loop); } };
  addEventListener('pointermove', e => { tx = e.clientX; ty = e.clientY; glow.classList.add('on'); kick(); }, { passive: true });
  addEventListener('scroll', kick, { passive: true });
  document.documentElement.addEventListener('pointerleave', () => glow.classList.remove('on'));
}

export function countTo(el, to, { dec = 0, prefix = '', suffix = '', ms = 900, from = 0 } = {}) {
  const fmt = v => prefix + v.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }) + suffix;
  if (reduced) { el.textContent = fmt(to); return; }
  const t0 = performance.now();
  const step = now => { const t = Math.min(1, (now - t0) / ms); el.textContent = fmt(from + (to - from) * easeOut(t)); if (t < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
}

export function initMotion() { initHeader(); splitText(); initReveal(); initPointer(); }
