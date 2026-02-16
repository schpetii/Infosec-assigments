#!/usr/bin/env python3
from __future__ import annotations

import socket
import json
import base64
import sys
import subprocess
import time

HOST='localhost'
highport = 6667
lowport = 6666

aes_block_length = 16
id_len = 8

def readTranscript(fname):
    with open(fname, "r") as f:
        ts = json.load(f)

    return [ [base64.b64decode(packet) for packet in record] for record in ts]

def openConnection(high):
    if high:
        port = highport
    else:
        port = lowport

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((HOST, port))
    return s

def leakID():
    with open("configs/vipTicket.json", 'r') as f:
        config = json.load(f)

    return base64.b64decode(config["id"])

def sendAndWaitReply(socket, packet):
    socket.sendall(packet)
    return socket.recv(1024)

def stop_gracefully(p: subprocess.Popen, timeout: float = 1.0) -> None:
    if p is None:
        return
    if p.poll() is not None:
        return
    try:
        p.terminate()
    except Exception:
        pass
    try:
        p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            p.kill()
        except Exception:
            pass
        try:
            p.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            pass

def main() -> int:
    vip_proc = subprocess.Popen([sys.executable, "Scanner.py", "configs/vipScanner.json"])
    ga_proc = subprocess.Popen([sys.executable, "Scanner.py", "configs/gaScanner.json"])

    try:
        # give scanners time to bind ports
        time.sleep(0.5)

        # run Ticket.py to produce sniffed.json
        ticket_rc = subprocess.run([sys.executable, "Ticket.py", "configs/gaTicket.json", "6666"]).returncode
        if ticket_rc != 0:
            print(f"Ticket.py exited with code {ticket_rc}", file=sys.stderr)
            return ticket_rc

        print("----------------------------------")
        print("Starting attack script")
        time.sleep(0.5)

        # run exploit
        subprocess.run([sys.executable, "exploit.py"], check=True)

    except KeyboardInterrupt:
        print("\nInterrupted by user", file=sys.stderr)
        return 1
    finally:

        # always attempt graceful termination of scanners
        stop_gracefully(vip_proc)
        stop_gracefully(ga_proc)

    return 0
if __name__ == '__main__':
    sys.exit(main())
