"""Loopback-only prototype; not a production HTTP server."""
import argparse
import html
import secrets
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
from pathlib import Path
from .store import create, lookup

PAGE = '''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Suporte MHM</title><style>body{font:17px system-ui;max-width:35rem;margin:auto;padding:1rem}label,input,select,textarea,button{display:block;width:100%;box-sizing:border-box;margin:.5rem 0}input,select,textarea,button{font:inherit;padding:.7rem}section{border:1px solid #aaa;padding:1rem;margin:1rem 0;overflow-wrap:anywhere}</style><h1>Suporte MHM</h1>'''

def handler(db, csrf):
    hidden = '<input type="hidden" name="csrf" value="'+csrf+'">'
    forms = '<section><h2>Abrir chamado</h2><form method="post" action="/create">'+hidden+'''<label>Nome<input name="name" required maxlength="100"></label><label>Versão<input name="version" required maxlength="40"></label><label>Categoria<select name="category"><option>instalacao</option><option>importacao</option><option>equipamento</option><option>outro</option></select></label><label>Descrição (não inclua senhas ou dados industriais)<textarea name="description" required maxlength="4000"></textarea></label><label>Prioridade<select name="priority"><option>normal</option><option>urgente</option></select></label><button>Abrir chamado</button></form></section><section><h2>Consultar chamado</h2><form method="post" action="/lookup">'''+hidden+'''<label>Protocolo<input name="protocol" required></label><label>Token secreto<input name="token" type="password" required></label><button>Consultar</button></form></section>'''
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def reply(self,status,body):
            data=(PAGE+body).encode('utf-8'); self.send_response(status)
            for k,v in {'Content-Type':'text/html; charset=utf-8','Content-Length':str(len(data)),'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'"}.items(): self.send_header(k,v)
            self.end_headers(); self.wfile.write(data)
        def valid_host(self):
            return self.headers.get('Host') == '127.0.0.1:'+str(self.server.server_port)
        def do_GET(self):
            if not self.valid_host(): return self.reply(403,'Acesso negado')
            self.reply(200 if self.path=='/' else 404, forms if self.path=='/' else 'Não encontrado')
        def do_POST(self):
            if not self.valid_host(): return self.reply(403,'Acesso negado')
            if self.path not in ('/create','/lookup'): return self.reply(404,'Não encontrado')
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=32768: return self.reply(413,'Tamanho inválido')
                if self.headers.get_content_type()!='application/x-www-form-urlencoded': return self.reply(415,'Formato inválido')
                fields=parse_qs(self.rfile.read(n).decode('utf-8'),max_num_fields=8,keep_blank_values=True)
                if any(len(v)!=1 for v in fields.values()): raise ValueError()
                f={k:v[0] for k,v in fields.items()}
                if not secrets.compare_digest(f.pop('csrf','').encode(),csrf.encode()): return self.reply(403,'Acesso negado')
                if self.path=='/create':
                    p,t=create(db,**f); return self.reply(201,'<h2>Chamado aberto</h2><p>Guarde estes dados em local seguro:</p><p>Protocolo: '+html.escape(p)+'</p><p>Token: '+html.escape(t)+'</p><a href="/">Voltar</a>')
                result=lookup(db,**f) if Path(db).exists() else None
                if not result: return self.reply(404,'Chamado não encontrado')
                self.reply(200,'<h2>Chamado</h2>'+''.join('<p>'+html.escape(k)+': '+html.escape(str(v))+'</p>' for k,v in result.items())+'<a href="/">Voltar</a>')
            except (ValueError,TypeError,sqlite3.IntegrityError): self.reply(400,'Dados inválidos')
            except (sqlite3.Error,OSError): self.reply(503,'Serviço indisponível')
    return Handler

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--db',default='tickets.sqlite'); p.add_argument('--port',type=int,default=8765); a=p.parse_args()
    with HTTPServer(('127.0.0.1',a.port),handler(a.db,secrets.token_urlsafe(32))) as server:
        print('http://127.0.0.1:'+str(server.server_port)); server.serve_forever()
