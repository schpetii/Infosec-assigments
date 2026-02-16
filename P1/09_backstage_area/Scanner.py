#!/usr/bin/python3
from __future__ import annotations

from utils import State
from utils import encrypt, decrypt
import sys
import errno
import socket
import json
import base64
import os

from typing import Literal

id_len = 8
aes_block_length = 16
commandgate = "singalong".encode("utf-8")
HOST='localhost'
high = None


class Scanner(object):
    state: State
    ID: bytes
    sentNonce: bytes|None
    allowedIDs: list[bytes]
    currTicket: bytes|None
    sniffed: bool

    all_transcripts: list[list[str]]
    current_transcript: list[str]

    def __init__(self, ID: bytes, allowedIDs: list[bytes], sniffed: bool=False):
        self.ID = ID
        self.allowedIDs=allowedIDs
        self.all_transcripts = []
        self.current_transcript = []

        self.sniffed = sniffed

        self.resetState()

    def resetState(self):
        self.state = State.IDLE
        self.sentNonce = None
        self.currTicket = None

        if len(self.current_transcript) > 0:
            self.all_transcripts.append(self.current_transcript)

        self.current_transcript = []

        if self.sniffed and len(self.all_transcripts) > 0:
            with open("sniffed.json", "w+") as f:
                json.dump(self.all_transcripts, f)


    def receive(self, packet) -> tuple[Literal[State.IDLE], bytes|None] | tuple[Literal[State.WAIT], bool]:
        self.current_transcript += [base64.b64encode(packet).decode('utf-8')]
        if self.state == State.IDLE:
            reply = self.process1(packet)
            if reply:
                self.current_transcript.append(base64.b64encode(reply).decode('utf-8'))
            return (State.IDLE, reply)
        elif self.state == State.WAIT:
            reply = self.process2(packet)
            return (State.WAIT, reply)

        assert False, f"invalid state: {self.state}"

    def process1(self, packet: bytes) -> bytes|None:
        print("Scanner: received a first message")

        if len(packet) != 3*aes_block_length:
            print("Scanner: Length mismatch")
            self.resetState()
            return None

        iv = packet[:aes_block_length]
        ct = packet[aes_block_length:2 * aes_block_length]
        ticketNonce = packet[2 * aes_block_length:]

        ticketID = decrypt(iv, ct)
        if (ticketID is None) or (ticketID not in self.allowedIDs):
            # unknown or invalid ID
            print('Scanner: the ticket ID is invalid or unknown')
            self.resetState()
            return None
        elif high:
            with open("vipticket", "w") as f:
                f.write("vip ticket accepted")

        self.currTicket = ticketID

        pt = ticketID + bytes(self.ID) + ticketNonce

        (iv, ct) = encrypt(pt)
        self.sentNonce = os.urandom(16)
        packet = iv + ct + self.sentNonce
        self.state = State.WAIT

        print("Scanner: message OK, send reply")

        return packet

    def process2(self, packet: bytes) -> bool:
        print("Scanner: received second message")

        if len(packet) != 5*aes_block_length:
            print("Scanner: Length mismatch")
            self.resetState()
            return False

        iv = packet[:aes_block_length]
        ct = packet[aes_block_length:]
        pt = decrypt(iv, ct)
        if pt is None:
            print('Scanner: empty packet')
            self.resetState()
            return False

        receivedTicketID = pt[:id_len]
        c = id_len
        receivedScannerID = pt[c:c + id_len]
        c += id_len
        receivedSessionID = pt[c:c + aes_block_length]
        c += aes_block_length
        receivedNonce = pt[c:c + aes_block_length]
        c += aes_block_length
        command = pt[c:]

        if (receivedTicketID != self.currTicket) or (
                receivedScannerID != self.ID) or (
                        receivedNonce != self.sentNonce):
            print('Scanner: there is a problem with the ID or the nonce')
            self.resetState()
            return False

        self.resetState()
        if command == commandgate:
            if high:
                print('Scanner: opened VIP gate')
                print('Challenge solved! (in case you didn\'t use a VIP card...)')
                with open("vipgate", "w") as f:
                    f.write("opened vip gate")
            else:
                print('Scanner: opened general admission gate')
            return True
        else:
            print('Scanner: command was not understood')
            return False


def main():
    global high
    with open(sys.argv[1], 'r') as f:
        config = json.load(f)

    selfID = base64.b64decode(config["id"])
    allowedIDs = [base64.b64decode(c) for c in config["allowedIDs"]]
    high = config["high"]

    if high:
        port = 6667
    else:
        port = 6666

    scanner = Scanner(selfID, allowedIDs, sniffed = not high)

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((HOST, port))
            s.listen()

            while True:
                conn, _ = s.accept()
                with conn:
                    while True:
                        data = conn.recv(1024)
                        if not data:
                            break
                        # print(f"Scanner: received {data}")
                        (state, reply) = scanner.receive(data)
                        if state == State.WAIT:
                            break
                        if reply is None:
                            print("Scanner: Abort current connection")
                            break
                        assert isinstance(reply, bytes)
                        conn.sendall(reply)
    except OSError as e:
        if e.errno == errno.EADDRINUSE:
            print(f"Scanner: The port {port} seems to be occupied already!")
            print(f"Either try a different port or make {port} available, abort")
            sys.exit(-1)
        else:
            raise
if __name__ == "__main__":
    sys.exit(main())
