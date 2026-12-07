import io
import unittest
from database_structure_lab import jet_pages, compare_sectors


def jet(version, tags, tail=b''):
    size = {0: 2048, 1: 4096}[version]
    data = bytearray(size * (1 + len(tags)))
    data[4:19] = b'Standard Jet DB'
    data[20:24] = version.to_bytes(4, 'little')
    for i, tag in enumerate(tags, 1):
        data[i*size] = tag
    return io.BytesIO(data + tail)


class TestDatabaseStructureLab(unittest.TestCase):
    def test_jet3(self):
        r = jet_pages(jet(0, [1, 2, 4, 1]))
        self.assertEqual(r['page_tags'], {'00': 1, '01': 2, '02': 1, '04': 1})
        self.assertEqual(r['pages'], 5)
        self.assertEqual(r['status'], 'aligned')

    def test_jet4(self):
        self.assertEqual(jet_pages(jet(1, [1]))['page_size'], 4096)

    def test_partial(self):
        self.assertEqual(jet_pages(jet(0, [1], b'abc'))['trailing_bytes'], 3)
        self.assertEqual(jet_pages(jet(0, [1], b'abc'))['status'], 'partial_page')

    def test_invalid(self):
        self.assertEqual(jet_pages(io.BytesIO(b'x'*4096)), {'status': 'unrecognized'})

    def test_unknown(self):
        f = jet(0, []); f.seek(20); f.write(b'\x09\x00\x00\x00')
        self.assertEqual(jet_pages(f), {'status': 'unsupported_version', 'version': 9})

    def test_compare(self):
        a, b = io.BytesIO(b'aabbcc'), io.BytesIO(b'aaxxcczz')
        self.assertEqual(compare_sectors(a,b,2), {'block_size':2,'shared_prefix_bytes':2,'equal':2,'changed':1,'left_only':0,'right_only':1})

    def test_partial_tail(self):
        r = compare_sectors(io.BytesIO(b'aabbc'),io.BytesIO(b'aabbcd'),2)
        self.assertEqual((r['equal'],r['changed'],r['shared_prefix_bytes']), (2,1,5))

    def test_empty_and_bounds(self):
        r = compare_sectors(io.BytesIO(),io.BytesIO(b'a'),2)
        self.assertEqual(r['right_only'],1)
        with self.assertRaises(ValueError):
            compare_sectors(io.BytesIO(),io.BytesIO(),0)

if __name__ == '__main__':
    unittest.main()
