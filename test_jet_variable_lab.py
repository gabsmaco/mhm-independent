import io
import struct
import unittest
from jet_variable_lab import variable_bounds, inspect_variable_fields
from test_jet_measurement_lab import schema, data_page
from test_jet_schema_lab import header


def mixed_schema():
    p=schema(('RPM','PRIVATE_NAME'),variable=1)
    off=43+18;p[off]=10;p[off+13]=0;p[off+14:off+16]=b'\x00\x00';p[off+16:off+18]=b'\x40\x00'
    return p


def mixed_row(text=b'abc', mask=3):
    data=b'\x02'+struct.pack('<f',12345.0)+text
    end=len(data);jumps=bytes([1])* (end//256)
    trailer=bytes([end%256,5])+jumps+b'\x01'+bytes([mask])
    if (len(data)+len(trailer)-1)//256>len(jumps):
        trailer=bytes([end%256,5,255])+jumps+b'\x01'+bytes([mask])
    return data+trailer

class VariableTests(unittest.TestCase):
    def test_short(self):self.assertEqual(variable_bounds(mixed_row(),2,1,5),(8,(5,8)))
    def test_empty_variable(self):self.assertEqual(variable_bounds(mixed_row(b''),2,1,5),(5,(5,5)))
    def test_long(self):self.assertEqual(variable_bounds(mixed_row(b'x'*300),2,1,5),(305,(5,305)))
    def test_multiple_jumps(self):self.assertEqual(variable_bounds(mixed_row(b'x'*700),2,1,5),(705,(5,705)))
    def test_dummy_jump(self):self.assertEqual(variable_bounds(mixed_row(b'x'*249),2,1,5),(254,(5,254)))
    def test_wrong_eod(self):
        r=bytearray(mixed_row());r[8]=9
        with self.assertRaises(ValueError):variable_bounds(r,2,1,5)
    def test_wrong_start(self):
        r=bytearray(mixed_row());r[9]=4
        with self.assertRaises(ValueError):variable_bounds(r,2,1,5)
    def test_wrong_count(self):
        r=bytearray(mixed_row());r[-2]=2
        with self.assertRaises(ValueError):variable_bounds(r,2,1,5)
    def test_old_layout(self):
        with self.assertRaises(ValueError):variable_bounds(mixed_row(),3,1,5)
    def test_truncated(self):
        with self.assertRaises(ValueError):variable_bounds(b'\x02\x01',2,1,5)
    def test_integration_privacy(self):
        d=inspect_variable_fields(io.BytesIO(header()+mixed_schema()+data_page([mixed_row(b'SECRET'),mixed_row(mask=2),mixed_row()],[0,0,0x8000])))
        c=d['counts'];self.assertEqual(c['mixed_rows_validated'],2);self.assertEqual(c['finite_rotation'],1);self.assertEqual(c['null_cells'],1);self.assertEqual(c['flagged_rows_skipped'],1)
        for s in ['SECRET','12345','PRIVATE_NAME']:self.assertNotIn(s,str(d))
    def test_bad_directory(self):
        p=data_page([mixed_row()]);p[10:12]=b'\x00\x00';d=inspect_variable_fields(io.BytesIO(header()+mixed_schema()+p));self.assertEqual(d['counts']['invalid_directories'],1)
    def test_unsupported_version(self):self.assertEqual(inspect_variable_fields(io.BytesIO(header(1)))['status'],'unsupported_version')
