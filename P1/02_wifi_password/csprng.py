from __future__ import annotations

from hashlib import sha512

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms


_prng = None

def csprng_seed(seed_bytes):
    global _prng
    d = sha512(seed_bytes).digest()
    key = d[:32]
    nonce = d[32:48]
    algorithm = algorithms.ChaCha20(key=key, nonce=nonce)
    _prng = Cipher(algorithm=algorithm, mode=None).encryptor()

def csprng_bytes(numbytes):
    if _prng is None:
        raise ValueError("CSPRNG was not seeded")
    return _prng.update(b'\0' * numbytes)