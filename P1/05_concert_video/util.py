from __future__ import annotations


from pathlib import Path
import colorama

def check_challenge(output_path: Path, partial_solve: bool):
    colorama.init()
    reference_path = 'secrets/' + str(output_path.with_stem(output_path.stem + '_solution'))

    try:
        with open(output_path, 'rb') as f:
            output = f.read()
        with open(reference_path, 'rb') as f:
            reference = f.read()

        if output == reference:
            if partial_solve:
                print(colorama.Fore.YELLOW + 'Challenge partially solved!' + colorama.Fore.RESET)
            else:
                print(colorama.Fore.GREEN + 'Challenge solved!' + colorama.Fore.RESET)
        else:
            print(colorama.Fore.RED + 'Challenge failed!' + colorama.Fore.RESET)

    except (PermissionError, FileNotFoundError) as e:
        print(f'error in check_challenge: {e}')
