from __future__ import annotations
from pathlib import Path

from cryptography.hazmat.primitives import padding # pkcs7 is standard
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

def ctr_encrypt(message, key, nonce):
  counter = (0).to_bytes(8, 'big')  # start counter at 0
  initial_counter_block = nonce + counter
  cipher = Cipher(algorithms.AES(key), modes.CTR(initial_counter_block))
  enc = cipher.encryptor()
  return enc.update(message) + enc.finalize()

def ctr_decrypt(message, key, nonce):
  counter = (0).to_bytes(8, 'big')  # start counter at 0
  initial_counter_block = nonce + counter
  cipher = Cipher(algorithms.AES(key), modes.CTR(initial_counter_block))
  dec = cipher.decryptor()
  return dec.update(message) + dec.finalize()

def cbc_mac(message, key):
  cipher = Cipher(algorithms.AES(key), modes.CBC(b'\x00' * 16))
  enc = cipher.encryptor()
  ct =  enc.update(message) + enc.finalize()
  return ct[-(algorithms.AES.block_size//8):]

def enc_text(fname, key, nonce):
  with open(fname, 'rb') as f:
    message = f.read()

  pad = padding.PKCS7(algorithms.AES.block_size).padder()
  padded_message = pad.update(message) + pad.finalize()

  ct = ctr_encrypt(padded_message, key, nonce)

  with open(Path(str(fname) + '.authenc'), 'wb') as f:
    f.write(ct)

def dec_text(fname, key, nonce):
  with open(fname, 'rb') as f:
    ct = f.read()

  # decrypt authenticated ciphertext
  pt = ctr_decrypt(ct, key, nonce)

  unpad = padding.PKCS7(algorithms.AES.block_size).unpadder()
  pt = unpad.update(pt) + unpad.finalize()

  with open(fname[:-len(".enc")] + ".dec", 'wb') as f:
    f.write(pt)

def enc_and_auth(fname, key, nonce):
  with open(fname, 'rb') as f:
    message = f.read()

  pad = padding.PKCS7(algorithms.AES.block_size).padder()
  padded_message = pad.update(message) + pad.finalize()

  ct = ctr_encrypt(padded_message, key, nonce)
  tag = cbc_mac(padded_message, key)

  with open(Path(str(fname.stem) + '.authenc'), 'wb') as f:
    f.write(ct + tag)

def dec_and_verify(fname, key, nonce):
  with open(fname, 'rb') as f:
    ct = f.read()

  # decrypt authenticated ciphertext
  pt = ctr_decrypt(ct[:-(algorithms.AES.block_size//8)], key, nonce)

  tag = cbc_mac(pt, key)

  assert tag == ct[-(algorithms.AES.block_size//8):]

  unpad = padding.PKCS7(algorithms.AES.block_size).unpadder()
  pt = unpad.update(pt) + unpad.finalize()

  with open(fname.with_suffix('.authdec'), 'wb') as f:
    f.write(pt)
