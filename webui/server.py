"""Local, read-only web UI server. Loopback only, GET only, fixed static allowlist, no database path from the client."""
import argparse, json, sqlite3, sys, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from . import api
import alert_log

STATIC = Path(__file__).resolve().parent / 'static'
FILES = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/app.css': ('app.css', 'text/css; charset=utf-8')}
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
HEADERS = {'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer', 'X-Content-Type-Options': 'nosniff', 'Content-Security-Policy': CSP, 'Cross-Origin-Resource-Policy': 'same-origin'}
MAX_QUERY_PARAMS = 12

def _one(q, name, cast=str, required=True):
    v = q.get(name)
    if v is None:
        if required: raise ValueError(f'parametro {name} obrigatorio')
        return None
    if len(v) != 1: raise ValueError(f'parametro {name} repetido')
    try: return cast(v[0])
    except (TypeError, ValueError) as exc: raise ValueError(f'parametro {name} invalido') from exc

def _origin(q):
    o = _one(q, 'origin')
    if o not in ('synthetic', 'declared-real'): raise ValueError('origin deve ser synthetic ou declared-real')
    return o == 'synthetic'

def route(db, path, q):
    syn = _origin(q)
    if path == '/api/tree': return api.tree(db, syn)
    if path == '/api/trend':
        return api.trend(db, _one(q, 'asset'), _one(q, 'point'), _one(q, 'unit'), syn, _one(q, 'warning', float, False), _one(q, 'danger', float, False))
    if path == '/api/waveform': return api.waveform(db, _one(q, 'id', int), syn, _one(q, 'points', int, False) or 1000)
    if path == '/api/spectrum': return api.spectrum(db, _one(q, 'id', int), syn, _one(q, 'window', str, False) or 'hann', _one(q, 'points', int, False) or 1500)
    return None

def make_server(db, port=8770):
    db = Path(db).resolve()
    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass
        def send(self, status, body, ctype):
            self.send_response(status); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
            for k, v in HEADERS.items(): self.send_header(k, v)
            self.end_headers(); self.wfile.write(body)
        def error(self, status, msg): self.send(status, json.dumps({'error': msg}, ensure_ascii=False).encode(), 'application/json; charset=utf-8')
        def host_ok(self): return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}')
        def do_GET(self):
            if not self.host_ok(): self._note('MHM-2002', 403, 'host recusado', '/'); return self.error(403, 'Acesso negado')
            if len(self.path) > 2048: return self.error(414, 'Requisicao longa demais')
            u = urlsplit(self.path)
            if u.path in FILES:
                name, ctype = FILES[u.path]; return self.send(200, (STATIC / name).read_bytes(), ctype)
            if not u.path.startswith('/api/'): return self.error(404, 'Nao encontrado')
            try:
                q = parse_qs(u.query, max_num_fields=MAX_QUERY_PARAMS, keep_blank_values=True, strict_parsing=False)
                result = route(db, u.path, q)
                if result is None: return self.error(404, 'Nao encontrado')
                self.send(200, json.dumps(result, allow_nan=False).encode(), 'application/json; charset=utf-8')
            except ValueError as exc: self._note('MHM-2002', 400, 'requisicao rejeitada', u.path); self.error(400, str(exc))
            except (sqlite3.Error, OSError) as exc: self._note('MHM-2004', 503, 'banco indisponivel', u.path, exc=type(exc).__name__); self.error(503, 'Banco indisponivel')
            except Exception:                                       # a bug in a handler: record frames (no source/locals), answer without details
                try: alert_log.unhandled(*sys.exc_info(), 'webui')
                except Exception: pass
                self.error(500, 'Erro interno')
        def _note(self, code, status, msg, path, **kw):         # path only: the query string can carry asset names and is never logged
            try: alert_log.event(code, msg, component='webui', status=status, path=path[:60], **kw)
            except Exception: pass
        def _no(self): self.error(405, 'Somente leitura (GET)')
        do_POST = do_PUT = do_DELETE = do_PATCH = _no
    return ThreadingHTTPServer(('127.0.0.1', port), Handler)

def main():
    p = argparse.ArgumentParser(description='Interface web local (somente leitura)'); p.add_argument('--db', required=True); p.add_argument('--port', type=int, default=8770)
    p.add_argument('--open', action='store_true', help='abre o navegador'); a = p.parse_args()
    if not Path(a.db).is_file(): sys.exit('Erro: banco nao encontrado')
    alert_log.install_excepthooks('webui'); alert_log.start_session('webui')
    srv = make_server(a.db, a.port); url = f'http://127.0.0.1:{srv.server_port}/'; print(url + '  (Ctrl+C para encerrar; somente leitura, so este computador)')
    if a.open: threading.Timer(0.5, webbrowser.open, (url,)).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: srv.server_close()

if __name__ == '__main__': main()
