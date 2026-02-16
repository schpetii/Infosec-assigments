#!/usr/bin/env python3
from __future__ import annotations

import sys
import socket
import errno
import copy
import dataclasses
import hashlib
import json
import click
import binascii

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, PrivateFormat, NoEncryption
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from communication import sendPacketJSON, receivePacketJSON, receivePacket, decodeJSON

@dataclasses.dataclass
class Session:
    keyid: bytes
    key: Ed25519PrivateKey
    auth_image: bytes
    authenticated: bool

master_secret: bytes
HASH_BYTES = 4

def append_to_packet(packet: dict[str, bytes], packet2: dict[str, bytes]):
    for key, value in packet2.items():
        if key in packet:
            packet[key] += value
        else:
            packet[key] = value

def encrypt(key, data, iv):
    if isinstance(data, str):
        data = data.encode()

    padder = padding.PKCS7(128).padder()
    padded = padder.update(data) + padder.finalize()
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    ct = encryptor.update(padded) + encryptor.finalize()

    return iv + ct

def decrypt(key, data) -> tuple[bytes, None]|tuple[None, dict[str, bytes]]:
    iv = data[:16] # AES_BLOCK_SIZE
    ct = data[16:]
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    decryptor = cipher.decryptor()
    padded = decryptor.update(ct) + decryptor.finalize()
    try:
        unpadder = padding.PKCS7(128).unpadder()
        pt = unpadder.update(padded) + unpadder.finalize()
        return pt, None
    except ValueError:
        return None, {"error": b"Invalid Padding"}


def _derive_ec_keys(master_secret: bytes, key_id: bytes) -> tuple[Ed25519PublicKey, Ed25519PrivateKey]:
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=f"Ed25519 Key Pair Generation - key id: {key_id.hex()}".encode(),
    )
    derived_key = hkdf.derive(master_secret)
    private_key = Ed25519PrivateKey.from_private_bytes(derived_key)
    public_key = private_key.public_key()
    return public_key, private_key

def _derive_auth_secret(master_secret: bytes, key_id: bytes) -> bytes:
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=16,
        salt=None,
        info=f"Authentication Secret Derivation - key id: {key_id.hex()}".encode(),
    )
    return hkdf.derive(master_secret)

def _derive_comm_secret(master_secret: bytes, key_id: bytes) -> bytes:
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=16,
        salt=None,
        info=f"Communication Secret Derivation - key id: {key_id.hex()}".encode(),
    )
    return hkdf.derive(master_secret)


def generate_key_pair(master_secret: bytes, key_id: bytes):
    public_key, private_key = _derive_ec_keys(master_secret, key_id)

    auth_secret = _derive_auth_secret(master_secret, key_id)
    auth_image = hashlib.sha256(auth_secret).digest()[:HASH_BYTES]

    packet = {"public_key": public_key.public_bytes(encoding=Encoding.Raw, format=PublicFormat.Raw), "auth_image": auth_image}
    session = Session(key_id, private_key, auth_image, False)
    return session, packet


def authenticate(auth_secret: bytes, session: Session):
    auth_image = hashlib.sha256(auth_secret).digest()[:HASH_BYTES]
    success = (auth_image == session.auth_image)
    session.authenticated = success
    if success:
        print("Client authenticated successfully")
    else:
        print("Client authentication failed")


def promptForJSON(sock: socket.socket, session:Session, req: dict[str,bytes], fields: list[str]) -> dict[str, bytes]:
    _req = copy.deepcopy(req)
    while True:
        sendPacketJSON(sock, req)
        req = copy.deepcopy(_req)
        if session.authenticated:
            communication_key = _derive_comm_secret(master_secret, session.keyid)
            packet, return_packet = decrypt(communication_key, receivePacket(sock))
            req = copy.deepcopy(_req)
            if return_packet is not None:
                req.update(return_packet)
                continue

            try:
                packet = decodeJSON(packet.rstrip(b'\x00'))
            except (UnicodeDecodeError, json.JSONDecodeError, AttributeError, binascii.Error):
                req["error"] = b"Decode Error\n"
                continue
        else:
            try:
                packet = receivePacketJSON(sock)
            except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
                req["error"] = b"Decode Error\n"
                continue

        for field in fields:
            if field not in packet:
                req["error"] = b"Please ensure the packet has the following fields: " + field.encode()+ b"\n"
                continue
        break
    return packet


options_unauthenticated = [b"GenKeyPair", b"Authenticate", b"Exit"]
options_authenticated = [b"PrintFlag", b"Sign", b"Exit"]

