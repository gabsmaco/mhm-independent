import sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
from portal.admin import list_tickets, respond
from portal.store import create, lookup

class PortalAdmin(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.db=Path(t.name)/'tickets.db'
        self.p,self.t=create(self.db,'Fictício','0.32','outro','Sintético')
    def test_history_and_isolation(self):
        p2,t2=create(self.db,'Outro','0.32','outro','Sintético')
        respond(self.db,self.p,'atendimento','Analisando')
        respond(self.db,self.p,'resolvido','Corrigido')
        result=lookup(self.db,self.p,self.t)
        self.assertEqual(result['status'],'resolvido')
        self.assertEqual([r['message'] for r in result['respostas']],['Analisando','Corrigido'])
        self.assertEqual(lookup(self.db,p2,t2)['respostas'],[])
        self.assertIsNone(lookup(self.db,self.p,t2))
        self.assertNotIn('token_hash',list_tickets(self.db)[0])
    def test_rollback(self):
        respond(self.db,self.p,'atendimento','Inicial')
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("CREATE TRIGGER fail_update BEFORE UPDATE ON tickets BEGIN SELECT RAISE(ABORT,'simulado'); END")
        with self.assertRaises(sqlite3.IntegrityError): respond(self.db,self.p,'resolvido','Não gravar')
        result=lookup(self.db,self.p,self.t)
        self.assertEqual(result['status'],'atendimento')
        self.assertEqual(len(result['respostas']),1)
    def test_invalid(self):
        for p,s,m in [(self.p,'invalido','x'),(self.p,'resolvido',' '),('inexistente','resolvido','x')]:
            with self.assertRaises(ValueError): respond(self.db,p,s,m)
        self.assertEqual(lookup(self.db,self.p,self.t)['status'],'aberto')
