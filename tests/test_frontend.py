"""Static checks that keep the pages compatible with the server's strict CSP and free of dead links."""
import re, unittest
from pathlib import Path
from html.parser import HTMLParser

FRONT = Path(__file__).resolve().parents[1] / 'frontend'
PAGES = sorted(FRONT.glob('*.html'))


class Scan(HTMLParser):
    def __init__(self): super().__init__(); self.problems, self.refs, self.ids, self.h1, self.imgs, self.inline = [], [], [], 0, [], False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'style' in a: self.problems.append('inline style attribute')
        if any(k.startswith('on') for k in a): self.problems.append('inline event handler')
        if tag == 'style': self.problems.append('<style> block')
        if tag == 'script': self.inline = 'src' not in a; self.refs.append(a.get('src'))
        if tag == 'link' and a.get('href'): self.refs.append(a['href'])
        if tag == 'a' and a.get('href', '').startswith('/'): self.refs.append(a['href'])
        if tag == 'h1': self.h1 += 1
        if tag == 'img': self.imgs.append(a)
        if 'id' in a: self.ids.append(a['id'])
    def handle_data(self, d):
        if self.inline and d.strip(): self.problems.append('inline script')
    def handle_endtag(self, tag):
        if tag == 'script': self.inline = False


class FrontendTests(unittest.TestCase):
    def scan(self, page):
        s = Scan(); s.feed(page.read_text()); return s

    def test_five_pages_exist(self):
        self.assertEqual({p.stem for p in PAGES}, {'index', 'planner', 'compare', 'archive', 'how-it-works'})

    def test_csp_clean(self):
        for p in PAGES: self.assertEqual(self.scan(p).problems, [], p.name)

    def test_local_references_resolve(self):
        for p in PAGES:
            for ref in filter(None, self.scan(p).refs):
                if ref.startswith('#') or ref.startswith('http'): continue
                path = ref.split('#')[0].split('?')[0]; rel = path.strip('/') or 'index'
                ok = (FRONT / rel).is_file() or (FRONT / (rel + '.html')).is_file()
                self.assertTrue(ok, f'{p.name}: dead reference {ref}')

    def test_one_h1_unique_ids_and_labelled_images(self):
        for p in PAGES:
            s = self.scan(p); self.assertEqual(s.h1, 1, p.name); self.assertEqual(len(s.ids), len(set(s.ids)), f'{p.name}: duplicate ids')
            self.assertTrue(all('alt' in i for i in s.imgs))

    def test_every_id_used_by_scripts_exists(self):
        for page, js in (('planner', 'planner'), ('compare', 'compare'), ('archive', 'archive'), ('index', 'home')):
            ids = set(self.scan(FRONT / f'{page}.html').ids); code = (FRONT / 'js' / f'{js}.js').read_text()
            used = set(re.findall(r"\$\('#([\w-]+)'\)", code)) | set(re.findall(r"getElementById\('([\w-]+)'\)", code))
            dynamic = {'chart'} if page == 'planner' else set()
            self.assertEqual(sorted(i for i in used - ids if i not in dynamic), [], f'{js}.js uses ids missing from {page}.html')

    def test_no_external_hosts(self):
        # Only scan the files the backend actually serves (frontend/*.html, *.css, js/*.js).
        # frontend/src/ is a React scaffold that is never served; excluding it avoids false positives.
        served_css = list(FRONT.glob('*.css'))
        served_js  = list((FRONT / 'js').glob('*.js'))
        served_html = list(FRONT.glob('*.html'))
        for f in served_html + served_css + served_js:
            hosts = re.findall(r'(?:src|href|url)\(?=?["\']?(https?://[^"\')\s]+)', f.read_text())
            self.assertEqual([h for h in hosts if 'open-meteo.com/"' not in h and h != 'https://open-meteo.com/'], [], f.name)

    def test_motion_respects_reduced_preference(self):
        for f in ('style.css', 'home.css', 'how.css', 'js/motion.js'): self.assertIn('prefers-reduced-motion', (FRONT / f).read_text(), f)

    def test_css_asset_urls_exist(self):
        for css in FRONT.glob('*.css'):
            for u in re.findall(r'url\((/assets/[^)\s]+)\)', css.read_text()): self.assertTrue((FRONT / u.lstrip('/')).is_file(), f'{css.name}: {u}')

    def test_page_transitions_declared(self):
        self.assertIn('@view-transition', (FRONT / 'style.css').read_text())

    def test_class_names_do_not_collide_between_layout_and_behaviour(self):
        # regression: .split (text effect) once collided with a grid layout class and broke the hero headline
        css = ''.join(p.read_text() for p in FRONT.glob('*.css'))
        self.assertIsNone(re.search(r'(^|\})\.split\s*\{', css)); self.assertIsNone(re.search(r'(^|\})\.ghost\s*\{', css))

    def test_every_bundled_font_family_has_a_licence(self):
        fonts = FRONT / 'assets' / 'fonts'
        for fam in ('unbounded', 'instrument-serif', 'plex-mono'): self.assertTrue(list(fonts.glob(f'LICENSE-{fam}*')), fam)
        self.assertEqual(sorted(p.suffix for p in fonts.glob('*.woff2'))[:1], ['.woff2'])

    def test_scene_assets_are_self_contained(self):
        # layers are loaded with <img>, so every url(#id) they use must be defined in the same file
        for svg in (FRONT / 'assets').glob('scene-*.svg'):
            s = svg.read_text(); used = set(re.findall(r'url\(#([\w-]+)\)', s)); defined = set(re.findall(r'id="([\w-]+)"', s))
            self.assertEqual(used - defined, set(), svg.name)
