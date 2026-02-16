import time
import socket

from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend

def hkdf_derive(key_material: bytes, info: bytes = b"", length: int = 16, salt: bytes | None = None):
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=length,
        salt=salt,
        info=info,
        backend=default_backend()
    )
    out = hkdf.derive(key_material)
    return out

def ratchet_key(old_key: bytes, context: bytes = b"ratchet", salt: bytes | None = None) -> bytes:
    return hkdf_derive(old_key, info=context, length=len(old_key), salt=salt)


def xor_with_key(data: bytes, key: bytes) -> bytes:
    return bytes([d ^ key[i % len(key)] for i, d in enumerate(data)])

def dh_int_to_bytes(prime, value) -> bytes:
    return value.to_bytes((prime.bit_length() + 7) // 8, "big")

def wait_for_port(port: int, timeout: float = 5.0) -> bool:
    start_time = time.monotonic()
    while True:
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=timeout):
                return True
        except OSError as ex:
            time.sleep(0.1)
            if time.monotonic() - start_time >= timeout:
                print(f'Waited too long for port {port} to start accepting connections.')
                return False
