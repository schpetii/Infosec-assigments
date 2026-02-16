from __future__ import annotations

from pathlib import Path

import colorama

def check_challenge(output_path: Path) -> None:
    colorama.init()
    reference_path = output_path.parent / 'secrets' / (output_path.name + "_solution")

    try:
        with open(output_path, 'rb') as f:
            output = f.read()
        with open(reference_path, 'rb') as f:
            reference = f.read()

        if output == reference:
            print(colorama.Fore.GREEN + 'Challenge solved!\n' + colorama.Fore.RESET +
            "Congratulations you were able to decrypt the exam questions in time.")
        else:
            print(colorama.Fore.RED + 'Challenge failed!\n' + colorama.Fore.RESET +
                  "Unfortunatelly, that was the wrong approach to decrypt the exam Questions.")

    except (PermissionError, FileNotFoundError) as e:
        print(f'warning: could not check_challenge: {e}')
