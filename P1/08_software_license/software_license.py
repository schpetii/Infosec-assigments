#!/usr/bin/env python3
from __future__ import annotations

import os
import socket
import os.path
import sys
import click
from pathlib import Path
import random
import secrets

from utils import enc_and_auth, dec_and_verify, cbc_mac

HOST='localhost'
PORT = 6668

################################################################
def byte_xor(ba1, ba2):
    return bytes([_a ^ _b for _a, _b in zip(ba1, ba2)])
################################################################

def openConnection():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((HOST, PORT))
    return s

def sendAndWaitReply(socket, packet):
    socket.sendall(packet)
    return socket.recv(1024)

@click.group(invoke_without_command=True)
@click.pass_context
def main(ctx):
    print("Welcome to the internal NextTech License Portal.\n")
    if ctx.invoked_subcommand is None:
        print("How may I assist you today:")
        click.echo(ctx.get_help())


@main.command()
@click.argument('files', nargs=-1, type=click.Path(exists=True, path_type=Path))
def protect_license(files: list[Path]):
    files = [t for t in files if (t.suffix != '.enc' and t.suffix and t.suffix != '.authdec'
                                  and t.suffix != '.key' and t.suffix != '.nonce' and t.suffix != '.authenc')]

    # we only want encrypted files
    files = [t for t in files if t.suffix == '.license']
    if len(files) == 0:
        print('Error: No valid license files selected.')
        return

    for f in files:
        with open(f'secrets/{str(f.stem) + '.key'}', 'rb') as f_key:
            key = f_key.read()
        with open(f'{str(f.stem) + '.nonce'}', 'rb') as f_nonce:
            nonce = f_nonce.read()
        enc_and_auth(f, key, nonce)

    print("License files have been secured successfully.")

    return


@main.command()
@click.argument('files', nargs=-1, type=click.Path(exists=True, path_type=Path))
def view_license(files: list[Path]):
    files = [t for t in files if (t.suffix != '.enc' and t.suffix and t.suffix != '.authdec'
                                  and t.suffix != '.key' and t.suffix != '.nonce' and t.suffix != '.license')]

    # we only want encrypted files
    files = [t for t in files if t.suffix == '.authenc']
    if len(files) == 0:
        print('Error: No valid license files selected.')
        return

    for number, f in enumerate(files):
        with open(f'secrets/{str(f.stem) + '.key'}', 'rb') as f_key:
            key = f_key.read()
        with open(f'{str(f.stem) + '.nonce'}', 'rb') as f_nonce:
            nonce = f_nonce.read()
        dec_and_verify(f, key, nonce)
        print(f'{(number + 1)}. License:')
        with open(f.with_suffix('.authdec'), 'r') as f_license:
            print(f_license.read(), "\n")

@main.command()
@click.argument('files', nargs=-1, type=click.Path(exists=True, path_type=Path))
def create_license(files: list[Path]):
    files = [t for t in files if (t.is_file() and ('key' not in str(t)) and (t.name != 'nonce'))]
    files = [t for t in files if (t.suffix != '.enc' and t.suffix != '.authenc' and t.suffix != '.authdec')]

    if len(files) == 0:
        print('Error: No valid license files selected.')
        return

    for f in files:

        with open(f, 'r') as file:
            comment = file.read()

        pt = (
                f"User Name: {str(f)}\n"
                f"User ID: {random.randint(1000, 9999)}\n"
                f"Version: {random.randint(1,5)}.{random.randint(0,9)}.{random.randint(0,9)}\n"
                f"MAC Address: {":".join(f"{random.randint(0,255):02X}" for _ in range(6))}\n"
                f"Max Cores: {random.choice([2, 4, 8, 16, 32])}\n"
                f"Comment: {comment}\n"
        )
        with open(str(f) + '.license', 'w') as file:
            file.write(pt)

        key = os.urandom(16)
        nonce = os.urandom(8)

        old_umask = os.umask(0o077)
        try:
            os.makedirs('secrets', exist_ok=True)
            with open(f'secrets/{str(f) + '.key'}', 'wb') as f_key:
                f_key.write(key)
        finally:
            os.umask(old_umask)

        with open(f'{str(f) + '.nonce'}', 'wb') as f_nonce:
            f_nonce.write(nonce)

    print("License(s) successfully generated. Please remember to protect them!!!")

@main.command()
@click.argument('user_name', required=False, default="challenge")
def license_server(user_name):
    HOST = 'localhost'
    PORT = 6668

    print(f"Starting license server at {HOST}: {PORT}")

    if not os.path.isfile(f'secrets/{user_name + '.key'}'):
        print('Error: No license key found. Generate one first.')
        return -1

    with open(f'secrets/{user_name + '.key'}', 'rb') as f:
        key = f.read()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind( (HOST, PORT) )
        s.listen()
        try:
            while True:
                conn, __ = s.accept()
                with conn:
                    while True:
                        data = conn.recv(1024)
                        if not data:
                            break
                        tag = cbc_mac(data, key)
                        conn.sendall(tag)
        except KeyboardInterrupt:
            print("Shutting down license server.")

    return


if __name__ == "__main__":
    main()