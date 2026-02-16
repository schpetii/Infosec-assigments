#!/usr/bin/env python3
from __future__ import annotations

import os
import click

from pathlib import Path
from cryptography.hazmat.primitives import padding

SKINNY128_128_NUMROUNDS = 40
SBOX = bytearray.fromhex(
    '654c6a424b63436b55755a7a53735b7b358c3a818933803b9525982a9023992b'
    'e5cce8c1c9e0c0e9d5f5d8f8d0f0d9f9a51ca8121ba013a905b50ab803b00bb9'
    '32883c858d34843d91229c2c94249d2d624a6c454d64446d52725c7c54745d7d'
    'a11aac151da414ad02b10cbc04b40dbde1c8ecc5cde4c4edd1f1dcfcd4f4ddfd'
    '368e38828b30833996269a2893209b29664e6841496040695676587850705979'
    'a61eaa1119a310ab06b608ba00b309bbe6ceeac2cbe3c3ebd6f6dafad3f3dbfb'
    '318a3e868f37873f92219e2e97279f2f61486e464f67476f51715e7e57775f7f'
    'a218ae161fa717af01b20ebe07b70fbfe2caeec6cfe7c7efd2f2defed7f7dfff'
)
ROUND_CONSTANTS = bytearray.fromhex(
    '0103070f1f3e3d3b372f1e3c3933270e1d3a352b162c18302102050b172e1c38'
    '3123060d1b362d1a34291224081122040913260c1932250a152a14281020'
)
TWEAKEY_PERMUTATION = [9, 15, 8, 13, 10, 14, 12, 11, 0, 1, 2, 3, 4, 5, 6, 7]

def do_sub_cells(state: bytearray) -> bytearray:
    result = bytearray(16)
    for row in range(4):
        for col in range(4):
            result[row*4 + col] = SBOX[state[row*4 + col]]
    return result

def do_shift_rows(state: bytearray) -> bytearray:
    result = bytearray(16)
    for row in range(0, 4):
        low = row*4
        high = low+4
        result[low:high] = state[high-row:high] + state[low:high-row]
    return result

def do_mix_cols(state: bytearray) -> bytearray:
    result = bytearray(16)
    for col in range(4):
        result[1*4 + col] = state[0*4 + col]
        result[2*4 + col] = state[1*4 + col] ^ state[2*4 + col]
        result[3*4 + col] = state[0*4 + col] ^ state[2*4 + col]
        result[0*4 + col] = result[3*4 + col] ^ state[3*4 + col]
    return result

def do_update_tweakey(tk: bytearray) -> bytearray:
    new_tk = bytearray(16)
    for row in range(4):
        for col in range(4):
            new_tk[row*4 + col] = tk[TWEAKEY_PERMUTATION[row*4 + col]]
    return new_tk


class Skinny128:
    """
    SKINNY-128 encryption. For the decryption, refer to exploit.py.
    """
    def __init__(self, tweakey: bytes):
        self._tweakey = tweakey

    def encrypt(self, plaintext: bytes) -> bytes:
        if len(plaintext) != 16:
            raise ValueError('plaintext must be 16 bytes long')

        ciphertext = b''

        state = bytearray(plaintext)
        tk = bytearray(self._tweakey)

        for rnd in range(SKINNY128_128_NUMROUNDS):
            state = do_sub_cells(state)

            # AddConstants
            state[0] ^= ROUND_CONSTANTS[rnd] & 0xf
            state[4] ^= ROUND_CONSTANTS[rnd] >> 4
            state[8] ^= 0x2

            # AddRoundTweakey
            for row in range(2):
                for col in range(4):
                    state[row*4 + col] ^= tk[row*4 + col]

            state = do_shift_rows(state)
            state = do_mix_cols(state)
            tk = do_update_tweakey(tk)

        ciphertext = bytes(state)

        assert isinstance(ciphertext, bytes), f'expected bytes, got {type(ciphertext)}'
        assert len(ciphertext) == 16, f'expected 16 bytes, got {len(ciphertext)}'
        return ciphertext


class CBCMode:
    def __init__(self, block_cipher: Skinny128, iv: bytes):
        if not isinstance(block_cipher, Skinny128):
            raise ValueError('block_cipher must be an instance of Skinny128')
        if len(iv) != 16:
            raise ValueError('iv must be 16 bytes long')

        self._block_cipher = block_cipher
        self._iv = iv

    def encrypt(self, plaintext: bytes) -> bytes:
        # AES block size is 128 bits (16 bytes)
        pad = padding.PKCS7(128).padder()

        # Pad the data
        plaintext = pad.update(plaintext) + pad.finalize()

        ciphertext = b''
        iv = self._iv

        for i in range(0, len(plaintext), 16):
            pt_block = plaintext[i:i+16]
            ct_block = self._block_cipher.encrypt(bytes(x ^ y for x, y in zip(pt_block, iv)))
            ciphertext += ct_block
            iv = ct_block

        return ciphertext


def encrypt_file(tweakey: bytes, pt_file: Path, ct_file: Path) -> None:
        with open(pt_file, 'rb') as f:
            pt = f.read()

        iv = os.urandom(16)
        block_cipher = Skinny128(tweakey)
        cbc = CBCMode(block_cipher, iv)
        ct = cbc.encrypt(pt)

        with open(ct_file, 'wb') as f:
            f.write(tweakey)
            f.write(iv)
            f.write(ct)

def parse_hex(s) -> bytes:
    try:
        bytes_val = bytes.fromhex(s)
    except ValueError:
        raise click.BadParameter('value must be a hex string')

    if len(bytes_val) != 16:
        raise click.BadParameter('value must be 16 bytes long')
    return bytes_val

@click.group(invoke_without_command=True)
@click.pass_context
def main(ctx):
    print("Welcome. I am SamFridge, your encrypted cold storage companion.\n")
    if ctx.invoked_subcommand is None:
        print("How may I assist you today:")
        click.echo(ctx.get_help())

@main.command()
@click.argument('tweakey', type=parse_hex)
@click.argument('plaintext', type=parse_hex)
def test_skinny_cipher(tweakey, plaintext):
    print("Let me test the skinny block cipher for you:")
    block_cipher = Skinny128(tweakey)
    ciphertext = block_cipher.encrypt(plaintext)
    print(ciphertext.hex())

@main.command()
@click.argument('tweakey', type=parse_hex)
@click.argument('plaintext_file', type=click.Path(path_type=Path))
@click.argument('ciphertext_file',required=False, type=click.Path(path_type=Path))
def secure_fridge_content(tweakey, plaintext_file: Path, ciphertext_file: Path):
    plaintext_file = Path(plaintext_file)
    if not plaintext_file.is_file():
        print("Error: The plaintext fridge file must exist.")
        return -1
    if plaintext_file.suffix == '.enc':
        print("Error: The plaintext fridge file cannot end with .enc.")
        return -1
    if ciphertext_file is None:
        ciphertext_file = plaintext_file.with_suffix(plaintext_file.suffix + '.enc')
    else:
        ciphertext_file = Path(ciphertext_file)
        if ciphertext_file.suffix != '.enc':
            print("Error: If you provide an output file, it must end with .enc")
            return -1

    print("Let me secure the contents of your fridge for you...")
    encrypt_file(tweakey, plaintext_file, ciphertext_file)
    print(f"The contents of your fridge have been secured into {ciphertext_file}.")


if __name__ == "__main__":
    main()
