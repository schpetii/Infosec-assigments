from __future__ import annotations

import os.path

import colorama

def check_challenge(output_path):
    colorama.init()
    reference_path = 'secrets/' + output_path + '_solutions'

    try:
        with open(output_path, 'rb') as f:
            output = set(f.read().splitlines())
        with open(reference_path, 'rb') as f:
            reference = set(f.read().splitlines())

        if not output.issubset(reference):
            num_invalid = len(output - reference)
            print(colorama.Fore.RED + f'Challenge failed! Output contains {num_invalid} invalid passowrds.' + colorama.Fore.RESET)
            return

        score = len(output) / len(reference) * 100
        print(colorama.Fore.CYAN + f"score: {score:.1f}%" + colorama.Fore.RESET)

        if score >= 60.0 and len(output) == len(output.intersection(reference)):
            print(colorama.Fore.GREEN + 'Challenge solved!' + colorama.Fore.RESET)
        else:
            print(colorama.Fore.RED + 'Challenge failed!' + colorama.Fore.RESET)

    except (PermissionError, FileNotFoundError) as e:
        print(f'error in check_challenge: {e}')
