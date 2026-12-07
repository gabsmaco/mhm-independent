import csv
import io
import json
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path
from wfv_candidate_import import block_profile, export_candidate


class CandidateImport(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.wfv = self.root/'abcdefgh.WFV'; self.raw = struct.pack('<4h', -32768, -1, 0, 32767)
        self.wfv.write_bytes(self.raw)
        self.out = self.root/'candidate.zip'
        self.rbm = self.root/'demo.rbm'

    def block(self, ttt=True):
        b = bytearray(512); b[156:168] = b'abcdefgh.WFV'
        struct.pack_into('<I', b, 128, 2); struct.pack_into('<I', b, 152, 1)
        b[171] = 1
        if ttt:
            struct.pack_into('<I', b, 172, 12); struct.pack_into('<I', b, 180, 34)
        return bytes(b)

    def profile(self, raw, present):
        self.rbm.write_bytes(raw)
        result = block_profile(self.rbm, {self.wfv.name: present})
        self.assertEqual(self.rbm.read_bytes(), raw)
        return result

    def test_block_present(self):
        r = self.profile(self.block(), True)
        for k in ['matching_layout','word128_one_or_two','word152_one','word172_nonzero_with_ttt','word180_nonzero_with_ttt']:
            self.assertEqual(r[k], 1)
    def test_block_absent(self):
        r = self.profile(self.block(False), False)
        for k in ['ttt_absent','word172_zero_without_ttt','word180_zero_without_ttt','flag171_one_without_ttt']:
            self.assertEqual(r[k], 1)
    def test_wrong_offset(self):
        self.assertEqual(self.profile(b'x'+self.block(), True)['other_layout'], 1)
    def test_incomplete(self):
        self.assertEqual(self.profile(self.block()[:200], True)['other_layout'], 1)
    def test_multiple(self):
        self.assertEqual(self.profile(self.block()*2, True)['multiple'], 1)
    def test_empty(self):
        self.assertEqual(self.profile(b'', True)['absent'], 1)
    def test_invalid_name(self):
        self.rbm.write_bytes(b'')
        with self.assertRaises(ValueError): block_profile(self.rbm, {'../a.wfv': True})
    def test_conflict(self):
        self.rbm.write_bytes(b'')
        with self.assertRaises(ValueError): block_profile(self.rbm, {self.wfv.name: True, self.wfv.name.lower(): False})
    def values(self):
        with zipfile.ZipFile(self.out) as z:
            self.assertIsNone(z.testzip())
            return list(csv.DictReader(io.StringIO(z.read('raw_words.csv').decode()))), json.loads(z.read('candidate.json'))
    def test_export(self):
        export_candidate(self.wfv, self.out, 'little'); rows, m = self.values()
        self.assertEqual([int(r['raw_int16']) for r in rows], [-32768,-1,0,32767])
        self.assertEqual(self.wfv.read_bytes(), self.raw)
        self.assertFalse(m['eligible_for_measurement_import'])
        self.assertIsNone(m['sample_rate_hz']); self.assertIsNone(m['physical_scale'])
    def test_big(self):
        export_candidate(self.wfv, self.out, 'big'); rows, _ = self.values()
        self.assertEqual([int(r['raw_int16']) for r in rows], list(struct.unpack('>4h', self.raw)))
    def test_no_overwrite(self):
        self.out.write_bytes(b'keep')
        with self.assertRaises(FileExistsError): export_candidate(self.wfv, self.out, 'little')
        self.assertEqual(self.out.read_bytes(), b'keep')
    def test_invalid_endian(self):
        with self.assertRaises(ValueError): export_candidate(self.wfv, self.out, 'guess')
        self.assertFalse(self.out.exists())
    def test_odd(self):
        self.wfv.write_bytes(b'abcde')
        with self.assertRaises(ValueError): export_candidate(self.wfv, self.out, 'little')
        self.assertFalse(self.out.exists())
    def test_ttt(self):
        t = self.wfv.with_suffix('.TTT'); t.write_bytes(struct.pack('<If4I',0x4c0583b0,5120,0,10,2,20))
        m = export_candidate(self.wfv, self.out, 'little', t)
        self.assertTrue(m['ttt']['layout_consistent']); self.assertIsNone(m['sample_rate_hz'])
    def test_wrong_ttt(self):
        t = self.root/'other.TTT'; t.write_bytes(b'')
        with self.assertRaises(ValueError): export_candidate(self.wfv,self.out,'little',t)
        self.assertFalse(self.out.exists())
