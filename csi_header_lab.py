"""Offline CSI 2130 header investigation. No I/O to equipment or command execution."""
from dataclasses import dataclass
import struct

HEADER = struct.Struct('<HiiiH')
CHECKSUM_COMMANDS = frozenset(range(8193,8198))

def crc16_reflected(data, seed=0, observed_variant=False):
    """Mathematical reflected CRC-16, poly A001, no final xor.

    Observed variant is experimental: one entry in a candidate PE table differs.
    Not a validated wire-protocol checksum.
    """
    if not 0 <= seed <= 65535: raise ValueError('seed')
    state = seed
    for byte in data:
        index = (state ^ byte) & 255
        entry = index
        for _ in range(8):
            entry = (entry >> 1) ^ (0xA001 if entry & 1 else 0)
        if observed_variant and index == 124:
            entry = (entry & 255) | 0xFF00
        state = (state >> 8) ^ entry
    return state

@dataclass(frozen=True)
class Header:
    field0: int
    payload_length: int
    signed_command: int
    parameter_or_error: int
    fcs: int

    @classmethod
    def parse(cls, raw, max_payload=1048576):
        if len(raw) != HEADER.size: raise ValueError('expected 16 bytes')
        result = cls(*HEADER.unpack(raw))
        if not 0 <= result.payload_length <= max_payload: raise ValueError('payload length')
        return result

    def checksum_matches(self, raw, observed_variant=False):
        if self != self.parse(raw, max_payload=2147483647): raise ValueError('header mismatch')
        if self.signed_command not in CHECKSUM_COMMANDS: return None
        return self.fcs == crc16_reflected(raw[:14], observed_variant=observed_variant)
