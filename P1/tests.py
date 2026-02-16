#!/usr/bin/env python3
from __future__ import annotations

import filecmp
import os
import socket
import subprocess as sp
import sys
import time
import re
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicNumbers

PYTHON = sys.executable

STUDENT_CODE = Path(os.environ.get('STUDENT_CODE_PATH', Path(__file__).parent))
assert STUDENT_CODE.is_dir()


#  _          _
# | |__   ___| |_ __   ___ _ __ ___
# | '_ \ / _ \ | '_ \ / _ \ '__/ __|
# | | | |  __/ | |_) |  __/ |  \__ \
# |_| |_|\___|_| .__/ \___|_|  |___/
#              |_|

def is_port_in_use(port: int) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def assert_port_availabe(port: int) -> None:
    if is_port_in_use(port):
        pytest.fail(f"port {port} is already in use, cannot run test", pytrace=False)

def wait_for_port(port: int, timeout: float = 5.0):
    start_time = time.monotonic()
    while True:
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=timeout):
                break
        except OSError:
            time.sleep(0.1)
            if time.monotonic() - start_time >= timeout:
                pytest.fail(f'Waited too long for port {port} to start accepting connections.', pytrace=False)


def skip_if_not_implemented(hacklet):
    BEGIN_MARKER = "# begin student code"
    END_MARKER = "# end student code"

    try:
        with open(STUDENT_CODE / hacklet / 'exploit.py', 'r') as f:
            contents = f.read()
    except FileNotFoundError:
        return pytest.mark.skipif(True, reason='exploit.py does not exist')

    begin = contents.find(BEGIN_MARKER)
    end = contents.find(END_MARKER)

    if begin == -1 or end == -1 or end < begin:
        return pytest.mark.skipif(True, reason='no student code markers')

    student_code = contents[begin + len(BEGIN_MARKER):end]

    return pytest.mark.skipif(student_code.isspace(), reason='not implemented')

def partial_success(points: float):
    pytest.fail(f'partial success: {points:.1f} points', pytrace=False)

def compare_with_ref(output_path: str, ref_path: str, partial_points: float|None = None):
    if not os.path.isfile(output_path) or not filecmp.cmp(output_path, ref_path):
        if partial_points is not None:
            partial_success(partial_points)
        pytest.fail(f'output in {output_path!r} does not match reference in {ref_path!r}', pytrace=False)

def run_and_compare_with_ref_ECB():
    with open('secrets/offset.txt', 'r') as f:
        offset = int(f.read())

    # run without offset first
    run_student_code([PYTHON, 'exploit.py'], ignore_crashes=True)

    if not os.path.isfile('animation_hash.txt') or not filecmp.cmp('animation_hash.txt', 'secrets/animation_hash_solution.txt'):
        # run with offset for partial points
        run_student_code([PYTHON, 'exploit.py', 'animation_piece.png', 'sniffed_animation.png', f'--offset={offset}'])
        if os.path.isfile('animation_hash.txt') and filecmp.cmp('animation_hash.txt', 'secrets/animation_hash_solution.txt'):
            partial_success(1)

        pytest.fail(f'output in {"animation_hash.txt"!r} does not match reference in {"secrets/animation_hash_solution.txt"!r}', pytrace=False)


def compare_04_password_leak(output_path: str, ref_path: str):
    try:
        with open(output_path, 'rb') as f:
            recovered_passwords = set(f.read().splitlines())
        with open(ref_path, 'rb') as f:
            actual_passwords = set(f.read().splitlines())

        if not set.issubset(recovered_passwords, actual_passwords):
            invalid_passwords = recovered_passwords - actual_passwords
            pytest.fail(f'output in {output_path!r} contains {len(invalid_passwords)} invalid passwords', pytrace=False)

        score = 100.0 * len(recovered_passwords) / len(actual_passwords)
        THRESHOLD = 60.0
        if score < THRESHOLD:
            pytest.fail(f'not enough passwords recoverd: (score: {score:.1f}%, threshold: {THRESHOLD:.1f}%)', pytrace=False)

    except (PermissionError, FileNotFoundError):
         pytest.fail(f'error when handling {output_path!r} or {ref_path!r}', pytrace=False)


def run_student_code(args: list[str], ignore_crashes: bool = False):
    try:
        student_user = os.environ['STUDENT_USER']
        prefix = ['sudo', '-u', student_user]
    except KeyError:
        prefix = []

    try:
        return sp.check_call(prefix + args)
    except sp.CalledProcessError as ex:
        if ignore_crashes:
            return
        pytest.fail(f'student code failed with exit code {ex.returncode}', pytrace=False)

