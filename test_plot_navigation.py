import unittest
import numpy as np
from plot_navigation import zoom_indices, nearest_visible_bin, frequency_markers

class NavigationTests(unittest.TestCase):
    def setUp(self): self.x=np.arange(101,dtype=float)
    def test_center(self): self.assertEqual(zoom_indices(self.x,(0,100),.5,.5),(25,75))
    def test_left(self): self.assertEqual(zoom_indices(self.x,(0,100),0,.5),(0,50))
    def test_right(self): self.assertEqual(zoom_indices(self.x,(0,100),1,.5),(50,100))
    def test_expand(self): self.assertEqual(zoom_indices(self.x,(50,100),.5,2),(0,100))
    def test_minimum(self): self.assertEqual(zoom_indices(self.x,(44,45),.5,.5),(44,45))
    def test_single(self): self.assertEqual(zoom_indices([0],(0,0),.5,.5),(0,0))
    def test_cursor(self): self.assertEqual(nearest_visible_bin(self.x,(25,75),.5),50)
    def test_cursor_edge(self): self.assertEqual(nearest_visible_bin(self.x,(25,75),1),75)
    def test_invalid(self):
        for args in [((0,101),.5,.5),((0,100),float('nan'),.5),((0,100),.5,0)]:
            with self.assertRaises(ValueError): zoom_indices(self.x,*args)
    def test_rotation(self): self.assertEqual(frequency_markers('1800','3'),[('1X',30.,'1X'),('2X',60.,'1X'),('3X',90.,'1X')])
    def test_bearing(self):
        m={k:f for k,f,_ in frequency_markers('1800','2','8','10','50','0')}
        self.assertAlmostEqual(m['BPFO ×1'],96); self.assertAlmostEqual(m['BPFI ×1'],144); self.assertAlmostEqual(m['BSF ×2'],144); self.assertAlmostEqual(m['FTF ×1'],12)
    def test_bad_geometry(self):
        for args in [('0','3'),('1800','11'),('1800','2','8'),('1800','2','8','50','10'),('1800','2','8','10','50','nan')]:
            with self.assertRaises(ValueError): frequency_markers(*args)
