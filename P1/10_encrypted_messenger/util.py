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
            print(colorama.Fore.GREEN + f'Challenge {output_path} solved!' + colorama.Fore.RESET)
        else:
            print(colorama.Fore.RED + f'Challenge {output_path} failed!' + colorama.Fore.RESET)

    except (PermissionError, FileNotFoundError) as e:
        print(f'error in check_challenge: {e}')