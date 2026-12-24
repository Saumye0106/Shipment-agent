"""Local-only HTTP service; standard library, no API keys or packages required."""
import json, os, sqlite3, uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .engine import evaluate, parse
from .catalog import CITIES

VERSION = '3.1'
ROOT = Path(__file__).resolve().parents[1]; FRONT = ROOT / 'frontend'
DB = Path(os.environ.get('SHIPMENT_DB', str(ROOT / 'data' / 'shipments.db')))
MIME = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
        '.svg': 'image/svg+xml', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.woff2': 'font/woff2', '.ico': 'image/x-icon'}
CSP = "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; font-src 'self'; base-uri 'none'; form-action 'self'; object-src 'none'; frame-ancestors 'none'"
LOCAL_HOSTS = {'localhost', '127.0.0.1', '[::1]'}   # anything else means DNS rebinding or a misrouted proxy
HISTORY_LIMIT = 500


def _init_db():
    """Create the DB schema once at startup. Safe to call repeatedly (IF NOT EXISTS)."""
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    try:
        c.execute('CREATE TABLE IF NOT EXISTS plans (id TEXT PRIMARY KEY, created TEXT, result TEXT)')
        c.commit()
    finally:
        c.close()


@contextmanager
def connect():
    """Yield an open SQLite connection and guarantee it is closed on exit.

    `sqlite3` as a context manager only wraps the transaction (commit/rollback),
    it does NOT close the connection — leaving it open leaks a file descriptor per
    request.  This wrapper adds the missing close() in a finally block.

    The table is created here (IF NOT EXISTS) so the first call always
    succeeds regardless of whether _init_db() ran at startup.
    """
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    try:
        c.execute('CREATE TABLE IF NOT EXISTS plans (id TEXT PRIMARY KEY, created TEXT, result TEXT)')
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def summary(result):
    """What the archive list needs; the full plan (trace, paths) is fetched by id."""
    sel = result['selected_route']
    return {'request': result['request'], 'status': result['status'], 'selected_route': sel and {k: sel[k] for k in ('mode', 'cost_usd', 'eta_days')}}


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, kind='application/json', cache='no-store', etag=None):
        body = json.dumps(data, allow_nan=False).encode() if kind == 'application/json' and not isinstance(data, bytes) else data
        self.send_response(status); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options', 'nosniff'); self.send_header('Cache-Control', cache); self.send_header('Referrer-Policy', 'no-referrer')
        if etag: self.send_header('ETag', etag)
        self.send_header('Content-Security-Policy', CSP); self.end_headers(); self.wfile.write(body)

    def guard(self, handler):
        host = (self.headers.get('Host') or '127.0.0.1').strip().lower()
        host = host[:host.index(']') + 1] if host.startswith('[') else host.split(':')[0]
        if host not in LOCAL_HOSTS: return self.send(403, {'error': 'Forbidden host'})
        try: handler()
        except (sqlite3.Error, OSError): self.send(500, {'error': 'Local storage unavailable'})

    def static(self, path):
        rel = path.strip('/') or 'index.html'
        if '.' not in rel.rsplit('/', 1)[-1]: rel += '.html'          # /planner -> planner.html
        target = (FRONT / rel).resolve()
        if FRONT.resolve() not in target.parents or not target.is_file(): return self.send(404, {'error': 'Not found'})
        st = target.stat(); etag = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
        if self.headers.get('If-None-Match') == etag:
            self.send_response(304)
            self.send_header('ETag', etag)
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        self.send(200, target.read_bytes(), MIME.get(target.suffix, 'application/octet-stream'), cache='no-cache', etag=etag)

    def do_GET(self): self.guard(self._get)
    def do_DELETE(self): self.guard(self._delete)
    def do_POST(self): self.guard(self._post)

    def _get(self):
        path = urlsplit(self.path).path
        if path == '/api/health': return self.send(200, {'status': 'ok'})
        if path == '/api/meta':
            return self.send(200, {'version': VERSION, 'live_weather': os.environ.get('SHIPMENT_LIVE') == '1', 'cities': len(CITIES),
                                   'attribution': 'Weather data by Open-Meteo.com (CC BY 4.0) when live mode is on'})
        if path == '/api/cities': return self.send(200, sorted(CITIES))
        if path == '/api/catalog':
            return self.send(200, {n: {'lat': p.lat, 'lon': p.lon, 'country': p.country, 'port': p.port, 'region': p.region} for n, p in sorted(CITIES.items())})
        if path == '/api/history':
            full = parse_qs(urlsplit(self.path).query).get('full') == ['1']
            with connect() as c: rows = c.execute('SELECT id,created,result FROM plans ORDER BY created DESC LIMIT ?', (HISTORY_LIMIT,)).fetchall()
            return self.send(200, [{'id': i, 'created': t, 'result': json.loads(r) if full else summary(json.loads(r))} for i, t, r in rows])
        if path.startswith('/api/history/'):
            with connect() as c: row = c.execute('SELECT id,created,result FROM plans WHERE id=?', (path.rsplit('/', 1)[1],)).fetchone()
            return self.send(200, {'id': row[0], 'created': row[1], 'result': json.loads(row[2])}) if row else self.send(404, {'error': 'Not found'})
        if path.startswith('/api/'): return self.send(404, {'error': 'Not found'})
        self.static(path)

    def _delete(self):
        path = urlsplit(self.path).path
        if not path.startswith('/api/history/'): return self.send(404, {'error': 'Not found'})
        with connect() as c: n = c.execute('DELETE FROM plans WHERE id=?', (path.rsplit('/', 1)[1],)).rowcount
        return self.send(200, {'deleted': n}) if n else self.send(404, {'error': 'Not found'})

    def _post(self):
        path = urlsplit(self.path).path
        if path not in ('/api/ship', '/api/parse'): return self.send(404, {'error': 'Not found'})
        if self.headers.get_content_type() != 'application/json': return self.send(415, {'error': 'JSON required'})
        try:
            n = int(self.headers.get('Content-Length', '0'))
            if not 0 < n <= 16384: return self.send(413, {'error': 'Invalid request size'})
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict): raise ValueError('Expected JSON object')
            if path == '/api/parse': return self.send(200, parse(data.get('raw_query')))
            save = data.pop('save', True)
            result = evaluate(data)
            if save is False: return self.send(200, {'id': None, **result})
            ident = str(uuid.uuid4()); now = datetime.now(timezone.utc).isoformat()
            with connect() as c: c.execute('INSERT INTO plans VALUES (?,?,?)', (ident, now, json.dumps(result, allow_nan=False)))
            return self.send(200, {'id': ident, **result})
        except (ValueError, TypeError, OverflowError) as e: return self.send(422, {'error': str(e)})
        except sqlite3.Error: return self.send(500, {'error': 'Local storage unavailable'})


if __name__ == '__main__':
    _init_db()
    port = int(os.environ.get('PORT', '8000')); print(f'Shipment Agent {VERSION}: http://127.0.0.1:{port}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
