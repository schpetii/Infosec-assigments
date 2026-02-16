from __future__ import annotations

import os.path

import colorama

def check_challenge(output_path):
    colorama.init()
    reference_path = 'secrets/' + output_path + '_solution'

    try:
        with open(output_path, 'rb') as f:
            output = f.read()
        with open(reference_path, 'rb') as f:
            reference = f.read()

        if output == reference and 'partial' in output_path:
            print(colorama.Fore.YELLOW + 'Challenge partially solved!' + colorama.Fore.RESET)
        elif output == reference:
            print(colorama.Fore.GREEN + 'Challenge solved!' + colorama.Fore.RESET)
        else:
            print(colorama.Fore.RED + 'Challenge failed!' + colorama.Fore.RESET)

    except (PermissionError, FileNotFoundError) as e:
        print(f'warning: could not check_challenge: {e}')
