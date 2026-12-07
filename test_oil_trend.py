import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from oil_trend import read_samples, summarize, FIELDS

class OilTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'oil.csv'
    def load(self, *rows):
        self.path.write_text(','.join(FIELDS)+'\n'+'\n'.join(rows)+'\n', encoding='utf-8')
        return read_samples(self.path)
    def test_sorted_rate(self):
        g=self.load('A,P,2026-11-03T00:00:00Z,Fe,ppm,20,true','A,P,2026-11-01T00:00:00Z,Fe,ppm,10,true')
        r=summarize(g,synthetic=True)[0]
        self.assertEqual((r['delta'],r['change_per_day'],r['min_value'],r['max_value']), (10,5,10,20))
    def test_separation(self):
        g=self.load('A,P,2026-11-01T00:00:00Z,Fe,ppm,10,true','A,P,2026-11-01T00:00:00Z,Fe,ppm,20,false','A,P,2026-11-01T00:00:00Z,Fe,mg/L,30,true')
        self.assertEqual(len(summarize(g,synthetic=True)),2);self.assertEqual(summarize(g,synthetic=False)[0]['last_value'],20)
    def test_single(self):
        g=self.load('A,P,2026-11-01T00:00:00Z,Fe,ppm,10,true');r=summarize(g,synthetic=True)[0]
        self.assertIsNone(r['change_per_day']);self.assertEqual(r['status'],'no_limit')
    def test_operator_bounds(self):
        g=self.load('A,P,2026-11-01T00:00:00Z,Fe,ppm,10,true')
        for bounds,expected in [((10,20),'within_limit'),((0,9),'outside_limit'),((11,20),'outside_limit')]:
            self.assertEqual(summarize(g,synthetic=True,limits={('Fe','ppm'):bounds})[0]['status'],expected)
        self.assertEqual(summarize(g,synthetic=True,limits={('Fe','mg/L'):(0,1)})[0]['status'],'no_limit')
    def test_bad_limits(self):
        for bounds in [(2,1),(-1,1),(0,float('inf'))]:
            with self.subTest(bounds=bounds), self.assertRaises(ValueError): summarize({},synthetic=True,limits={('Fe','ppm'):bounds})
    def test_invalid_values(self):
        for value in ['nan','inf','-1','abc']:
            with self.subTest(value=value), self.assertRaises(ValueError): self.load('A,P,2026-11-01T00:00:00Z,Fe,ppm,'+value+',true')
    def test_duplicate_utc(self):
        with self.assertRaises(ValueError):self.load('A,P,2026-11-01T00:00:00Z,Fe,ppm,10,true','A,P,2026-10-31T21:00:00-03:00,Fe,ppm,20,true')
    def test_naive_time(self):
        with self.assertRaises(ValueError):self.load('A,P,2026-11-01T00:00:00,Fe,ppm,10,true')
    def test_origin(self):
        with self.assertRaises(ValueError):self.load('A,P,2026-11-01T00:00:00Z,Fe,ppm,10,maybe')
        with self.assertRaises(ValueError):summarize({},synthetic=1)
    def test_invalid_structure(self):
        for row in ['A,P','A,P,2026-11-01T00:00:00Z,Fe,ppm,10,true,extra']:
            with self.subTest(row=row),self.assertRaises(ValueError):self.load(row)
    def test_bounded_read(self):
        self.path.write_text('x'*100)
        with patch('oil_trend.MAX_BYTES',10),self.assertRaises(ValueError):read_samples(self.path)
    def test_sample_demo_read_only(self):
        source=Path(__file__).with_name('oleo_sintetico.csv');before=source.read_bytes()
        r=summarize(read_samples(source),synthetic=True)
        self.assertEqual([x['last_value'] for x in r],[35,104]);self.assertEqual(source.read_bytes(),before)
