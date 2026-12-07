import gc
import http.client, tempfile, threading, unittest, urllib.parse, re
from pathlib import Path
from http.server import HTTPServer
from portal.web import handler
class PortalWeb(unittest.TestCase):
    def setUp(self):
        gc.collect()  # release Tk cycles on main thread before HTTP worker starts
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.db=Path(t.name)/'db'; self.s=HTTPServer(('127.0.0.1',0),handler(self.db,'secret')); self.addCleanup(self.s.server_close); th=threading.Thread(target=self.s.serve_forever); th.start(); self.addCleanup(th.join); self.addCleanup(self.s.shutdown)
    def request(self,path='/',fields=None,headers=None):
        c=http.client.HTTPConnection('127.0.0.1',self.s.server_port,timeout=3)
        try:
            c.request('GET' if fields is None else 'POST',path,None if fields is None else urllib.parse.urlencode(fields),headers or {'Content-Type':'application/x-www-form-urlencoded'}); r=c.getresponse(); return r.status,r.read().decode(),r.getheader('Cache-Control')
        finally: c.close()
    def test_flow(self):
        self.assertIn('viewport',self.request()[1]); status,body,cache=self.request('/create',dict(csrf='secret',name='Teste',version='<script>',category='outro',description='Sintetico',priority='normal')); self.assertEqual(status,201); self.assertEqual(cache,'no-store'); p=re.search('Protocolo: ([^<]+)',body)[1]; t=re.search('Token: ([^<]+)',body)[1]; status,body,_=self.request('/lookup',dict(csrf='secret',protocol=p,token=t)); self.assertEqual(status,200); self.assertIn('&lt;script&gt;',body); self.assertEqual(self.request('/lookup',dict(csrf='secret',protocol=p,token='bad'))[0],404)
    def test_csrf(self):
        self.assertEqual(self.request('/create',dict(csrf='bad'))[0],403); self.assertFalse(self.db.exists())
    def test_host(self): self.assertEqual(self.request(headers={'Host':'evil.example'})[0],403)
    def test_size(self): self.assertEqual(self.request('/create',dict(csrf='secret',description='x'*33000))[0],413)
    def test_invalid(self): self.assertEqual(self.request('/create',dict(csrf='secret'))[0],400)
