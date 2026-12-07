from contextlib import closing
import tempfile, unittest, csv, sqlite3
from pathlib import Path
from batch_import import run,FIELDS
class BatchTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name); self.db=self.root/'db.sqlite'; self.man=self.root/'manifest.csv'; (self.root/'wave.csv').write_text('value\n0\n1\n0\n-1\n'); self.row=['wave.csv','A','H','4','mm/s','2026-11-25T12:00:00-03:00','true']
    def write(self,rows):
        with self.man.open('w',newline='') as f: w=csv.writer(f); w.writerow(FIELDS); w.writerows(rows)
    def test_repeat(self):
        self.write([self.row,self.row]); a=run(self.db,self.man); self.assertEqual(a[0]['id'],a[1]['id']); self.assertEqual(a[0]['metrics']['dominant_hz'],1)
        with closing(sqlite3.connect(self.db)) as c, c: self.assertEqual(c.execute('select count(*) from measurements').fetchone()[0],1)
    def test_partial(self):
        bad=self.row.copy(); bad[0]='missing.csv'; self.write([bad,self.row]); self.assertEqual([x['status'] for x in run(self.db,self.man)],['error','ok'])
    def test_escape(self):
        bad=self.row.copy(); bad[0]='../wave.csv'; self.write([bad]); self.assertIn('fora',run(self.db,self.man)[0]['error'])
    def test_origin(self):
        bad=self.row.copy(); bad[-1]='unknown'; self.write([bad]); self.assertEqual(run(self.db,self.man)[0]['status'],'error')