def handle_client(conn: socket.socket):
    session = Session(b"", Ed25519PrivateKey.from_private_bytes(b"\x00"*32), b"", False)
    partial_flag = None
    with open("./secrets/partial_solution") as f:
        partial_flag = f.read().encode()
    prompt = b"Commands:\n" + b"\n".join(options_unauthenticated) + b"\nPlease Enter Command: "

    return_packet = dict()
    while not session.authenticated:
        append_to_packet(return_packet, {"msg": prompt})
        packet = promptForJSON(conn, session, return_packet, ["cmd"])
        command = packet["cmd"]
        return_packet = dict()

        if command == b"GenKeyPair":
            if "key_id" not in packet:
                append_to_packet(return_packet, {"error": b"Please provide a key_id"})
            if "error" in return_packet:
                continue
            key_id = packet["key_id"]
            session, packet = generate_key_pair(master_secret, key_id)
            append_to_packet(return_packet, packet)
            continue

        elif command == b"Authenticate":
            if session.keyid == b"":
                append_to_packet(return_packet, {"error": b"Please generate a key pair first\n"})
            if "auth_token" not in packet:
                append_to_packet(return_packet, {"error": b"Please provide an auth_token\n"})
            if "error" in return_packet:
                continue
            auth_token = packet["auth_token"]
            assert session.keyid != b""
            authenticate(auth_token, session)

        elif command == b"Exit":
            append_to_packet(return_packet, {"msg": b"Bye\n"})
            sendPacketJSON(conn, return_packet)
            sys.exit(0)

        else:
            append_to_packet(return_packet, {"error": b"Invalid command\n"})

    print("Authenticated")

    return_packet = {"msg": b"switching to encrypted mode now\n" + partial_flag + b"\n"}
    prompt = b"Commands:\n" + b"\n".join(options_authenticated) + b"\nPlease Enter Command: "

    while session.authenticated:
        append_to_packet(return_packet, {"msg": prompt})
        packet = promptForJSON(conn, session, return_packet, ["cmd"])
        return_packet = dict()
        command = packet["cmd"]

        if command == b'PrintFlag':
            with open("./secrets/challenge_solution") as f:
                append_to_packet(return_packet, {"msg": f.read().encode()})
                sendPacketJSON(conn, return_packet)
            session.authenticated = False
            break

        elif command == b'Sign':
            if "data" not in packet:
                append_to_packet(return_packet, {"error": b"Please provide data to be signed"})
            if "error" in return_packet:
                continue
            data = packet["data"]
            sig = session.key.sign(data)
            append_to_packet(return_packet, {"signature": sig})

        elif command == b'Exit':
            session.authenticated = False
            append_to_packet(return_packet, {"msg": b"Bye\n"})
            sendPacketJSON(conn, return_packet)
            sys.exit(0)

        else:
            append_to_packet(return_packet, {"error": b"Invalid command\n"})

def run():
    HOST='localhost'
    PORT = 6969
    with open("./secrets/master_secret", "rb") as f:
        global master_secret
        master_secret = f.read()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR,  1)
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

        try:
            s.bind((HOST, PORT))
        except OSError as e:
            if e.errno != errno.EADDRINUSE:
                raise
            print(f"Wallet: The port {PORT} seems to be occupied already!", file=sys.stderr)
            print(f"Either try a different port or make {PORT} available, abort", file=sys.stderr)
            sys.exit(-1)

        s.listen()

        while True:
            conn, addr = s.accept()
            print(f"Client {addr} connected")
            try:
                handle_client(conn)
            except (ConnectionResetError, BrokenPipeError, ConnectionError):
                print(f"Client {addr} disconnected abruptly")
            finally:
                conn.close()

@click.group(invoke_without_command=True, context_settings=dict(help_option_names=["-h", "--help"]))
@click.pass_context
def main(ctx):
    """Run the server or generate keys."""
    if ctx.invoked_subcommand is None:
        prog = sys.argv[0] if sys.argv else "program"
        click.echo(f"{prog}: error: the following arguments are required: command")

@main.command(help="run server")
def r():
    click.echo("Running server")
    sys.exit(run())

@main.command(help="generate key")
def g():
    try:
        with open("./secrets/master_secret", "rb") as f:
            master_secret = f.read()
    except FileNotFoundError:
        import os
        master_secret = os.urandom(32)
        with open("./secrets/master_secret", "wb") as f:
            f.write(master_secret)

    key_id = click.prompt("Enter key_id")
    key_id_bytes = key_id.encode()

    public_key, _ = _derive_ec_keys(master_secret, key_id_bytes)
    auth_secret = _derive_auth_secret(master_secret, key_id_bytes)
    communication_secret = _derive_comm_secret(master_secret, key_id_bytes)

    click.echo(
        "Public Key: "
        + public_key.public_bytes(encoding=Encoding.Raw, format=PublicFormat.Raw).hex()
    )
    click.echo(f"Auth Secret: {auth_secret.hex()}")
    click.echo(f"Communication Secret: {communication_secret.hex()}")

if __name__ == "__main__":
    sys.exit(main())
