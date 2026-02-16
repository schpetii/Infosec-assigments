#!/usr/bin/env python3
from __future__ import annotations

import os
import os.path
import struct
import time
import psutil
import click
from hashlib import sha256
from pathlib import Path
import random
import base64
import json
import glob

from csprng import csprng_bytes, csprng_seed
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def complex_calculation():
    # redacted
    time.sleep(1.5)
    return


def enc_file(fname):
    ssid_suffix = csprng_bytes(8)
    key = csprng_bytes(16)
    nonce = csprng_bytes(12)

    cipher = AESGCM(key=key)
    with open(fname, 'rb') as f:
        pt = f.read()

    ssid = f"SkyNet-{ssid_suffix.hex().upper()}"
    mac = "00:16:3e:" + ":".join(f"{b:02x}" for b in csprng_bytes(3))
    channel = random.choice([1, 6, 11])
    channel_width = random.choice([20, 40, 80])

    ct_and_tag = cipher.encrypt(nonce=nonce, data=pt, associated_data=None)

    complex_calculation()

    out = {
        "ssid": ssid,
        "mac": mac,
        "channel": channel,
        "channel_width": channel_width,
        "welcome_message": base64.b64encode(nonce + ct_and_tag).decode()
    }

    config_path = Path(f'{fname}.json')
    with open(config_path, 'w') as json_out:
        json.dump(out, json_out, indent=2)

    old_umask = os.umask(0o077)
    try:
        os.makedirs('secrets', exist_ok=True)
        with open('secrets/' + str(fname) + '.key', 'wb') as f:
            f.write(key)
    finally:
        os.umask(old_umask)


def dec_file(fname):
    try:
        with open(fname, 'r') as f:
            config = json.load(f)

        ssid = config.get("ssid")
        if not ssid:
            print("SSID not found in config.")
            print("File must have the following format:")

            return

        enc_b64 = config.get("welcome_message")
        if not enc_b64:
            print("No encrypted welcome message found.")
            return

        # Decode ciphertext
        enc_data = base64.b64decode(enc_b64)
        nonce, ct = enc_data[:12], enc_data[12:]

        # Load key
        key_path = Path(f'secrets/{str(fname.stem)}.key')
        if not key_path.exists():
            print(f"Key file not found: {key_path}")
            return

        with open(key_path, 'rb') as kf:
            key = kf.read()

        cipher = AESGCM(key=key)
        pt = cipher.decrypt(nonce=nonce, data=ct, associated_data=None)

        with open(ssid, 'w') as f:
            f.write(pt.decode(errors='replace'))

        mac = config.get("mac")
        channel = config.get("channel")
        width = config.get("channel_width")
        message = pt.decode(errors='replace')

        print("\n  Network Info:")
        print(f"  SSID           : {ssid}")
        print(f"  MAC Address    : {mac}")
        print(f"  Channel        : {channel}")
        print(f"  Channel Width  : {width}")
        print(f"  Welcome Message: {message}")

    except ValueError:
        print("Decryption failed. Wrong key or corrupt data.")
    except Exception as e:
        print(f"Error: {e}")


@click.group(invoke_without_command=True)
@click.pass_context
def main(ctx):
    print("wifi-net v1.8.1 — Interface for Wi-Fi Network Operations.\n")
    if ctx.invoked_subcommand is None:
        print("How may I assist you today:")
        click.echo(ctx.get_help())

@main.command()
@click.argument('input_files', nargs=-1, type=click.Path(exists=True, path_type=Path))
def create_wifi_network(input_files: list[Path]):
     # we don't encrypt already encrypted files and invalid files
    files = [t for t in input_files if os.path.isfile(t) and t.suffix != '.key' and t.suffix != '.enc']
    if len(files) == 0:
        print('Error: No valid welcome message selected')
        return

    # seed the csprng
    t = int(time.time())  # this is similar to calling t = time(0) in C
    s = struct.pack('>Qi', t, int(psutil.net_io_counters()[1] & 0x7FFF))
    hasher = sha256()
    hasher.update(s)
    seed = hasher.digest()
    csprng_seed(seed)

    for f in files:
        # encrypt the file
        enc_file(f)
    print("Your Network(s) has/have been successfully generated.")
    return

@main.command()
@click.argument('config_files', nargs=-1, type=click.Path(exists=True, path_type=Path))
def login(config_files: list[Path]):
    # we only want encrypted files and valid files
    files = [t for t in config_files if os.path.isfile(t) and t.suffix != '.key' and t.suffix == '.json']
    if len(files) == 0:
        print('Error: No valid Network configuration file selected')
        return
    for f in config_files:
        dec_file(f)

@main.command()
def search():
    print("Available Networks:")
    files = glob.glob('./*.json')
    if not files:
        click.echo("No Wi-Fi networks found.")
        return
    for fname in files:
        try:
            with open(fname, 'r') as f:
                config = json.load(f)

            ssid = config.get("ssid", os.path.splitext(fname)[0])
            channel = config.get("channel", "N/A")
            mac = config.get("mac", "N/A")

            click.echo(f"- SSID: {ssid} | Channel: {channel} | MAC: {mac}")

        except Exception as e:
            click.echo(f"- {fname}: Failed to parse ({e})")

if __name__ == "__main__":
    main()
