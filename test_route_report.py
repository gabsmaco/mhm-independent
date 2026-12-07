import json, sqlite3, tempfile, unittest
from pathlib import Path
import demo_data, route_report, route_store

HEAD = 'sequence,asset,point,unit,sample_rate_hz,samples\n'

class RouteReport(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name); self.db = self.d / 'a.sqlite'; demo_data.build(self.db, days=4, samples=256)
    def route(self, rows):
        p = self.d / 'r.csv'; p.write_text(HEAD + ''.join(rows)); return route_store.import_route(self.db, p, 'rota')

    def test_each_point_is_summarised_and_missing_ones_are_never_ok(self):
        rid = self.route(['1,BOMBA-02,MOT-LOA,mm/s,5120.0,256\n', '2,BOMBA-01,MOT-LA,mm/s,5120.0,256\n', '3,BOMBA-01,MOT-LA,mm/s,5120.0,999\n', '4,FANTASMA,X,mm/s,5120.0,256\n'])
        rep = route_report.build(self.db, rid, True, warning=3.0, danger=5.0); pts = rep['points']
        self.assertEqual([p['status'] for p in pts][3], 'SEM_CANDIDATA'); self.assertEqual(pts[2]['status'], 'SEM_CANDIDATA'); self.assertEqual(pts[2]['incompatible'], 4)   # wrong sample count
        self.assertEqual(pts[0]['compatible'], 4); self.assertIn(pts[0]['status'], ('ABAIXO_DO_LIMITE', 'ATENCAO', 'CRITICO')); self.assertEqual(pts[0]['latest']['integrity'], 'ok')
        self.assertEqual(sum(rep['summary'].values()), 4); self.assertIn('nao comprova execucao', rep['notice'])

    def test_latest_is_the_newest_compatible_measurement(self):
        import technical_report
        rid = self.route(['1,BOMBA-02,MOT-LOA,mm/s,5120.0,256\n']); p = route_report.build(self.db, rid, True)['points'][0]
        rows = technical_report.build_report(self.db, asset='BOMBA-02', point='MOT-LOA', unit='mm/s', synthetic=True)['rows']
        self.assertEqual(p['status'], 'SEM_LIMITES'); self.assertEqual(p['latest']['id'], rows[-1]['id']); self.assertEqual(p['latest']['timestamp'], max(r['timestamp'] for r in rows))

    def test_origin_is_not_mixed_and_unknown_route_fails(self):
        rid = self.route(['1,BOMBA-02,MOT-LOA,mm/s,5120.0,256\n']); self.assertEqual(route_report.build(self.db, rid, False)['points'][0]['status'], 'SEM_CANDIDATA')
        with self.assertRaises(ValueError): route_report.build(self.db, 999, True)

    def test_export_html_escapes_json_parses_and_nothing_is_overwritten(self):
        rid = self.route(['1,BOMBA-02,MOT-LOA,mm/s,5120.0,256\n', '2,<b>X</b>,P,mm/s,5120.0,256\n']); rep = route_report.build(self.db, rid, True, warning=3.0, danger=5.0)
        h, j = self.d / 'o.html', self.d / 'o.json'; route_report.export(rep, h, format='html'); route_report.export(rep, j, format='json')
        self.assertNotIn('<b>X</b>', h.read_text()); self.assertIn('&lt;b&gt;X&lt;/b&gt;', h.read_text()); self.assertEqual(json.loads(j.read_text())['route_id'], rid)
        with self.assertRaises(FileExistsError): route_report.export(rep, h, format='html')
        with self.assertRaises(ValueError): route_report.export(rep, self.d / 'z', format='pdf')

    def test_invalid_limits_are_rejected(self):
        rid = self.route(['1,BOMBA-02,MOT-LOA,mm/s,5120.0,256\n'])
        with self.assertRaises(ValueError): route_report.build(self.db, rid, True, warning=5.0, danger=3.0)

class Cli(unittest.TestCase):
    def test_database_without_routes_fails_cleanly_without_traceback(self):
        import subprocess, sys
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / 'a.sqlite'; demo_data.build(db, days=2, samples=256)
            r = subprocess.run([sys.executable, str(Path(__file__).parent / 'route_report.py'), '--db', str(db), '--route', '1', '--origin', 'synthetic', '--format', 'json', '--output', str(Path(d) / 'o.json')], capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 1); self.assertIn('sem rotas', r.stderr); self.assertNotIn('Traceback', r.stderr); self.assertFalse((Path(d) / 'o.json').exists())

if __name__ == '__main__': unittest.main()
