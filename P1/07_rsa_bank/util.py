from __future__ import annotations

from cryptography.hazmat.primitives import serialization
import colorama

def check_challenge(output_path, group_number: int):
    colorama.init()

    try:
        with open('rsa_key.pub', 'rb') as f:
            pk = serialization.load_pem_public_key(f.read())

            with open(output_path, 'r') as f:
                sig = int(f.read(), 16)
                payout = pow(sig, pk.public_numbers().e, pk.public_numbers().n)
                if group_number * 1_000_000 == payout:
                    print(colorama.Fore.GREEN + 'Challenge solved!\n' + colorama.Fore.RESET +
                          "Congratulations, you are now a millionaire.")
                else:
                    print(colorama.Fore.RED + 'Challenge failed!' + colorama.Fore.RESET)

    except (PermissionError, FileNotFoundError) as e:
        print(f'warning: could not check_challenge: {e}')
