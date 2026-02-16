#!/usr/bin/env python3
from __future__ import annotations

import os
import sys
import struct
import click
import secrets
from pathlib import Path

from rng import Rng
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def generate_file(mc_answers: bytes) -> None:
    with open('challenge', 'w') as f:
        f.write(f'InfoSec{{03_exam_questions_{secrets.token_hex(16)}}}\n\nEXAM QUESTIONS\n'
                'Name two of the main security properties of assets considered in information security.\n'
                'Which scheme provides Message Authentication?\n'
                'Which scheme provides Entity Authentication?\n\n'
                'MULTIPLE CHOICE ANSWERS - random generated numbers\n')
        i = 1
        for n in mc_answers:
            f.write(f"{i}. MC Question -> Correct Answer: {n % 4}\n")
            i = i + 1

def encrypt_file(pt_file: Path, nonce: bytes, key: bytes, ct_file: Path|None=None, key_file: Path|None=None) -> None:
    if ct_file is None:
        ct_file = pt_file.with_name(pt_file.name + '.enc')
    if key_file is None:
        key_file = Path('secrets') / (pt_file.name + '.key')
    key_path = key_file.parent

    cipher = AESGCM(key)
    with open(pt_file, 'rb') as f:
        pt = f.read()

    ct_tag = cipher.encrypt(nonce, pt, associated_data=None)
    ct, tag = ct_tag[:-16], ct_tag[-16:]

    with open(ct_file, 'wb') as f:
        f.write(nonce)
        f.write(ct)
        f.write(tag)

    # set umask to keep the key inaccessible to others
    old_umask = os.umask(0o077)
    try:
        key_path.mkdir(parents=True, exist_ok=True)
        with open(key_file, 'wb') as f:
            f.write(key)
    finally:
        os.umask(old_umask)

def decrypt_file(ct_file: Path, pt_file: Path|None=None, key_file: Path|None=None) -> None:
    if pt_file is None:
        pt_file = ct_file.with_name(ct_file.name.removesuffix('.enc'))
    if key_file is None:
        key_file = Path('secrets') / (ct_file.name.removesuffix('.enc') + '.key')

    with open(key_file, 'rb') as f:
        key = f.read()

    with open(ct_file, 'rb') as f:
        nonce = f.read(12)
        ct = f.read()
        ct, tag = ct[:-16], ct[-16:]

    cipher = AESGCM(key)

    try:
        pt = cipher.decrypt(nonce, ct + tag, associated_data=None)
    except ValueError:
        print(f'{ct_file}: decryption failed, invalid tag')
        return

    with open(pt_file, 'wb') as f:
        f.write(pt)

@click.group(invoke_without_command=True, context_settings=dict(help_option_names=['-h', '--help']))
def main():
    """
    === File encryption tool ==

    You have three options. You can generate a file and encrypt it at the same time, encrypt a file, or decrypt a file.
    You can select these options using the following commands:
    """

@main.command()
@click.argument('file', type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option('-o', '--outfile', type=click.Path(path_type=Path, writable=True), default=None, help='ciphertext file (default: <file>.enc)')
@click.option('-k', '--keyfile', type=click.Path(path_type=Path, writable=True), default=None, help='key file (default: secrets/<file>.key)')
def encrypt(file: Path, outfile: Path|None, keyfile: Path|None):
    rng_seed = struct.unpack('<I', os.urandom(4))[0]
    rng = Rng(rng_seed)

    try:
        nonce = rng.rand_bytes(12)
        rng.rand_bytes(10)
        key = rng.rand_bytes(32)
        encrypt_file(file, nonce, key, outfile, keyfile)
    except OSError as e:
        print(f'Error: {e.strerror}: {e.filename}')
        return 1

@main.command()
@click.argument('file', type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option('-o', '--outfile', type=click.Path(path_type=Path, writable=True), default=None, help='plaintext file (default: <file.removesuffix(\'.enc\')>)')
@click.option('-k', '--keyfile', type=click.Path(path_type=Path, writable=True), default=None, help='key file (default: secrets/<file.removesuffix(\'.enc\')>.key)')
def decrypt(file: Path, outfile: Path|None, keyfile: Path|None):
    try:
        decrypt_file(file, outfile, keyfile)
    except OSError as e:
        print(f'Error: {e.strerror}: {e.filename}')
        return 1

@main.command()
def generate_Encrypt_File():
    rng_seed = struct.unpack('<I', os.urandom(4))[0]
    rng = Rng(rng_seed)

    try:
        nonce = rng.rand_bytes(12)
        mc_answers = rng.rand_bytes(10)
        key = rng.rand_bytes(32)
        generate_file(mc_answers)
        key_file = Path('secrets') / 'challenge.key'
        encrypt_file(Path('challenge'), nonce, key, Path('challenge.enc'), key_file)
    except OSError as e:
        print(f'Error: {e.strerror}: {e.filename}')
        return 1

if __name__ == "__main__":
    sys.exit(main())
