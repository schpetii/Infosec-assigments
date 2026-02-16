#!/usr/bin/env python3
from __future__ import annotations

import sys
import os
import click
from hashlib import sha512
import random
import string
import math
import base64

PASSWORD_LENGTH = 13
PASSWORD_ALPHABET = string.ascii_letters + string.digits + string.punctuation

def generate_passwords(n: int, pw_file: str, pw_hash_file: str):
    all_pw = set()
    while len(all_pw) != n:
        entropy = ""
        # We use a great source of randomness!
        random_source = random.SystemRandom()
        for _ in range(PASSWORD_LENGTH):
            index = int(math.prod(random_source.random() for _ in range(8)) * len(PASSWORD_ALPHABET) + 207) * 367 % len(PASSWORD_ALPHABET)
            entropy += PASSWORD_ALPHABET[index]
        password = base64.b64encode(sha512(entropy.encode()).digest()).decode()[:22]
        all_pw.add(password)

    with open(pw_hash_file, 'w') as f_hash:
        old_umask = os.umask(0o077)
        try:
            os.makedirs(os.path.dirname(pw_file), exist_ok=True)
            with open(pw_file, 'w') as f:
                for pw in all_pw:
                    f.write(f"{pw}\n")
                    f_hash.write(f"{sha512(pw.encode()).hexdigest()}\n")
        finally:
            os.umask(old_umask)



# example on how to verify passwords via their hashes
def verify(password: str, password_hash: str):
    if not isinstance(password, str):
        raise ValueError("password has to be of type string!")

    hasher = sha512()
    hasher.update(password.encode())
    computed_hash = hasher.hexdigest()

    if computed_hash == password_hash:
        return True
    else:
        return False


@click.group(invoke_without_command=True, context_settings=dict(help_option_names=['-h', '--help']))
def main():
    """
    === Welcome to your password generator! ===

    You have now the possibility to generate new passwords.
    You can do this using the following command:


    passwordgen


    positional arguments:

        nr_of_passwords                 default: 1000
        password_file                   default: secrets/password_solutions
        password_hash_file              default: password_hashes
 """
@main.command()
@click.argument('nr_of_passwords', default=1000, required=False)
@click.argument('password_file', default='secrets/password_solutions', required=False)
@click.argument('password_hash_file', default='password_hashes', required=False)

def passwordgen(nr_of_passwords, password_file, password_hash_file):
    """ generate passwords


    positional arguments:

        nr_of_passwords                              default: 1000
        password_file                      default: secrets/password_solutions
        password_hash_file                 default: password_hashes
 """
    generate_passwords(nr_of_passwords, password_file, password_hash_file)
    return

if __name__ == "__main__":
    sys.exit(main())