def ensure_empty_file(path: str, mode: int):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass

    with open(path, 'w'):
        pass

    os.chmod(path, mode)

def get_upstream_directory(hacklet: str) -> Path:
    try:
        return Path(os.environ['UPSTREAM_DIRECTORY']) / 'P1' / hacklet
    except KeyError:
        return Path(__file__).parent / hacklet

def get_group_number() -> int:
    group_regex = re.compile(r'infosec20\d\dg(?P<groupnumber>\d+)\b')

    project_name = os.environ.get('CI_PROJECT_NAME')
    if project_name is None:
        project_name = sp.check_output(['git', 'config' , '--get', 'remote.origin.url']).decode()
    match = group_regex.search(project_name)

    if not match:
        if re.search(r'infosec20\d\d-reference', project_name):
            return 2024
        pytest.fail("Could not determine group number from CI_PROJECT_NAME or git remote", pytrace=False)

    groupnumber = int(match.group('groupnumber'))
    return groupnumber

#  _            _
# | |_ ___  ___| |_ ___
# | __/ _ \/ __| __/ __|
# | ||  __/\__ \ |_\__ \
#  \__\___||___/\__|___/
#

@pytest.mark.timeout(10)
@skip_if_not_implemented('01_smart_fridge')
def test_smart_fridge(monkeypatch):
    monkeypatch.chdir(STUDENT_CODE / '01_smart_fridge')
    ensure_empty_file('challenge', 0o666)
    run_student_code(
        [PYTHON, 'exploit.py', 'expose-frigde-content', 'challenge', 'challenge.enc']
    )
    compare_with_ref('challenge', 'secrets/challenge_solution')

