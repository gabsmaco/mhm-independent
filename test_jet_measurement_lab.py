import io
import struct
import unittest
from jet_measurement_lab import classify, fields, row_counts, inspect_measurement_fields, PAGE
from test_jet_schema_lab import header,tdef


def schema(names=('RPM','PRIVATE_NAME'), variable=0):
    p=tdef(n=len(names)); p[23:25]=variable.to_bytes(2,'little')
    pos=43+18*len(names)
    for i,name in enumerate(names):
        off=43+18*i; p[off]=6; p[off+1:off+3]=i.to_bytes(2,'little')
        p[off+5:off+7]=(10+i).to_bytes(2,'little') # independent column ID
        p[off+13]=1; p[off+14:off+16]=(4*i).to_bytes(2,'little'); p[off+16:off+18]=b'\x04\x00'
        b=name.encode();p[pos]=len(b);p[pos+1:pos+1+len(b)]=b;pos+=1+len(b)
    p[8:12]=(pos).to_bytes(4,'little');return p


def data_page(rows,flags=None):
    p=bytearray(PAGE);p[:2]=b'\x01\x01';p[4]=1;p[8:10]=len(rows).to_bytes(2,'little');pos=PAGE
    for i,row in enumerate(rows):
        pos-=len(row);p[pos:pos+len(row)]=row
        p[10+2*i:12+2*i]=(pos | (flags[i] if flags else 0)).to_bytes(2,'little')
    return p


def row(a=30,b=9,mask=3):return b'\x02'+struct.pack('<ffB',a,b,mask)

class MeasurementTests(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(classify('Peak-to-Peak'),'amplitude');self.assertIsNone(classify('customer_rpm_secret'))
    def test_names(self):
        info,n,cols=fields({1:schema()},1);self.assertEqual(n,2);self.assertEqual(cols[0]['group'],'rotation');self.assertEqual(cols[0]['number'],0);self.assertNotIn('PRIVATE_NAME',str(cols))
    def test_bad_name(self):
        p=schema();p[79]=0
        with self.assertRaises(ValueError):fields({1:p},1)
    def test_finite(self):
        _,n,cols=fields({1:schema()},1);self.assertEqual(row_counts(row(),n,cols)['finite_rotation'],1)
    def test_null(self):
        _,n,cols=fields({1:schema()},1);self.assertEqual(row_counts(row(mask=2),n,cols)['null_cells'],1)
    def test_nan(self):
        _,n,cols=fields({1:schema()},1);self.assertEqual(row_counts(row(float('nan')),n,cols)['nonfinite_cells'],1)
    def test_invalid_row(self):
        with self.assertRaises(ValueError):row_counts(b'\x01',2,[])
    def test_truncated_cell(self):
        _,n,cols=fields({1:schema()},1);self.assertEqual(row_counts(b'\x02\x03',n,cols)['rejected_cells'],1)
    def test_privacy_and_flags(self):
        result=inspect_measurement_fields(io.BytesIO(header()+schema()+data_page([row(12345),row()], [0,0x8000])))
        self.assertEqual(result['counts']['finite_cells'],1);self.assertEqual(result['counts']['flagged_rows_skipped'],1);self.assertNotIn('12345',str(result));self.assertNotIn('PRIVATE_NAME',str(result))
    def test_variable_skip(self):
        result=inspect_measurement_fields(io.BytesIO(header()+schema(variable=1)+data_page([row()])))
        self.assertNotIn('finite_cells',result['counts']);self.assertEqual(result['counts']['candidate_fields'],1)
    def test_bad_directory(self):
        p=data_page([row()]);p[10:12]=b'\x00\x00';r=inspect_measurement_fields(io.BytesIO(header()+schema()+p));self.assertEqual(r['counts']['invalid_directories'],1)
    def test_unsupported(self):
        self.assertEqual(inspect_measurement_fields(io.BytesIO(header(1)))['status'],'unsupported_version')
