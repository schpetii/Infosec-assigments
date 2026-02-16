#!/usr/bin/env python3
from enum import Enum, auto

import time
import os
import sys
import socket
import secrets
import click

from utils import hkdf_derive, ratchet_key, dh_int_to_bytes

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from encrypted_messenger import GENERATOR
from encrypted_messenger import PRIME

portAlice = 6700
portBob = 6701


PUB_LEN = (PRIME.bit_length() + 7) // 8
HANDSHAKE_NONCE_LEN = PUB_LEN
AEAD_NONCE_LEN  = 12  # for AES-GCM messages
TIMEOUT = 4.0

HOST='localhost'

CONVERSATION = {
    "Alice": [
        b"Hello Bob, this is Alice! Did you know: {PARTIAL_FLAG}",
        b"What did you want to tell me?",
        b"Yeah sure i don't have time for that."
    ],
    "Bob": [
        b"Hello Alice, this is Bob!, Well if you think so.",
        b"I think something is fishy!",
        b"Wait you need to know that {CHALLENGE_FLAG}"
    ]
}
class State(Enum):
    INIT = auto()          # Alice and Bob send each other public key exchange material.
    KEY_EXCHANGE = auto()  # send/receive DH share + nonce and afterwards check verification codes out of bounds.
    ESTABLISHED = auto()   # normal communication
    TERMINATED = auto()    # Conversation is over.
    ABORT = auto()

