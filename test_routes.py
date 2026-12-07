import unittest, tempfile, json
from pathlib import Path
from routes import load_route, export_route, FIELDS

class RoutesTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.src=Path(self.tmp.name)/'route.csv'; self.out=self.src.with_suffix('.json')
    def write(self, rows):
        self.src.write_text(','.join(FIELDS)+'\n'+rows,encoding='utf-8')
    def test_roundtrip(self):
        self.write('2,B,V,mm/s,1024,512\n1,A,H,mm/s,2048,1024\n')
        result=export_route(self.src,self.out)
        self.assertEqual(json.loads(self.out.read_text()),result)
        self.assertEqual([r['asset'] for r in result['points']],['A','B'])
    def test_sequence(self):
        for rows in ('2,A,H,g,10,10\n','1,A,H,g,10,10\n1,B,H,g,10,10\n',''):
            self.write(rows)
            with self.assertRaises(ValueError): load_route(self.src)
    def test_parameters(self):
        for fs,n in [('nan',10),('0',10),('inf',10),('10',1)]:
            self.write(f'1,A,H,g,{fs},{n}\n')
            with self.assertRaises(ValueError): export_route(self.src,self.out)
            self.assertFalse(self.out.exists())
    def test_no_overwrite(self):
        self.write('1,A,H,g,10,10\n'); self.out.write_text('original')
        with self.assertRaises(FileExistsError): export_route(self.src,self.out)
        self.assertEqual(self.out.read_text(),'original')
