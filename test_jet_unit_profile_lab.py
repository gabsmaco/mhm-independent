import io, unittest
from jet_unit_profile_lab import unit_shape, inspect_unit_shapes

class UnitShapeTests(unittest.TestCase):
    def test_empty(self):self.assertEqual(unit_shape(b' \x00'),'empty')
    def test_label(self):self.assertEqual(unit_shape(b' MM/S\x00'),'known_label')
    def test_integer(self):self.assertEqual(unit_shape(b'-123'),'integer_text')
    def test_decimal(self):self.assertEqual(unit_shape(b'12,3'),'decimal_text')
    def test_control(self):self.assertEqual(unit_shape(b'\x01a'),'non_ascii_or_control')
    def test_privacy(self):self.assertEqual(unit_shape(b'private_name'),'other_printable')
    def test_unknown_db(self):self.assertEqual(inspect_unit_shapes(io.BytesIO(b'bad')),{'status':'unsupported'})