class User:
    def __init__(self, name: str, port: int, is_alice: bool):
        self.name = name
        self.port = port
        self.is_alice = is_alice

        # private key: random exponent < p
        self.priv = secrets.randbelow(PRIME)

        # public key: g^priv mod p
        self.pub = pow(GENERATOR, self.priv, PRIME)

        self.state = State.INIT
        self.shared_secret = None
        self.verification_code = None
        self.k_send = None
        self.k_recv = None

        self.conv_index = 0
        self.conversation = CONVERSATION[name]

        self.send_ctr = 0
        self.recv_ctr = 0

        with open("./secrets/partial_solution") as f:
            self.partial_flag = f.read().strip()

        with open("./secrets/challenge_solution") as f:
            self.challenge_flag = f.read().strip()

    def set_state(self, new_state: State, initial_send: bytes | None = None):
        # Validate allowed transitions
        valid_transitions = {
            State.INIT: {State.KEY_EXCHANGE, State.ABORT},
            State.KEY_EXCHANGE: {State.ESTABLISHED, State.ABORT},
            State.ESTABLISHED: {State.ESTABLISHED, State.TERMINATED, State.ABORT},
            State.TERMINATED: set(),  # no transitions allowed
            State.ABORT: set(),       # no transitions allowed
        }

        if new_state not in valid_transitions[self.state]:
            raise ValueError(f"Invalid state transition: {self.state} -> {new_state}")

        self.state = new_state
        if initial_send is not None:
            return self.state, initial_send
        return self.state, None

    def compute_shared_secret(self, peer_pub_bytes: bytes, server_nonce_bytes: bytes) -> bytes:
        peer_pub = int.from_bytes(peer_pub_bytes, "big")
        server_nonce = int.from_bytes(server_nonce_bytes, "big")
        secret = pow(peer_pub, self.priv, PRIME) ^ server_nonce
        return dh_int_to_bytes(PRIME, secret)

    def derive_verification_code(self, material: bytes) -> bytes:
        full = hkdf_derive(material, info=b'verfication', length=16)
        return full

    def derive_session_keys(self, shared_secret: bytes) -> tuple[bytes, bytes]:
        prk = hkdf_derive(shared_secret, info=b"session", length=64)
        k_ab, k_ba = prk[:32], prk[32:]  # A->B, B->A

        if self.is_alice:
            self.k_send, self.k_recv = k_ab, k_ba
        else:
            self.k_send, self.k_recv = k_ba, k_ab

        return self.k_send, self.k_recv

    def _random_nonce(self) -> bytes:
        # 96-bit (12 bytes) nonce for AES-GCM. Big-endian.
        return secrets.token_bytes(12)

    def encrypt_and_ratchet(self, plaintext: bytes, aad: bytes = b"") -> bytes:
        assert(self.k_send is not None)
        aead = AESGCM(self.k_send)
        nonce = self._random_nonce()
        ciphertext = aead.encrypt(nonce, plaintext, aad)

        # advance nonce + ratchet the key
        self.k_send = ratchet_key(self.k_send, salt=self.ratchet_salt)
        return nonce + ciphertext               # prepend nonce

    def decrypt_and_ratchet(self, packet: bytes, aad: bytes = b"") -> bytes:
        # split nonce || ciphertext (GCM includes tag at end automatically)
        assert(self.k_recv is not None)

        if len(packet) < AEAD_NONCE_LEN:
            raise ValueError(f"ciphertext too short: {len(packet)}")

        nonce, ciphertext = packet[:12], packet[12:]

        if len(nonce) != AEAD_NONCE_LEN:
            raise ValueError(f"invalid nonce length: {len(nonce)}")

        aead = AESGCM(self.k_recv)
        plaintext = aead.decrypt(nonce, ciphertext, aad)

        #ratchet the key
        self.k_recv = ratchet_key(self.k_recv, salt=self.ratchet_salt)
        return plaintext



    def receive(self, packet: bytes):
        """
        Process a packet coming from the server.
        Return (new_state, reply) where reply is what we send back.
        """

        if self.state == State.INIT:
            return self.set_state(State.KEY_EXCHANGE, dh_int_to_bytes(PRIME, self.pub))

        elif self.state == State.KEY_EXCHANGE:

            if len(packet) != 2 * PUB_LEN:
                print(f"{self.name}: WARNING: malformed packet length {len(packet)}")
                return self.set_state(State.ABORT)

            # Server delivers peer’s pubkey concatenated with server nonce
            peer_pub, server_nonce = packet[:PUB_LEN], packet[PUB_LEN:]

            if len(peer_pub) != PUB_LEN:
                print(f"{self.name}: ERROR: public peer material wrong length!")
                return self.set_state(State.ABORT)

            if len(server_nonce) != HANDSHAKE_NONCE_LEN:
                print(f"{self.name}: ERROR: server nonce wrong length!")
                return self.set_state(State.ABORT)

            self.shared_secret = self.compute_shared_secret(peer_pub, server_nonce)
            self.ratchet_salt = hkdf_derive(self.shared_secret, info=b"ratchet-salt", length=32)

            # Derive verification code
            material = self.shared_secret
            self.verification_code = self.derive_verification_code(material)

            verify_path = f"{self.name}_verify.txt"
            tmp_path = verify_path + ".tmp"

            #ensure file permissions of temp file
            fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            os.fchmod(fd, 0o600) # ensure if file already exists
            os.close(fd)


            with open(tmp_path, "wb") as f:
                f.write(self.verification_code)
            os.replace(tmp_path, verify_path)  # atomic on POSIX, file permissions are copied

            # Load the other party's code
            if self.is_alice:
                other_file = "Bob_verify.txt"
            else:
                other_file = "Alice_verify.txt"

            deadline = time.time() + TIMEOUT
            other_bytes = None

            expected_len = len(self.verification_code)
            while time.time() < deadline:
                try:
                    with open(other_file, "rb") as f:
                        data = f.read()
                    if len(data) == expected_len:
                        other_bytes = data
                        break
                    break
                except FileNotFoundError:
                    time.sleep(0.1)  # wait 100ms before retrying

            if other_bytes is None:
                print(f"{self.name}: ERROR: Verfication code not found after {TIMEOUT}s, aborting handshake.")
                return self.set_state(State.ABORT)

            # Compare codes
            if other_bytes != self.verification_code:
                print(f"{self.name}: ERROR: verification codes do not match! Communication is not safe.")
                return self.set_state(State.ABORT)

            print(f"{self.name}: verification passed.")
            self.k_send, self.k_recv = self.derive_session_keys(self.shared_secret)
            self.state = State.ESTABLISHED

            if self.is_alice:
                first_plain = self.conversation[self.conv_index]
                first_plain = first_plain.replace(
                    b"{PARTIAL_FLAG}", self.partial_flag.encode()
                )
                self.conv_index += 1
                first_ct = self.encrypt_and_ratchet(first_plain)
                print(f"{self.name}: sending")
                return self.set_state(State.ESTABLISHED, first_ct)
            else:
                return self.set_state(State.ESTABLISHED)

        elif self.state == State.ESTABLISHED:
            if packet:
                msg = self.decrypt_and_ratchet(packet)
                print(f"{self.name}: received")

                # Advance conversation only if the last received matches expected peer input
                if self.conv_index < len(self.conversation):
                    reply_plain = self.conversation[self.conv_index]

                    reply_plain = reply_plain.replace(
                        b"{CHALLENGE_FLAG}", self.challenge_flag.encode()
                    )

                    is_last = (self.conv_index == len(self.conversation) - 1)
                    self.conv_index += 1
                    reply_ct = self.encrypt_and_ratchet(reply_plain)
                    print(f"{self.name}: sending")
                    if is_last:
                        # send this final message and terminate
                        return self.set_state(State.TERMINATED, reply_ct)
                    return self.state, reply_ct
                else:
                    print(f"{self.name}: conversation finished, shutting down.")
                    return self.set_state(State.TERMINATED)
            return self.set_state(State.TERMINATED)

        else:
            print(f"{self.name}: invalid state {self.state}")
            return self.set_state(State.ABORT)


