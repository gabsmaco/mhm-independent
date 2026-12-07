"""Local web UI server: loopback only, GET only, fixed static allowlist, strict headers, clean JSON errors."""
import http.client, json, tempfile, threading, unittest
from pathlib import Path
import demo_data
from webui import server

class Srv(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.db = Path(cls.tmp.name) / 'demo.sqlite'; demo_data.build(cls.db, days=4, samples=1024)
        cls.httpd = server.make_server(cls.db, port=0); cls.port = cls.httpd.server_port
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True); cls.thread.start()
    @classmethod
    def tearDownClass(cls): cls.httpd.shutdown(); cls.httpd.server_close(); cls.tmp.cleanup()

    def get(self, path, host=None, method='GET', body=None):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=10)
        c.putrequest(method, path, skip_host=True); c.putheader('Host', host or f'127.0.0.1:{self.port}')
        if body is not None: c.putheader('Content-Length', str(len(body)))
        c.endheaders(body)
        r = c.getresponse(); data = r.read(); c.close(); return r.status, dict(r.getheaders()), data

    def test_binds_loopback_only(self): self.assertEqual(self.httpd.server_address[0], '127.0.0.1')

    def test_index_and_assets_with_strict_headers(self):
        for path, ctype in (('/', 'text/html'), ('/app.js', 'text/javascript'), ('/app.css', 'text/css')):
            with self.subTest(path):
                st, h, body = self.get(path); self.assertEqual(st, 200); self.assertTrue(h['Content-Type'].startswith(ctype)); self.assertTrue(body)
                self.assertIn("default-src 'none'", h['Content-Security-Policy']); self.assertNotIn('unsafe', h['Content-Security-Policy'])
                self.assertEqual(h['X-Content-Type-Options'], 'nosniff'); self.assertEqual(h['Cache-Control'], 'no-store')

    def test_page_has_no_external_resources(self):
        _, _, html = self.get('/'); _, _, js = self.get('/app.js'); _, _, css = self.get('/app.css')
        for blob in (html, js, css): self.assertNotIn(b'http://', blob.replace(b'http://127.0.0.1', b'')); self.assertNotIn(b'https://', blob)

    def test_host_header_is_checked(self):
        for host in ('evil.example', '127.0.0.1:1', 'localhost'):
            with self.subTest(host): self.assertEqual(self.get('/api/tree?origin=synthetic', host=host)[0], 403)
        self.assertEqual(self.get('/api/tree?origin=synthetic', host=f'localhost:{self.port}')[0], 200)

    def test_only_get(self):
        for m in ('POST', 'PUT', 'DELETE'): self.assertEqual(self.get('/api/tree?origin=synthetic', method=m, body=b'x' if m != 'DELETE' else None)[0], 405)

    def test_static_allowlist_blocks_traversal(self):
        for p in ('/../server.py', '/..%2fserver.py', '/static/app.js', '/index.html', '/%2e%2e/api.py', '/app.js/../../mhm.py'):
            with self.subTest(p): self.assertEqual(self.get(p)[0], 404)

    def test_api_roundtrip_and_origin_required(self):
        st, _, b = self.get('/api/tree?origin=synthetic'); t = json.loads(b); self.assertEqual((st, t['origin']), (200, 'synthetic')); self.assertEqual(len(t['items']), 6)
        a, p = demo_data.FAULT_POINT
        st, _, b = self.get(f'/api/trend?origin=synthetic&asset={a}&point={p}&unit=mm%2Fs&warning=3&danger=5'); rows = json.loads(b)['rows']; self.assertEqual(rows[-1]['alarm'], 'CRITICO')
        mid = rows[0]['id']
        self.assertEqual(json.loads(self.get(f'/api/waveform?origin=synthetic&id={mid}&points=100')[2])['samples'], 1024)
        s = json.loads(self.get(f'/api/spectrum?origin=synthetic&id={mid}&window=flattop&points=100')[2]); self.assertEqual(s['window'], 'flattop'); self.assertIn('FFT janela flattop', s['label'])
        self.assertEqual(self.get('/api/tree')[0], 400)                       # origin is mandatory: never guess synthetic vs real
        self.assertEqual(json.loads(self.get('/api/tree?origin=declared-real')[2])['items'], [])

    def test_bad_input_gives_400_json_without_traceback(self):
        for q in ('/api/waveform?origin=synthetic&id=abc', '/api/waveform?origin=synthetic', '/api/spectrum?origin=synthetic&id=1&window=zzz',
                  '/api/waveform?origin=synthetic&id=1&points=99999999', '/api/trend?origin=synthetic&asset=a&point=p&unit=u&warning=nan&danger=1',
                  '/api/waveform?origin=synthetic&id=1&id=2', '/api/tree?origin=synthetic&' + 'x=1&' * 30, '/api/inexistente?origin=synthetic'):
            with self.subTest(q):
                st, h, b = self.get(q); self.assertIn(st, (400, 404)); self.assertTrue(h['Content-Type'].startswith('application/json')); self.assertNotIn(b'Traceback', b); json.loads(b)

    def test_long_request_line_rejected(self): self.assertIn(self.get('/api/tree?origin=synthetic&q=' + 'a' * 9000)[0], (400, 414))

if __name__ == '__main__': unittest.main()


class WebLogging(unittest.TestCase):
    def test_rejections_and_internal_errors_are_logged_without_the_query(self):
        import http.client, json as _j, alert_log, tempfile, threading
        from pathlib import Path as P
        from unittest.mock import patch
        import demo_data
        from webui import server
        with tempfile.TemporaryDirectory() as d:
            d = P(d); log = d / 'a.log'; alert_log.configure(log); self.addCleanup(alert_log.reset); db = d / 'x.sqlite'; demo_data.build(db, days=2, samples=256)
            srv = server.make_server(db, 0); threading.Thread(target=srv.serve_forever, daemon=True).start(); self.addCleanup(srv.server_close); self.addCleanup(srv.shutdown)
            def get(path):
                c = http.client.HTTPConnection('127.0.0.1', srv.server_port); c.request('GET', path); r = c.getresponse(); r.read(); c.close(); return r.status
            self.assertEqual(get('/api/trend?origin=bogus&asset=SEGREDO-CLIENTE'), 400)
            with patch('webui.server.route', side_effect=RuntimeError('boom')): self.assertEqual(get('/api/tree?origin=synthetic'), 500)
            self.assertEqual(get('/api/tree?origin=synthetic'), 200)
            recs = [_j.loads(l) for l in log.read_text().splitlines()]
            self.assertEqual([r['code'] for r in recs if r['component'] == 'webui'], ['MHM-2002', 'MHM-9001']); self.assertNotIn('SEGREDO', log.read_text())
