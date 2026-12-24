import unittest, tempfile, threading, json, urllib.request, urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer
from backend import server
from test_engine import BASE
class HTTPTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True);server.DB=Path(cls.temp.name)/'test.db';cls.http=ThreadingHTTPServer(('127.0.0.1',0),server.Handler);cls.thread=threading.Thread(target=cls.http.serve_forever,daemon=True);cls.thread.start();cls.url=f'http://127.0.0.1:{cls.http.server_port}'
 @classmethod
 def tearDownClass(cls):cls.http.shutdown();cls.http.server_close();cls.thread.join();cls.temp.cleanup()
 def request(self,path,data=None):
  req=urllib.request.Request(self.url+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'});return urllib.request.urlopen(req,timeout=5)
 def test_health(self):self.assertEqual(json.load(self.request('/api/health'))['status'],'ok')
 def test_page(self):self.assertIn(b'Shipment Agent',self.request('/').read())
 def test_plan_history(self):
  r=json.load(self.request('/api/ship',BASE));h=json.load(self.request('/api/history'));self.assertEqual(h[0]['id'],r['id'])
 def test_invalid(self):
  with self.assertRaises(urllib.error.HTTPError) as e:self.request('/api/ship',dict(BASE,weight_kg=-1))
  self.assertEqual(e.exception.code,422)
 def test_parse(self):self.assertEqual(json.load(self.request('/api/parse',{'raw_query':'500 kg from Dubai to Rotterdam for $4000 in 30 days'}))['origin'],'dubai')
 def test_missing(self):
  with self.assertRaises(urllib.error.HTTPError) as e:self.request('/missing')
  self.assertEqual(e.exception.code,404)

 def test_static_traversal_blocked(self):
  for p in ('/../backend/server.py', '/..%2fbackend/server.py', '/%2e%2e/backend/engine.py'):
   with self.assertRaises(urllib.error.HTTPError) as e:self.request(p)
   self.assertEqual(e.exception.code,404)
 def test_meta_and_catalog(self):
  self.assertEqual(json.load(self.request('/api/meta'))['version'],'3.1')
  cat=json.load(self.request('/api/catalog'));self.assertIn('dubai',cat);self.assertEqual(set(cat['dubai']),{'lat','lon','country','port','region'})
 def test_history_get_and_delete(self):
  r=json.load(self.request('/api/ship',BASE));one=json.load(self.request('/api/history/'+r['id']));self.assertEqual(one['id'],r['id'])
  req=urllib.request.Request(self.url+'/api/history/'+r['id'],method='DELETE');self.assertEqual(json.load(urllib.request.urlopen(req))['deleted'],1)
  with self.assertRaises(urllib.error.HTTPError) as e:self.request('/api/history/'+r['id'])
  self.assertEqual(e.exception.code,404)
 def test_ship_includes_trace(self):
  self.assertGreater(len(json.load(self.request('/api/ship',BASE))['agent_trace']),5)
