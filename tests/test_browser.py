"""End-to-end browser tests (Playwright + Chromium). Skipped automatically if Playwright is not installed.
Setup: pip install -r requirements-dev.txt && playwright install chromium
Fails on any console error, which includes Content-Security-Policy violations."""
import tempfile, threading, unittest
from pathlib import Path
from http.server import ThreadingHTTPServer
from backend import server
try:
    from playwright.sync_api import sync_playwright, expect
except ImportError:
    sync_playwright = None
PAGES = ('/', '/planner', '/compare', '/archive', '/how-it-works')


def saved_rows():
    with server.connect() as c: return c.execute('SELECT id FROM plans').fetchall()


def scroll_through(pg):
    h = pg.evaluate('document.documentElement.scrollHeight')
    for y in range(0, h, 400): pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(60)
    pg.evaluate('window.scrollTo(0,0)')


@unittest.skipUnless(sync_playwright, 'playwright not installed')
class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(); server.DB = Path(cls.temp.name) / 'e2e.db'
        cls.http = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler); threading.Thread(target=cls.http.serve_forever, daemon=True).start()
        cls.url = f'http://127.0.0.1:{cls.http.server_port}'; cls.pw = sync_playwright().start(); cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop(); cls.http.shutdown(); cls.http.server_close(); cls.temp.cleanup()

    def page(self, **kw):
        ctx = self.browser.new_context(**{'viewport': {'width': 1280, 'height': 900}, **kw}); pg = ctx.new_page(); pg.errors = []
        pg.on('console', lambda m: pg.errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: pg.errors.append(str(e)))
        self.addCleanup(ctx.close); return pg

    def test_every_page_loads_clean(self):
        for path in PAGES:
            pg = self.page(); pg.goto(self.url + path); pg.wait_for_load_state('networkidle'); scroll_through(pg)
            self.assertEqual(pg.errors, [], path); self.assertTrue(pg.locator('h1').first.is_visible(), path)
            self.assertEqual(pg.locator('.site nav a[aria-current=page]').count(), 0 if path == '/' else 1, path)
            self.assertEqual(pg.locator('#mode-chip').text_content(), 'Offline models')

    def test_home_hero_is_alive(self):
        pg = self.page(); pg.goto(self.url + '/'); pg.wait_for_load_state('networkidle')
        self.assertGreater(pg.locator('.l1 .ch').count(), 5); expect(pg.locator('#livecap')).to_contain_text('days')
        for sel in ('.layer.back img', '.layer.front img'): self.assertTrue(pg.eval_on_selector(sel, 'i => i.complete && i.naturalWidth > 0'), sel)
        self.assertEqual(pg.locator('.l1').get_attribute('aria-label'), 'Every route weighed before the ship leaves.')
        expect(pg.locator('.cta .btn.ghost')).to_have_css('opacity', '1')              # regression: ghost button once inherited the numeral's opacity
        first = pg.locator('#ghost').text_content(); self.assertTrue(first.isdigit())

    def test_home_parallax_and_header_state(self):
        pg = self.page(); pg.goto(self.url + '/'); pg.wait_for_load_state('networkidle')
        pg.mouse.move(100, 100); pg.mouse.move(1100, 700, steps=6); pg.wait_for_timeout(700)
        self.assertNotEqual(pg.eval_on_selector('.layer.front', 'e => e.style.transform'), '')
        self.assertEqual(pg.eval_on_selector('#site', 'e => e.classList.contains("scrolled")'), False)
        pg.evaluate('window.scrollTo(0, 900)'); expect(pg.locator('#site')).to_have_class('site scrolled')

    def test_home_trace_streams_when_scrolled_into_view(self):
        pg = self.page(); pg.goto(self.url + '/'); pg.wait_for_load_state('networkidle')
        pg.locator('#home-trace').scroll_into_view_if_needed(); pg.wait_for_selector('#home-trace li:nth-child(12)', timeout=9000)

    def test_planner_full_flow(self):
        pg = self.page(); pg.goto(self.url + '/planner'); pg.wait_for_selector('#origin option[value=dubai]', state='attached')
        pg.fill('#query', 'ship 500 kg from dubai to rotterdam'); pg.click('#parse')
        expect(pg.locator('#status')).to_contain_text('budget'); expect(pg.locator('#budget_usd')).to_have_class('need'); expect(pg.locator('#weight_kg')).not_to_have_class('need')
        pg.fill('#query', 'ship 500 kg from dubai to rotterdam within 30 days for $4000'); pg.click('#parse'); expect(pg.locator('#status')).to_contain_text('filled')
        pg.click('#submit'); pg.wait_for_selector('.decision .big'); self.assertIn('Sea', pg.locator('.decision .big').text_content())
        pg.wait_for_selector('.trace li:nth-child(12)', timeout=9000); self.assertGreaterEqual(pg.locator('.mode').count(), 3); self.assertGreaterEqual(pg.locator('#chart .route.sel').count(), 1)
        self.assertTrue(pg.locator('#ghost').text_content().isdigit()); self.assertIn('/planner?id=', pg.url); self.assertEqual(pg.errors, [])

    def test_nearest_miss_and_apply(self):
        pg = self.page(); pg.goto(self.url + '/planner'); pg.wait_for_selector('#origin option[value=dubai]', state='attached')
        pg.fill('#budget_usd', '300'); pg.fill('#deadline_days', '5'); pg.click('#submit'); pg.wait_for_selector('.nm')
        self.assertIn('No route fits', pg.locator('.decision .big').text_content()); self.assertEqual(pg.locator('#ghost').text_content(), '?')
        pg.click('.nm button'); pg.wait_for_selector('.decision:not(.none)', timeout=9000); self.assertEqual(pg.errors, [])

    def test_archive_open_and_delete(self):
        pg = self.page(); pg.goto(self.url + '/planner'); pg.wait_for_selector('#origin option[value=dubai]', state='attached'); pg.click('#submit'); pg.wait_for_selector('.decision')
        pg.goto(self.url + '/archive'); pg.wait_for_selector('.row'); n = pg.locator('.row').count(); self.assertGreaterEqual(n, 1)
        self.assertTrue(pg.locator('#stats b').first.text_content().strip() != '')
        pg.fill('#filter', 'zzz'); self.assertIn('Nothing matches', pg.locator('#list').text_content()); pg.fill('#filter', '')
        pg.locator('.row .btn-delete').first.click(); pg.locator('.row .btn-delete').first.click(); expect(pg.locator('.row')).to_have_count(n - 1)

    def test_compare_what_if_changes_answer_and_never_saves(self):
        before = len(saved_rows()); pg = self.page(); pg.goto(self.url + '/compare?origin=dubai&destination=rotterdam'); expect(pg.locator('#verdict')).to_contain_text('wins')
        pg.fill('#deadline_days', '4'); pg.dispatch_event('#deadline_days', 'input'); expect(pg.locator('#verdict')).to_contain_text('Air wins')
        self.assertGreaterEqual(pg.locator('#plot circle').count(), 2); self.assertEqual(len(saved_rows()), before)

    def test_how_page_has_the_orbit_and_sources(self):
        pg = self.page(); pg.goto(self.url + '/how-it-works'); scroll_through(pg); pg.wait_for_timeout(300)
        self.assertGreaterEqual(pg.locator('svg.orbit .node').count(), 5); self.assertGreaterEqual(pg.locator('table tbody tr').count(), 5)

    def test_reduced_motion_is_static_and_complete(self):
        pg = self.page(reduced_motion='reduce'); pg.goto(self.url + '/'); pg.wait_for_load_state('networkidle')
        self.assertEqual(pg.locator('.ch').count(), 0); expect(pg.locator('.cap2')).to_have_css('opacity', '1'); self.assertEqual(pg.locator('.cursor-glow').count(), 0)
        pg.goto(self.url + '/planner'); pg.wait_for_selector('#origin option[value=dubai]', state='attached'); pg.click('#submit'); pg.wait_for_selector('.decision')
        self.assertGreaterEqual(pg.locator('.trace li').count(), 12); self.assertEqual(pg.locator('.draw').count(), 0)

    def test_mobile_has_no_horizontal_overflow_and_readable_nav(self):
        for path in PAGES:
            pg = self.page(viewport={'width': 375, 'height': 800}); pg.goto(self.url + path); pg.wait_for_load_state('networkidle'); scroll_through(pg)
            self.assertLessEqual(pg.evaluate('document.documentElement.scrollWidth'), 376, path)
            self.assertLessEqual(pg.eval_on_selector('.site nav', 'n => n.getBoundingClientRect().height'), 40, path)

    def test_controls_have_accessible_names(self):
        for path in ('/planner', '/compare', '/archive'):
            pg = self.page(); pg.goto(self.url + path); pg.wait_for_load_state('networkidle')
            bad = pg.evaluate("""() => [...document.querySelectorAll('input,select,textarea,button')].filter(e => !(e.labels && e.labels.length) && !e.textContent.trim() && !e.getAttribute('aria-label')).map(e => e.id)""")
            self.assertEqual(bad, [], path)

    def test_text_contrast_on_key_surfaces(self):
        def lum(rgb): r, g, b = [(c / 255) ** 2.2 for c in rgb]; return .2126 * r + .7152 * g + .0722 * b
        def ratio(a, b): hi, lo = sorted((lum(a), lum(b)), reverse=True); return (hi + .05) / (lo + .05)
        self.assertGreater(ratio((42, 15, 22), (255, 241, 244)), 7)      # ink on paper
        self.assertGreater(ratio((255, 255, 255), (36, 8, 16)), 7)       # white on dark glass
        self.assertGreater(ratio((255, 201, 214), (29, 7, 13)), 7)       # blush on shadow


