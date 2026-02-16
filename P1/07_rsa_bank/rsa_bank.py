#!/usr/bin/env python3
from __future__ import annotations

import click
import json
import os
import subprocess as sp
import re
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

pkfile = 'rsa_key.pub'
skfile = 'secrets/rsa_key'

def get_group_number() -> int:
    group_regex = re.compile(r'infosec20\d\dg(?P<groupnumber>\d+)\b')

    project_name = os.environ.get('CI_PROJECT_NAME')
    if project_name is None:
        project_name = sp.check_output(['git', 'config' , '--get', 'remote.origin.url']).decode()
    match = group_regex.search(project_name)

    if not match:
        if re.match(r'infosec20\d\d-reference', project_name):
            return 2024
        print("Could not determine group number from CI_PROJECT_NAME or git remote")
        raise SystemExit(1)

    groupnumber = int(match.group('groupnumber'))
    return groupnumber

def generate():
    with open(skfile, 'rb') as f:
        sk = serialization.load_pem_private_key(f.read(), password=None)

    transactions = {}
    amounts = list(range(2,10)) + [11, 13, 17, 19, 23, 29, 31, 37]
    for i in amounts:
        transactions[i] = pow(i, sk.private_numbers().d, sk.private_numbers().public_numbers.n)

    with open("previous_transactions", "w") as f:
        json.dump(transactions, f, indent=2)


def rsa_kg():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    os.makedirs('secrets', exist_ok=True)
    with open(skfile, 'wb') as f:
        f.write(key.private_bytes(encoding=serialization.Encoding.PEM, format=serialization.PrivateFormat.TraditionalOpenSSL, encryption_algorithm=serialization.NoEncryption()))

    pk = key.public_key()

    with open(pkfile, 'wb') as f:
        f.write(pk.public_bytes(encoding=serialization.Encoding.PEM, format=serialization.PublicFormat.SubjectPublicKeyInfo))


def verify_transaction(amount, signature):

    with open(pkfile, 'rb') as f:
        pk = serialization.load_pem_public_key(f.read())

    payout = pow(signature, pk.public_numbers().e, pk.public_numbers().n)

    if amount != 0 and payout == amount:
        print("Thank you. Here are your " + str(amount) + "€")
    else:
        print("This is not valid. Please do not try to cheat the bank")
    print("Thank you for you business with the national bank. Goodbye!")

@click.group(invoke_without_command=True, context_settings=dict(help_option_names=['-h', '--help']))
def main():
    """
    === Welcome to the National Bank ===


    You have several options. You can generate transactions, generate a private key
    or test your account, including verifying a transaction. You can select these
    options using the following commands:
    """

@main.command()
def verify_Transaction():
    """verifyTransaction"""
    print("         _._._                       _._._\n" +
          "        _|   |_                     _|   |_          \n" +
          "        | ... |_._._._._._._._._._._| ... |          \n" +
          "        | ||| |  o NATIONAL BANK o  | ||| |          \n" +
          "        | ~~~ |  ~~~    ~~~    ~~~  | ~~~ |          \n" +
          "   ())  |[-|-]| [-|-]  [-|-]  [-|-] |[-|-]|  ())     \n" +
          "  (())) |     |---------------------|     | (()))    \n" +
          " (())())| ~~~ |  ~~~    ~~~    ~~~  | ~~~ |(())())   \n" +
          " (()))()|[-|-]|  :::   .-*-.   :::  |[-|-]|(()))()   \n" +
          " ()))(()|     | |~|~|  |_|_|  |~|~| |     |()))(()   \n" +
          "    ||  |_____|_|_|_|__|_|_|__|_|_|_|_____|  ||      \n" +
          " ~ ~^^ @@@@@@@@@@@@@@/=======\\@@@@@@@@@@@@@@ ^^~ ~   \n" +
          "      ^~^~                                ~^~^")
    print("Welcome! Please enter how much you withdraw.\n" +
            " Now possible using our bank manager's signature!")
    withdraw = input("Withdraw this amount: ")
    sig = input("Using this signature: ")
    verify_transaction(int(withdraw), int(sig))

@main.command()
def keygen():
    """keygen"""
    rsa_kg()

@main.command()
def generate_Transactions():
    """generate transactions"""
    generate()

if __name__ == "__main__":
    main()