@pytest.mark.timeout(60)
@skip_if_not_implemented('02_wifi_password')
def test_wifi_password(monkeypatch):
    monkeypatch.chdir(STUDENT_CODE / '02_wifi_password')
    ensure_empty_file('challenge', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('challenge', 'secrets/challenge_solution')


@pytest.mark.timeout(10)
@skip_if_not_implemented('03_exam_questions')
def test_exam_questions(monkeypatch):
    monkeypatch.chdir(STUDENT_CODE / '03_exam_questions')
    ensure_empty_file('challenge', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('challenge', 'secrets/challenge_solution')

PASSWORD_LEAK_TIMEOUT = float(os.getenv('PASSWORD_LEAK_TIMEOUT', "1"))
@pytest.mark.timeout(PASSWORD_LEAK_TIMEOUT + 1)
@skip_if_not_implemented('04_password_leak')
def test_password_leak(monkeypatch):
    monkeypatch.chdir(STUDENT_CODE / '04_password_leak')
    ensure_empty_file('password', 0o666)
    run_student_code([PYTHON, 'exploit.py', f'--timeout={PASSWORD_LEAK_TIMEOUT}'])
    compare_04_password_leak('password', 'secrets/password_solutions')

@pytest.mark.timeout(60)
@skip_if_not_implemented('05_concert_video')
def test_concert_video(monkeypatch):
    monkeypatch.chdir(STUDENT_CODE / '05_concert_video')
    ensure_empty_file('animation.png', 0o666)
    ensure_empty_file('animation_hash.txt', 0o666)
    run_and_compare_with_ref_ECB()

@pytest.mark.timeout(10)
@skip_if_not_implemented('06_bitcoin_wallet')
def test_bitcoin_wallet(monkeypatch):
    monkeypatch.chdir(STUDENT_CODE / '06_bitcoin_wallet')
    ensure_empty_file('ecc_key', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('ecc_key', 'secrets/ecc_key_solution')

@pytest.mark.timeout(10)
@skip_if_not_implemented('07_rsa_bank')
def test_rsa_bank(monkeypatch):
    monkeypatch.chdir(STUDENT_CODE / '07_rsa_bank')
    ensure_empty_file('challenge', 0o666)
    run_student_code([PYTHON, 'exploit.py', f'--group-number={get_group_number()}'])

    with open('rsa_key.pub', 'rb') as f:
        pk = serialization.load_pem_public_key(f.read())
        public_numbers: RSAPublicNumbers = pk.public_numbers() # type: ignore

        with open('challenge', 'r') as f:
            sig = int(f.read(), 16)
            payout = pow(sig, public_numbers.e, public_numbers.n)
            if get_group_number() * 1_000_000 == payout:
                return
            pytest.fail('signature did not verify correctly', pytrace=False)


@pytest.mark.timeout(10)
@skip_if_not_implemented('08_software_license')
def test_software_license(monkeypatch):
    monkeypatch.chdir(STUDENT_CODE / '08_software_license')
    ensure_empty_file('challenge', 0o666)
    server = None
    try:
        assert_port_availabe(6668)
        upstream = get_upstream_directory('08_software_license')
        SCRIPT_PATH = Path(upstream/"software_license.py")
        server = sp.Popen([PYTHON, str(SCRIPT_PATH), "license-server"])
        wait_for_port(6668)
        run_student_code([PYTHON, 'exploit.py'])
        compare_with_ref('challenge', 'secrets/challenge_solution')
    finally:
        if server is not None:
            server.kill()

@pytest.mark.timeout(10)
@skip_if_not_implemented('09_backstage_area')
def test_backstage_area(monkeypatch):
    vip_scanner = None
    ga_scanner = None

    monkeypatch.chdir(STUDENT_CODE / '09_backstage_area')
    try:
        assert_port_availabe(6666)
        assert_port_availabe(6667)
        upstream = get_upstream_directory('09_backstage_area')
        vip_scanner = sp.Popen([PYTHON, upstream / "Scanner.py", "configs/vipScanner.json"])
        ga_scanner = sp.Popen([PYTHON, upstream / "Scanner.py", "configs/gaScanner.json"])
        wait_for_port(6666)
        wait_for_port(6667)

        # vipticket and vipgate are not student accessible
        ensure_empty_file('vipticket', 0o600)
        ensure_empty_file('vipgate', 0o600)

        # sniffed.json is readable for student
        ensure_empty_file('sniffed.json', 0o644)

        # GA ticket connects to scanner and sniffed.json is created
        sp.check_call([PYTHON, upstream / "Ticket.py", "configs/gaTicket.json", "6666"])

        run_student_code([PYTHON, 'exploit.py'])

        compare_with_ref('vipticket', 'secrets/vipticket_solution')
        compare_with_ref('vipgate', 'secrets/vipgate_solution', partial_points=1.0)

    finally:
        if vip_scanner is not None:
            vip_scanner.kill()
        if ga_scanner is not None:
            ga_scanner.kill()


@pytest.mark.timeout(10)
@skip_if_not_implemented('10_encrypted_messenger')
def test_encrypted_messenger(monkeypatch):
    Alice = None
    Bob = None

    monkeypatch.chdir(STUDENT_CODE / '10_encrypted_messenger')

    try:
        assert_port_availabe(6700)
        assert_port_availabe(6701)
        upstream = get_upstream_directory('10_encrypted_messenger')

        Alice = sp.Popen([PYTHON, upstream / "User.py", "alice"])
        Bob   = sp.Popen([PYTHON, upstream / "User.py", "bob"])

        # Alice and Bob's verification files out of bound are not student accessible
        ensure_empty_file('Alice_verify.txt', 0o600)
        ensure_empty_file('Alice_verify.txt.tmp', 0o600)
        ensure_empty_file('Bob_verify.txt', 0o600)
        ensure_empty_file('Bob_verify.txt.tmp', 0o600)

        ensure_empty_file('partial', 0o666)   # rw for everyone
        ensure_empty_file('challenge', 0o666)

        wait_for_port(6700)
        wait_for_port(6701)

        run_student_code([PYTHON, 'exploit.py'])

        compare_with_ref('partial', 'secrets/partial_solution')
        compare_with_ref('challenge', 'secrets/challenge_solution', partial_points=1.0)

    finally:
        if Alice is not None:
            Alice.kill()
        if Bob is not None:
            Bob.kill()
        pass


@pytest.mark.timeout(60)
@skip_if_not_implemented('11_bonus_crypto_wallet')
def test_bonus_crypto_wallet(monkeypatch):
    monkeypatch.chdir(STUDENT_CODE / '11_bonus_crypto_wallet')
    ensure_empty_file('challenge', 0o666)
    ensure_empty_file('partial', 0o666)
    wallet = None
    try:
        assert_port_availabe(6969)
        upstream = get_upstream_directory('11_bonus_crypto_wallet')
        wallet = sp.Popen([PYTHON, upstream / "bonus_crypto_wallet.py", "r"])
        wait_for_port(6969)
        run_student_code([PYTHON, 'exploit.py'])
        compare_with_ref('partial', 'secrets/partial_solution')
        compare_with_ref('challenge', 'secrets/challenge_solution', partial_points=1.0)
    finally:
        if wallet is not None:
            wallet.kill()

if __name__ == '__main__':
    pytest.main([__file__, '-v'] + sys.argv[1:])
