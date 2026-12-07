"""Experimental transport framing; no physical device access."""
STX, ACK, NAK = 2, 6, 21
SERIAL_DEFAULTS = {'port':'COM1','baud':115200,'parity':'none','stop_bits':1,'retries':5,'timeout_raw':1}
TCP_DEFAULTS = {'host':'localhost','port':10077}

def frame(payload):
    return bytes([STX]) + bytes(payload)

class Receiver:
    """Bounded incremental parser with caller-supplied header/body validation."""
    def __init__(self, header_size, body_length, validate, max_body=1048576):
        if not 1 <= header_size <= 4096 or not 0 <= max_body <= 16777216:
            raise ValueError('invalid limits')
        self.header_size, self.body_length, self.validate = header_size, body_length, validate
        self.max_body = max_body
        self.reset()
    def reset(self):
        self.state = 'idle'; self.header = bytearray(); self.body = bytearray(); self.length = 0
    def feed(self, chunk):
        events = []
        for b in chunk:
            if self.state == 'idle':
                if b == STX: self.state = 'header'
                continue
            if self.state == 'header':
                self.header.append(b)
                if len(self.header) < self.header_size: continue
                try:
                    self.length = self.body_length(bytes(self.header))
                    if type(self.length) is not int or not 0 <= self.length <= self.max_body: raise ValueError('length')
                except (ValueError, TypeError, OverflowError):
                    events.append((NAK, None)); self.reset(); continue
                self.state = 'body'
                if self.length: continue
            else:
                self.body.append(b)
                if len(self.body) < self.length: continue
            packet = bytes(self.header), bytes(self.body)
            ok = self.validate(*packet)
            events.append((ACK, packet) if ok else (NAK, None)); self.reset()
        return events
