"""Regression tests written during the code review. Each one failed before its fix (see docs/REVIEW.md)."""
import http.client, json, sqlite3, tempfile, threading, time, unittest, urllib.error, urllib.request
from pathlib import Path
from http.server import ThreadingHTTPServer
from backend import server
from backend.engine import evaluate, parse
from backend.tools import Toolbox
from test_engine import BASE


class ServerCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); server.DB = Path(cls.temp.name) / 'r.db'
        cls.http = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler); cls.port = cls.http.server_port
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True); cls.thread.start()

    @classmethod
    def tearDownClass(cls): cls.http.shutdown(); cls.http.server_close(); cls.thread.join(); cls.temp.cleanup()

    def raw(self, method, path, headers=None, body=None):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5); c.request(method, path, body=body, headers=headers or {})
        r = c.getresponse(); data = r.read(); c.close(); return r, data


class SecurityTests(ServerCase):
    def test_foreign_host_header_is_rejected(self):      # DNS rebinding: a hostile site resolving to 127.0.0.1 must not read or delete history
        for path in ('/api/history', '/', '/api/meta'):
            r, _ = self.raw('GET', path, {'Host': 'evil.example'}); self.assertEqual(r.status, 403, path)
        r, _ = self.raw('DELETE', '/api/history/x', {'Host': 'evil.example:8000'}); self.assertEqual(r.status, 403)

    def test_local_host_names_still_work(self):
        for host in (f'127.0.0.1:{self.port}', f'localhost:{self.port}', '127.0.0.1'):
            r, _ = self.raw('GET', '/api/health', {'Host': host}); self.assertEqual(r.status, 200, host)

    def test_csp_blocks_base_tag_forms_and_plugins_and_referrer_leaks(self):
        r, _ = self.raw('GET', '/'); csp = r.getheader('Content-Security-Policy')
        for part in ("base-uri 'none'", "form-action 'self'", "object-src 'none'"): self.assertIn(part, csp)
        self.assertEqual(r.getheader('Referrer-Policy'), 'no-referrer')


class StaticCachingTests(ServerCase):
    def test_static_files_revalidate_with_etag_and_return_304(self):
        r, body = self.raw('GET', '/assets/scene-front.svg'); etag = r.getheader('ETag')
        self.assertTrue(etag); self.assertGreater(len(body), 10000); self.assertNotIn('no-store', r.getheader('Cache-Control'))
        r2, body2 = self.raw('GET', '/assets/scene-front.svg', {'If-None-Match': etag}); self.assertEqual((r2.status, body2), (304, b''))
        r3, _ = self.raw('GET', '/assets/scene-front.svg', {'If-None-Match': '"stale"'}); self.assertEqual(r3.status, 200)

    def test_api_responses_are_never_cached(self):
        r, _ = self.raw('GET', '/api/meta'); self.assertIn('no-store', r.getheader('Cache-Control'))


class HistoryTests(ServerCase):
    def seed(self, n):
        with server.connect() as c:
            for i in range(n):
                c.execute('INSERT OR REPLACE INTO plans VALUES (?,?,?)', (f'seed{i}', f'2026-01-01T00:{i // 60:02d}:{i % 60:02d}+00:00', json.dumps(evaluate(BASE, Toolbox(live=False)))))

    def setUp(self): self.seed(130)

    def test_history_is_summarised_and_not_capped_at_100(self):
        r, data = self.raw('GET', '/api/history'); rows = json.loads(data)
        self.assertEqual(len(rows), 130); self.assertNotIn('agent_trace', rows[0]['result']); self.assertIn('selected_route', rows[0]['result'])
        self.assertLess(len(data) / len(rows), 1500)                    # a full row is about 6 KB

    def test_full_history_is_still_available_for_export(self):
        r, data = self.raw('GET', '/api/history?full=1'); self.assertIn('agent_trace', json.loads(data)[0]['result'])

    def test_single_plan_stays_complete(self):
        r, data = self.raw('GET', '/api/history/seed0'); self.assertIn('agent_trace', json.loads(data)['result'])


class StorageFailureTests(ServerCase):
    def test_unwritable_database_gives_a_clean_500_not_a_dropped_connection(self):
        blocker = Path(self.temp.name) / 'file'; blocker.write_text('x'); old = server.DB; server.DB = blocker / 'sub' / 'x.db'
        try:
            body = json.dumps(BASE).encode(); r, data = self.raw('POST', '/api/ship', {'Content-Type': 'application/json', 'Content-Length': str(len(body))}, body)
            self.assertEqual(r.status, 500); self.assertIn('error', json.loads(data))
        finally: server.DB = old


class ParserTests(unittest.TestCase):
    def test_plural_and_alternative_weight_units(self):
        for unit in ('kg', 'kgs', 'kilos', 'kilograms', 'KG'): self.assertEqual(parse(f'ship 500 {unit} from dubai to rotterdam within 30 days for $4000')['weight_kg'], 500, unit)

    def test_hyphenated_and_week_deadlines(self):
        self.assertEqual(parse('500 kg dubai to rotterdam $4000 in a 30-day window')['deadline_days'], 30)
        self.assertEqual(parse('500 kg dubai to rotterdam $4000 within 2 weeks')['deadline_days'], 14)


class LiveWeatherResilienceTests(unittest.TestCase):
    def test_a_dead_network_is_tried_once_then_skipped(self):
        calls = []
        def dead(url): calls.append(url); time.sleep(.05); raise OSError('unreachable')
        tb = Toolbox(live=True, fetch=dead); t0 = time.time(); r = evaluate(BASE, tb); first = len(calls)
        self.assertEqual(first, 1); self.assertEqual(r['data_status'], 'offline_simulation')
        evaluate(BASE, tb); self.assertEqual(len(calls), first)          # circuit stays open: no new network attempts
        self.assertLess(time.time() - t0, 1)

    def test_circuit_closes_again_after_the_cool_down(self):
        calls = []
        def dead(url): calls.append(url); raise OSError('x')
        tb = Toolbox(live=True, fetch=dead); tb.weather('dubai', 'rotterdam', 'sea', 5); tb._down_until = time.time() - 1
        tb.weather('dubai', 'rotterdam', 'sea', 5); self.assertEqual(len(calls), 2)
