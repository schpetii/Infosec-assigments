from __future__ import annotations

import struct

class Rng:
    def __init__(self, seed: int):
        self.next = seed & 0x7fffffff

    def rand_int(self) -> int:
        self.next = ((self.next * 1103515245) + 12345) & 0x7fffffff
        return self.next

    def rand_bytes(self, nbytes: int) -> bytes:
        b = [struct.pack('<I', self.rand_int()) for _ in range(0, nbytes, 4)]
        return b''.join(b)[:nbytes]
