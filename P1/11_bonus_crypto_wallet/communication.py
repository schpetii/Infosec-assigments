import base64
import json
import socket
import re

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding

AES_BLOCK_BITS = 128
AES_BLOCK_SIZE = AES_BLOCK_BITS // 8

flag_regex = re.compile(b"(InfoSec{.+[^}]})")

def append_to_packet(packet: dict[str, bytes], packet2: dict[str, bytes]):
    for key, value in packet2.items():
        if key in packet:
            packet[key] += value
        else:
            packet[key] = value

def encodeJSON(json_data: dict[str, bytes]) -> bytes:
    packet: dict[str,str] = {}
    for key in json_data:
        packet[key] = base64.b64encode(json_data[key]).decode("utf-8")
    return json.dumps(packet).encode("utf-8")

def decodeJSON(data) -> dict[str,bytes]:
    temp: dict[str,bytes] = {}
    for key,val in json.loads(data.decode("utf-8")).items():
        temp[key] = base64.b64decode(val.encode("utf-8"))
    return temp

def receivePacket(s: socket.socket) -> bytes:
    length = b""
    while len(length) < 4:
        chunk = s.recv(4 - len(length))
        if not chunk:
            raise ConnectionError("Socket closed while receiving packet length")
        length += chunk
    length = int.from_bytes(length, byteorder='big')
    data = b""
    while len(data) < length:
        chunk = s.recv(length -len(data))
        if not chunk:
            raise ConnectionError("Socket closed while receiving packet data")
        data += chunk
    return data

def sendPacket(s: socket.socket, data: bytes):
    length = len(data).to_bytes(4, byteorder='big')
    s.sendall(length + data)

def sendPacketJSON(s:socket.socket, data: dict[str, bytes]):
    sendPacket(s, encodeJSON(data))

def receivePacketJSON(s:socket.socket) -> dict[str, bytes]:
    return decodeJSON(receivePacket(s))

def _pkcs7_pad(data: bytes) -> bytes:
    padder = padding.PKCS7(AES_BLOCK_BITS).padder()
    return padder.update(data) + padder.finalize()

def _encrypt_cbc_pkcs7(key: bytes, iv: bytes, plaintext: bytes) -> bytes:
    """Return IV || CT (server expects IV prepended)."""
    padded = _pkcs7_pad(plaintext)
    encryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    ct = encryptor.update(padded) + encryptor.finalize()
    return ct + iv

# Custom Exceptions

# AuthenticationError
class AuthenticationError(Exception):
    def __init__(self, message):
        super().__init__(message)

# CommunicationError
class CommunicationError(Exception):
    def __init__(self, message):
        super().__init__(message)

# FlagNotFoundError
class FlagNotFoundError(Exception):
    def __init__(self, message):
        super().__init__(message)

def send_encrypted_command(s: socket.socket, enc_json: bytes) -> dict[str, bytes]:
    sendPacket(s, enc_json)
    response = receivePacketJSON(s)
    return response

def gen_key_pair(s: socket.socket, key_id:bytes) -> tuple[bytes, bytes]:
    sendPacketJSON(s, {"cmd": b"GenKeyPair", "key_id": key_id})
    response = receivePacketJSON(s)
    if "error" in response:
        raise CommunicationError(response["error"])
    return response["public_key"], response["auth_image"]

def authenticate(s: socket.socket, auth_token: bytes):
    sendPacketJSON(s, {"cmd": b"Authenticate", "auth_token": auth_token})
    response = receivePacketJSON(s)
    if b"error" in response:
        raise AuthenticationError(response["error"])
    try:
        flag = flag_regex.findall(response["msg"])[0]
        return flag
    except IndexError:
        raise FlagNotFoundError("Flag not found")

def print_flag(s: socket.socket, key: bytes, iv: bytes) -> bytes:
    pt_json = encodeJSON({"cmd": b"PrintFlag"})
    enc_json = _encrypt_cbc_pkcs7(key, iv, pt_json)
    response = send_encrypted_command(s, enc_json)
    if b"error" in response:
        raise CommunicationError(response["error"])
    try:
        flag = flag_regex.findall(response["msg"])[0]
        return flag
    except IndexError:
        raise FlagNotFoundError("Flag not found")

def sign(s: socket.socket, key: bytes, iv: bytes, data: bytes) -> bytes:
    pt_json = encodeJSON({"cmd": b"Sign", "data": data})
    enc_json = _encrypt_cbc_pkcs7(key, iv, pt_json)
    response = send_encrypted_command(s, enc_json)
    if b"error" in response:
        raise CommunicationError(response["error"])
    return response["signature"]

def exit(s: socket.socket) -> None:
    sendPacketJSON(s, {"cmd": b"Exit"})
    response = receivePacketJSON(s)

def exit_authenticated(s: socket.socket, key: bytes, iv: bytes) -> None:
    pt_json = encodeJSON({"cmd": b"Exit"})
    enc_json = _encrypt_cbc_pkcs7(key, iv, pt_json)
    response = send_encrypted_command(s, enc_json)
    if b"error" in response:
        raise CommunicationError(response["error"])
