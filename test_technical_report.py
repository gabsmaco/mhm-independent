import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from mhm import ingest
from technical_report import build_report, export_report, render_html

class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.db=self.root/'data.sqlite';self.csv=self.root/'signal.csv'
        self.csv.write_text('value\n0\n2\n0\n-2\n',encoding='utf-8')
        self.add('2026-11-25T12:00:00-03:00')
    def add(self, stamp, synthetic=True, unit='mm/s',asset='<Motor>'):
        return ingest(self.db,self.csv,asset,'H',4,unit,stamp,synthetic)[0]
    def report(self, **kw):
        args=dict(asset='<Motor>',point='H',unit='mm/s',synthetic=True);args.update(kw)
        return build_report(self.db,**args)
    def sql(self,stmt):
        with closing(sqlite3.connect(self.db)) as c,c:c.execute(stmt)
    def test_metrics(self):
        row=self.report()['rows'][0];self.assertAlmostEqual(row['metrics']['rms'],2**.5);self.assertEqual(row['metrics']['dominant_hz'],1);self.assertEqual(row['samples'],4)
    def test_provenance(self):
        row=self.report()['rows'][0];self.assertEqual(row['sha256'],hashlib.sha256(self.csv.read_bytes()).hexdigest());self.assertEqual(row['integrity'],'ok');self.assertEqual(row['import_events'],1)
    def test_origin_and_unit(self):
        self.add('2026-11-26T00:00:00Z',False);self.add('2026-11-27T00:00:00Z',True,'g');self.assertEqual(len(self.report()['rows']),1);self.assertEqual(self.report(synthetic=False)['origin'],'declared-real')
    def test_sort(self):
        self.add('2026-11-25T14:00:00Z');self.assertEqual(self.report()['rows'][0]['timestamp'],'2026-11-25T14:00:00+00:00')
    def test_limits(self):
        self.assertEqual(self.report()['rows'][0]['threshold_state'],'SEM_LIMITES');self.assertEqual(self.report(warning=1,danger=2)['rows'][0]['threshold_state'],'ATENCAO');self.assertEqual(self.report(warning=0,danger=1)['rows'][0]['threshold_state'],'CRITICO');self.assertEqual(self.report(warning=2,danger=3)['rows'][0]['threshold_state'],'ABAIXO_DO_LIMITE')
    def test_invalid_limits(self):
        for kw in [dict(warning=1),dict(warning=2,danger=1),dict(warning=float('nan'),danger=2)]:
            with self.assertRaises(ValueError):self.report(**kw)
    def test_wave_tamper(self):
        self.sql("UPDATE measurements SET waveform=X'01'")
        with self.assertRaises(ValueError):self.report()
    def test_audit_tamper(self):
        self.sql('UPDATE import_audit SET byte_count=1')
        with self.assertRaises(ValueError):self.report()
    def test_metrics_tamper(self):
        self.sql("UPDATE measurements SET metrics='{}'")
        with self.assertRaises(ValueError):self.report()
    def test_legacy(self):
        self.sql('DROP TABLE import_audit');self.assertEqual(self.report()['rows'][0]['integrity'],'legacy_untracked')
    def test_no_mutation(self):
        before=self.db.read_bytes();self.report();self.assertEqual(before,self.db.read_bytes())
    def test_html_escape(self):
        h=render_html(self.report());self.assertIn('&lt;Motor&gt;',h);self.assertNotIn('<Motor>',h);self.assertNotIn('<script',h)
    def test_json_export_exclusive(self):
        path=self.root/'report.json';export_report(self.report(),path,format='json');self.assertEqual(json.loads(path.read_text())['origin'],'synthetic');before=path.read_bytes()
        with self.assertRaises(FileExistsError):export_report(self.report(),path,format='json')
        self.assertEqual(path.read_bytes(),before)
    def test_empty(self):
        with self.assertRaises(ValueError):self.report(point='X')
    def test_html_export(self):
        path=self.root/'report.html';export_report(self.report(),path,format='html');self.assertIn('Relatório técnico',path.read_text(encoding='utf-8'))
