import unittest
from help_reference_lab import audit, report_container

class HelpReferenceTest(unittest.TestCase):
    def test_match(self):
        r=audit(b'<help><form><chmfile name="A.CHM"/><anchor name="Index.html#abc"/></form></help>', {'a.chm':['/index.HTML']})
        self.assertEqual(r['page_matched'],1);self.assertEqual(r['fragment_unverified'],1)
    def test_missing_manual(self):
        self.assertEqual(audit(b'<help><form><anchor name="p.htm"/></form></help>',{})['manual_missing'],1)
    def test_missing_page(self):
        self.assertEqual(audit(b'<help><form><chmfile name="a.chm"/><anchor name="p.htm"/></form></help>',{'a.chm':[]})['page_missing'],1)
    def test_empty_and_nested(self):
        r=audit(b'<help><form><anchor name=""/><control><anchor name=""/></control></form></help>',{})
        self.assertEqual(r['empty'],2);self.assertEqual(r['controls'],1)
    def test_xml_entities_rejected(self):
        with self.assertRaises(ValueError):audit(b'<!DOCTYPE help><help/>',{})
    def test_ambiguous(self):
        with self.assertRaises(ValueError):audit(b'<help/>',{'A.chm':[],'a.chm':[]})
    def test_unknown_report(self):
        self.assertEqual(report_container(b'x'*512),'unknown')
    def test_cfb_header(self):
        d=bytearray(1024);d[:8]=bytes.fromhex('d0cf11e0a1b11ae1');d[26:32]=b'\x03\x00\xfe\xff\x09\x00'
        self.assertEqual(report_container(d),'cfb_header_candidate');self.assertEqual(report_container(d[:-1]),'invalid_geometry')
    def test_wrong_root(self):
        with self.assertRaises(ValueError):audit(b'<other/>',{})
