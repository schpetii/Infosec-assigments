#!/usr/bin/env python3
import sys
import time
import socket
import subprocess

from utils import wait_for_port

HOST='localhost'
PRIME = int("""
FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD1
29024E088A67CC74020BBEA63B139B22514A08798E3404DD
EF9519B3CD3A431B302B0A6DF25F14374FE1356D6D51C245
E485B576625E7EC6F44C42E9A637ED6B0BFF5CB6F406B7ED
EE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3D
C2007CB8A163BF0598DA48361C55D39A69163FA8FD24CF5F
83655D23DCA3AD961C62F356208552BB9ED529077096966D
670C354E4ABC9804F1746C08CA18217C32905E462E36CE3B
E39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9
DE2BCBF6955817183995497CEA956AE515D2261898FA0510
15728E5A8AACAA68FFFFFFFFFFFFFFFF
""".replace("\n", "").replace(" ", ""), 16)

GENERATOR = 2

portAlice = 6700
portBob = 6701

def openConnection(alice) -> socket.socket:
    if alice:
        port = portAlice
    else:
        port = portBob

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((HOST, port))
    s.sendall(b"\x69")
    return s

def Send(socket, packet):
    socket.sendall(packet)

def WaitReply(socket):
    return socket.recv(1024)

def main():
    alice_proc = subprocess.Popen([sys.executable, "User.py", "alice"])
    bob_proc   = subprocess.Popen([sys.executable, "User.py", "bob"])

    try:

        print("Waiting for Alice and Bob ports.")

        gotAlicePort = wait_for_port(portAlice)
        gotBobPort = wait_for_port(portBob)

        if not gotAlicePort or not gotBobPort:
            print("Failed to wait for Alice and / or Bob port.")
            return

        print("Starting attack script")

        subprocess.run([sys.executable, "exploit.py"], check=True)

    finally:
        alice_proc.terminate()
        bob_proc.terminate()
        alice_proc.wait()
        bob_proc.wait()

if __name__ == "__main__":
    main()
