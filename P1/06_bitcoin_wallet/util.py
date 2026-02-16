from __future__ import annotations

import os
import os.path
import filecmp

import colorama

def check_challenge(output_path):
    colorama.init()
    reference_path = 'secrets/' + output_path + '_solution'

    try:
        with open(output_path, 'rb') as f:
            output = f.read()
        with open(reference_path, 'rb') as f:
            reference = f.read()

        if output == reference:
            print(colorama.Fore.GREEN + "Challenge solved!\n" + colorama.Fore.RESET +
            "Congratulations you were able to reconstruct the private key \n"
            "and found out how the attackers stole the bitcoins.")
        else:
            print(colorama.Fore.RED + 'Challenge failed!\n' + colorama.Fore.RESET +
                  "Unfortunatelly this wasn't the correct private key and we \n"
                  "still can't reconstruct how the attackers were able to find out the private keys.")

    except (PermissionError, FileNotFoundError) as e:
        print(f'error in check_challenge: {e}')
