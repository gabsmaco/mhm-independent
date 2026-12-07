import io
import struct
import unittest
from jet_payload_lab import variable_schema,payload_counts,inspect_payloads
from test_jet_variable_lab import mixed_schema,mixed_row
from test_jet_measurement_lab import data_page
from test_jet_schema_lab import header

class PayloadTests(unittest.TestCase):
    def setUp(self):
        self.p=mixed_schema()
        self.s=variable_schema({1:self.p},1)
    def unit_schema(self):
        m,n,e,v=self.s
        return m,n,e,[(0,dict(v[0][1],group='units'))]
    def test_text(self): self.assertEqual(payload_counts(mixed_row(),self.s)['nonnull_text'],1)
    def test_slot(self): self.assertEqual(self.s[3][0][0],0)
    def test_invalid_slot(self):
        self.p[64:66]=b'\x01\x00'
        with self.assertRaises(ValueError):variable_schema({1:self.p},1)
    def test_unit(self):self.assertEqual(payload_counts(mixed_row(b'MM/S'),self.unit_schema())['unit_velocity'],1)
    def test_unknown_unit(self):self.assertEqual(payload_counts(mixed_row(b'CUSTOMER'),self.unit_schema())['unit_unrecognized'],1)
    def test_null(self):self.assertEqual(payload_counts(mixed_row(b'',mask=1),self.s)['null_slots'],1)
    def test_null_payload(self):
        with self.assertRaises(ValueError):payload_counts(mixed_row(mask=1),self.s)
    def test_empty(self):self.assertEqual(payload_counts(mixed_row(b''),self.s)['empty_slots'],1)
    def test_long(self):self.assertEqual(payload_counts(mixed_row(b'x'*700),self.s)['nonnull_text'],1)
    def test_opaque(self):
        m,n,e,v=self.s
        self.assertEqual(payload_counts(mixed_row(),(m,n,e,[(0,dict(v[0][1],type=11))]))['opaque_slots'],1)
    def numeric_schema(self, typ=4):
        m,n,e,v=self.s
        return m,n,e,[(0,dict(v[0][1],type=typ,size=4,group="rotation"))]
    def test_numeric(self):
        c=payload_counts(mixed_row(struct.pack("<i",123456789)),self.numeric_schema())
        self.assertEqual(c["finite_variable_numeric"],1);self.assertEqual(c["finite_variable_rotation"],1);self.assertNotIn("123456789",str(c))
    def test_numeric_width(self):
        self.assertEqual(payload_counts(mixed_row(b"abc"),self.numeric_schema())["numeric_width_mismatch"],1)
    def test_numeric_nan(self):
        self.assertEqual(payload_counts(mixed_row(struct.pack("<f",float("nan"))),self.numeric_schema(6))["nonfinite_variable_numeric"],1)
    def test_numeric_schema_size(self):
        m,n,e,v=self.numeric_schema();v[0][1]["size"]=8
        self.assertEqual(payload_counts(mixed_row(b"1234"),(m,n,e,v))["numeric_width_mismatch"],1)
    def test_integration(self):
        r=inspect_payloads(io.BytesIO(header()+self.p+data_page([mixed_row(b'CUSTOMER'),mixed_row()],[0,0x8000])))
        self.assertEqual(r['counts']['rows_validated'],1);self.assertEqual(r['counts']['flagged_rows_skipped'],1)
        self.assertNotIn('CUSTOMER',str(r));self.assertNotIn('PRIVATE_NAME',str(r))
    def test_version(self):self.assertEqual(inspect_payloads(io.BytesIO(header(1)))['status'],'unsupported_version')
