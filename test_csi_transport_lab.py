import unittest
from csi_transport_lab import Receiver, frame, ACK, NAK
class TransportLabTests(unittest.TestCase):
    def receiver(self): return Receiver(1, lambda h:h[0], lambda h,b:b != b'bad', 8)
    def test_fragment(self):
        r=self.receiver(); self.assertEqual(r.feed(b'noise\x02\x03a'), []); self.assertEqual(r.feed(b'bc'), [(ACK,(b'\x03',b'abc'))])
    def test_multiple(self):
        self.assertEqual(self.receiver().feed(frame(b'\x00')+frame(b'\x01x')), [(ACK,(b'\x00',b'')),(ACK,(b'\x01',b'x'))])
    def test_limit(self): self.assertEqual(self.receiver().feed(frame(b'\xff')), [(NAK,None)])
    def test_validation(self): self.assertEqual(self.receiver().feed(frame(b'\x03bad')), [(NAK,None)])
    def test_reset(self):
        r=self.receiver(); r.feed(b'\x02\x03a'); r.reset(); self.assertEqual(r.feed(frame(b'\x00')), [(ACK,(b'\x00',b''))])
