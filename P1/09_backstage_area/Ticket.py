#!/usr/bin/python3
from __future__ import annotations

from utils import State
from utils import encrypt, decrypt
import sys
import socket
import json
import base64
import os

id_len = 8
aes_block_length = 16
commandgate = "singalong".encode("utf-8")
HOST='127.0.0.1'
PORT=6666

class Ticket(object):
    ID: bytes
    state: State

    allowedIDs: list[bytes]
    sentNonce: bytes|None
    sessionID: bytes|None

    def __init__(self, ID: bytes, allowedIDs: list[bytes]):
        self.ID = ID
        self.allowedIDs=allowedIDs
        self.resetState()

    def resetState(self):
        self.state = State.IDLE
        self.sentNonce = None
        self.sessionID = None


    def packet1(self) -> bytes:
        """
        Generatethe first packet.

        The first packet contains the encrypted ID and a random challenge nc
        """
        # generate random challenge
        nonce = os.urandom(aes_block_length)
        # encrypt your ID
        (iv, ct) = encrypt(self.ID)
        # build the packet
        packet = iv + ct + nonce
        #print("Ticket: Sent enc("+str(self.ID)+")="+str(iv)+str(ct)+" and nonce " + str(nonce))
        self.sentNonce = nonce
        self.state = State.WAIT
        return packet

    def packet2(self, packet) -> bytes|None:
        """
        Processs reply packet and generate second packet.

        The second packet contains the encrypted scanner and ticket ID,
        a new, random session ID,
        and the scanner nonce alongside with the command
        """
        print("Ticket: received reply from Scanner")

        # encrypted challenge & scanner ID, challenge nonce
        iv = packet[:aes_block_length]
        ct = packet[aes_block_length:4 * aes_block_length]
        scannerNonce = packet[4 * aes_block_length:]

        pt = decrypt(iv, ct)
        if pt is None:
            print('Ticket: received nothing')
            self.resetState()
            return None

        receivedTicketID = pt[:id_len]
        receivedScannerID = pt[id_len:2 * id_len]
        receivedChallenge = pt[2 * id_len:]
        if self.ID != receivedTicketID:
            print('Ticket: This is not for me, my ID is different')
            self.resetState()
            return None
        if receivedScannerID not in self.allowedIDs:
            print('Ticket: This is not an allowed ID')
            self.resetState()
            return None
        if receivedChallenge != self.sentNonce:
            print('Ticket: This is not the nonce I sent')
            self.resetState()
            return None

        # scanner nonce
        self.sessionID = os.urandom(aes_block_length)
        command = commandgate
        pt = self.ID + receivedScannerID + self.sessionID + \
            scannerNonce + command
        (iv, ct) = encrypt(pt)
        packet = iv + ct

        self.resetState()  # reset state

        print("Ticket: message OK, send reply to scanner")

        return packet

    def opengate(self) -> None:
        print("Ticket: initiate open")

        try:
            s=socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((HOST, PORT))
        except ConnectionRefusedError:
            print("Ticket: Scanner(s) need to be running, abort")
            sys.exit(1)

        p1 = self.packet1()
        if p1 is None:
            print("Ticket: abort")
            sys.exit(1)
        s.sendall(p1)
        data=s.recv(1024)
        if not data:
            print("Ticket: no reply received, abort")
            sys.exit(1)
        p2 = self.packet2(data)
        if p2 is None:
            print("Ticket: incorrect data received, abort")
            sys.exit(1)
        s.sendall(p2)

        s.close()

def main():
    global PORT

    with open(sys.argv[1], 'r') as f:
        config = json.load(f)

    PORT = int(sys.argv[2])

    selfID = base64.b64decode(config["id"])
    allowedIDs = [base64.b64decode(c) for c in config["allowedIDs"]]
    high = config["high"]

    c = Ticket(selfID, allowedIDs)
    c.opengate()

    return 0



if __name__ == "__main__":
    sys.exit(main())