@unittest.skipUnless(sync_playwright, 'playwright not installed')
class ReviewRegressionBrowserTests(unittest.TestCase):
    setUpClass, tearDownClass, page = BrowserTests.setUpClass.__func__, BrowserTests.tearDownClass.__func__, BrowserTests.page
    setUpClass = classmethod(setUpClass); tearDownClass = classmethod(tearDownClass)
    """Added in the code review. Each failed before its fix."""
    def test_heading_levels_never_skip(self):
        import json, urllib.request
        req = urllib.request.Request(self.url + '/api/ship', data=json.dumps({'origin': 'dubai', 'destination': 'rotterdam', 'weight_kg': 500, 'budget_usd': 4000, 'deadline_days': 30}).encode(), headers={'Content-Type': 'application/json'}); urllib.request.urlopen(req).read()
        for path in PAGES:
            pg = self.page(); pg.goto(self.url + path); pg.wait_for_load_state('networkidle'); scroll_through(pg)
            levels = pg.evaluate("[...document.querySelectorAll('h1,h2,h3,h4')].map(h => +h.tagName[1])")
            self.assertEqual(levels[0], 1, path); self.assertTrue(all(b - a <= 1 for a, b in zip(levels, levels[1:])), f'{path}: {levels}')

    def test_keyboard_focus_ring_is_visible_on_light_surfaces(self):
        def ratio(a, b):
            lum = lambda c: .2126 * (c[0] / 255) ** 2.2 + .7152 * (c[1] / 255) ** 2.2 + .0722 * (c[2] / 255) ** 2.2
            hi, lo = sorted((lum(a), lum(b)), reverse=True); return (hi + .05) / (lo + .05)
        rgb = lambda s: tuple(int(x) for x in s[s.index('(') + 1:s.index(')')].split(',')[:3])
        for path, light in (('/', (255, 241, 244)), ('/how-it-works', (255, 241, 244))):      # header links sit on the paper-coloured hero
            pg = self.page(); pg.goto(self.url + path); pg.wait_for_load_state('networkidle'); pg.keyboard.press('Tab'); pg.keyboard.press('Tab')
            ring = pg.eval_on_selector(':focus', 'e => getComputedStyle(e).outlineColor'); self.assertGreaterEqual(ratio(rgb(ring), light), 3, f'{path}: ring {ring}')
        pg = self.page(); pg.goto(self.url + '/planner'); pg.wait_for_selector('#origin option[value=dubai]', state='attached'); pg.click('#submit'); pg.wait_for_selector('.decision')
        pg.keyboard.press('Tab'); pg.focus('#export'); ring = pg.eval_on_selector('#export', 'e => getComputedStyle(e).outlineColor'); self.assertGreaterEqual(ratio(rgb(ring), (255, 248, 250)), 3, f'light panel: ring {ring}')

    def test_two_quick_chart_plots_never_stack_routes(self):
        pg = self.page(); pg.goto(self.url + '/planner'); pg.wait_for_load_state('networkidle')
        n = pg.evaluate("""async () => { const m = await import('/js/common.js'); const box = document.createElement('div'); document.body.append(box); const c = m.createChart(box);
          c.plot('dubai','rotterdam',[{mode:'sea',selected:true}],{animate:false}); c.plot('shanghai','los angeles',[{mode:'sea',selected:true}],{animate:false});
          await new Promise(r => setTimeout(r, 500)); return box.querySelectorAll('.port').length; }""")
        self.assertEqual(n, 2)

    def test_export_all_contains_full_plans_even_though_the_list_is_summarised(self):
        pg = self.page(); pg.goto(self.url + '/planner'); pg.wait_for_selector('#origin option[value=dubai]', state='attached'); pg.click('#submit'); pg.wait_for_selector('.decision')
        pg.goto(self.url + '/archive'); pg.wait_for_selector('.row')
        with pg.expect_download() as d: pg.click('#export-all')
        import json; rows = json.load(open(d.value.path())); self.assertIn('agent_trace', rows[0]['result'])