@click.command()
@click.argument('user', type=click.Choice(['alice', 'bob']))
def main(user):
    port = portAlice if user == "alice" else portBob
    name = "Alice" if user == "alice" else "Bob"
    is_alice = (user == "alice")

    user = User(name, port, is_alice=is_alice)

    verify_file = f"{name}_verify.txt"
    if os.path.exists(verify_file):
        try:
            os.remove(verify_file)
            print(f"{name}: deleted old {verify_file}")
        except Exception as e:
            print(f"{name}: WARNING: could not delete {verify_file}: {e}")

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((HOST, port))
            s.listen()
            print(f"{user.name} listening on port {port}... ")

            while True:
                try:
                    conn, _ = s.accept()
                except OSError as e:
                    err_no = getattr(e, "errno", None)
                    err_msg = str(e).lower()
                    if err_no == 9 or "bad file descriptor" in err_msg:
                        print(f"{user.name}: listen socket closed, exiting.")
                        return
                    raise

                try:
                    conn.settimeout(0.2)
                    try:
                        marker = conn.recv(1)
                    except socket.timeout:
                        conn.close()
                        continue
                    finally:
                        conn.settimeout(None)
                except OSError:
                    try:
                        conn.close()
                    except Exception:
                        pass
                    continue

                if not marker or marker != b"\x69":
                    conn.close()
                    continue

                with conn:
                    state, reply = user.receive(b"")
                    if reply:
                        conn.sendall(reply)
                    if state == State.TERMINATED or state == State.ABORT:
                        print(f"{user.name}: exiting.")
                        return
                    while True:
                        data = conn.recv(1024)
                        if not data:
                            break
                        # print(f"{user.name} received raw: {data}")
                        state, reply = user.receive(data)
                        if reply:
                            conn.sendall(reply)
                        if state == State.TERMINATED or state == State.ABORT:
                            print(f"{user.name}: exiting.")
                            return

    except OSError as e:
        addr_in_use_errnos = (98, 48, 10048)

        err_no = getattr(e, "errno", None)
        err_msg = str(e).lower()

        if (err_no in addr_in_use_errnos) or ("address already in use" in err_msg):
            print(f"Port {port} already in use, aborting.")
            sys.exit(-1)
        else:
            raise


if __name__ == "__main__":
    main()
