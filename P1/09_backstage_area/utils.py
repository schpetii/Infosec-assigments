from __future__ import annotations

from enum import Enum, auto

import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding

AES_BLOCK_BITS = 128
AES_BLOCK_SIZE = AES_BLOCK_BITS // 8

class State(Enum):
    IDLE = auto(),
    WAIT = auto()


def encrypt(pt: bytes) -> tuple[bytes, bytes]:
    with open('secrets/key.key', 'rb') as f:
        sharedkey = f.read()
    iv = os.urandom(AES_BLOCK_SIZE)
    padder = padding.PKCS7(AES_BLOCK_BITS).padder()
    padded = padder.update(pt) + padder.finalize()
    encryptor = Cipher(algorithms.AES(sharedkey), modes.CBC(iv)).encryptor()
    ct = encryptor.update(padded) + encryptor.finalize()
    return (iv, ct)


def decrypt(iv: bytes, ct: bytes) -> bytes|None:
    with open('secrets/key.key', 'rb') as f:
        sharedkey = f.read()
    try:
        decryptor = Cipher(algorithms.AES(sharedkey), modes.CBC(iv)).decryptor()
        padded = decryptor.update(ct) + decryptor.finalize()
        unpadder = padding.PKCS7(AES_BLOCK_BITS).unpadder()
        pt = unpadder.update(padded) + unpadder.finalize()
    except ValueError:
        print('Value error occured during decryption')
        pt = None

    return pt
