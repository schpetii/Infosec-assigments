#!/usr/bin/env python3
from __future__ import annotations

import os
import os.path
import sys
import click
import secrets
import time

from ecdsa import SigningKey, VerifyingKey, BadSignatureError, NIST256p
from ecdsa.util import randrange
from hashlib import sha256

curve = NIST256p
hashfunc = sha256

pkfile = 'ecc_key.pub'
skfile = 'ecc_key'

beta = 572954
epsilon = 428930462

def eprint(*args, **kwargs):
    print(*args, file=sys.stderr, **kwargs)


def sign_transaction_file(fname, sk, k):
    with open(fname, 'rb') as f:
        message = f.read()

    signature = sk.sign(message, k=k)

    with open(fname + '.sig', 'wb') as f:
        f.write(signature)


def verify_transaction_file(fname, vk):
    with open(fname, 'rb') as f:
        message = f.read()

    with open(fname + '.sig', 'rb') as f:
        sig = f.read()

    try:
        return vk.verify(sig, message)
    except (BadSignatureError):
        return False


@click.group(context_settings=dict(help_option_names=['-h', '--help']))
def main():
    """
    ===  Welcome to your Android Bitcoin Wallet!  ===


        You now have several options. You can generate a new key, create a signature transaction file,
    or verify a transaction file.

        You can select these options using the following commands:
    """
    pass

@main.command()
@click.argument('file', nargs=-1, type=click.Path(exists=True))
def createTransaction(file):
    """create, create a transaction file

        please add the transaction file as an argument
    """
    files = [t for t in file if os.path.isfile(
            t) and not t.endswith('.sig')]

    for fpath in files:
        print("Welcome! Please enter all necessary information, so that we can create a transaction for you.")
        txid = secrets.token_hex(32)
        version = 1
        timestamp = int(time.time())
        senderAddress = f'1from{secrets.token_hex(8)}'
        destinationAddress = input("Please enter destination address (e.g. 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa): ").strip()
        amountToSend = int(input("Please enter the amount to be sent(e.g. 100000): ").strip())
        label = input("Please enter the label of the transaction (e.g. Subscription renewal): ").strip()
        print("Thank you, your transaction has now been created.")

        table = [
            f"txid: {txid}\n",
            f"version: {version}\n",
            f"timestamp: {timestamp}\n",
            f"senderAddress: {senderAddress}\n",
            f"destinationAddress: {destinationAddress}\n",
            f"amountToSend: {amountToSend}\n",
            f"label: {label}\n"
        ]

        with open(fpath, 'w', encoding='utf-8') as f:
            f.writelines(table)

@main.command()
@click.argument('file', nargs=-1, type=click.Path(exists=True))
def signTransaction(file):
    """sign, produce signature transaction files"""
    files = [t for t in file if os.path.isfile(
            t) and not t.endswith('.sig')]

    if not os.path.isfile(skfile):
            print('no private key found, run key generation first!')
            return -1

    with open(skfile, 'rb') as f:
        sk = SigningKey.from_pem(f.read(), hashfunc)

    k = randrange(curve.order)
    for f in files:
        k = (beta * k + epsilon) % curve.order
        sign_transaction_file(f, sk, k)

    # ~ return

@main.command()
@click.argument('file', nargs=-1, type=click.Path(exists=True))
def verifyTransaction(file):
    """verify, verify transaction files"""
    files = [t for t in file if os.path.isfile(
            t) and not t.endswith('.sig')]

    if not os.path.isfile(pkfile):
            print('no public key found, run key generation first!')
            return -1

    with open(pkfile, 'rb') as f:
        vk = VerifyingKey.from_pem(f.read())
    # there is a bug in the python library, the hashfunc does not get set when reading from pem
    vk.default_hashfunc = hashfunc

    for f in files:
        if not os.path.isfile(f + '.sig'):
            print(f + ': no signature found')
        else:
            verified = verify_transaction_file(f, vk)
            if verified:
                print(f + ': OK')
            else:
                eprint(f + ': verification failed!')

@main.command()
def keygen():
    """keygen, generate new private key/wallet secret key"""
    sk = SigningKey.generate(curve=curve, hashfunc=hashfunc)
    with open(skfile, 'wb') as f:
        f.write(sk.to_pem())

    vk = sk.get_verifying_key()
    with open(pkfile, 'wb') as f:
        f.write(vk.to_pem())

    return

if __name__ == "__main__":
    sys.exit(main())
