import unittest
from plot_navigation import cursor_markers

class CursorMarkersTests(unittest.TestCase):
    def test_symmetric(self):
        self.assertEqual([(k,v) for k,v,_ in cursor_markers('100','10','2','3')], [('BL -2',80),('BL -1',90),('Portadora',100),('BL +1',110),('BL +2',120),('H2',200),('H3',300)])
    def test_nonpositive_removed(self):
        self.assertEqual([v for _,v,_ in cursor_markers('20','20','2','1')],[20,40,60])
    def test_zero_bands(self):
        self.assertEqual(len(cursor_markers('100','10','0','2')),2)
    def test_coincidence(self):
        self.assertEqual(sum(v==200 for _,v,_ in cursor_markers('100','100','1','2')),2)
    def test_invalid(self):
        for args in [('0','1','1','1'),('1','0','1','1'),('nan','1','1','1'),('1','inf','1','1'),('1','1','11','1'),('1','1','1','0'),('1','1','1.5','1'),('1e308','1e308','2','2')]:
            with self.subTest(args=args), self.assertRaises(ValueError): cursor_markers(*args)
