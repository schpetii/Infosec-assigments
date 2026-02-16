#!/usr/bin/env python3

 
from __future__ import annotations

import filecmp
import os
import glob
import subprocess as sp
import sys
import secrets
import re
from pathlib import Path
import shutil
import tempfile
import pytest

PYTHON = sys.executable
# Ensure that python is available
assert PYTHON is not None

STUDENT_CODE = Path(os.environ.get('STUDENT_CODE_PATH', Path(__file__).parent))
assert STUDENT_CODE.is_dir()

CHALLENGE_DIRECTORY_07 = Path(os.environ.get('CHALLENGE_DIRECTORY_07', Path(__file__).parent/'07_RE1'))
assert CHALLENGE_DIRECTORY_07.is_dir()

CHALLENGE_DIRECTORY_08 = Path(os.environ.get('CHALLENGE_DIRECTORY_08', Path(__file__).parent/'08_RE2'))
assert CHALLENGE_DIRECTORY_08.is_dir()

CHALLENGE_DIRECTORY_09 = Path(os.environ.get('CHALLENGE_DIRECTORY_09', Path(__file__).parent/'09_RE3'))
assert CHALLENGE_DIRECTORY_09.is_dir()


#  _          _
# | |__   ___| |_ __   ___ _ __ ___
# | '_ \ / _ \ | '_ \ / _ \ '__/ __|
# | | | |  __/ | |_) |  __/ |  \__ \
# |_| |_|\___|_| .__/ \___|_|  |___/
#              |_|


def get_upstream_directory(hacklet: str) -> Path:
    try:
        return Path(os.environ['UPSTREAM_DIRECTORY']) / 'P2' / hacklet
    except KeyError:
        return Path(__file__).parent / hacklet


# Copy challenge executable from challenge folder
def get_group_specific_main(dest:Path, args):
    if os.path.exists(dest/"/main.elf"):
        os.remove(dest/"/main.elf")
    searchpath : Path = args[0]
    gno = get_group_number()
    gbinary = None
    # If the group number is "None", then we are executing on a student machine
    if gno == None:
        gbinary = list(searchpath.glob(f'main.elf'))[0]
    else:
        gbinary = list(searchpath.glob(f'main.elf.{gno}'))[0]
    assert gbinary is not None
    try:
        shutil.copy(gbinary, dest/"main.elf")
    except:
        shutil.copy(searchpath / "main.elf", dest/"main.elf")



def get_group_number() -> int | None:
    group_regex = re.compile(r'infosec20\d\dg(?P<groupnumber>\d+)\b')

    project_name = os.environ.get('CI_PROJECT_NAME')
    if project_name is None:
        return None
    match = group_regex.search(project_name)

    if not match:
        if re.search(r'infosec20\d\d-reference', project_name):
            return 2024
        pytest.fail("Could not determine group number from CI_PROJECT_NAME or git remote", pytrace=False)

    groupnumber = int(match.group('groupnumber'))
    return groupnumber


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



# Set permissions for main.elf and flag.txt
# Main is executable and has the sgid bit set
def take_file_ownership(dir:Path):
    try:
        os.chmod(dir/"main.elf",0o2575)
        os.chmod(dir/"flag.txt",0o440)
    except:
        pass


# Copy main from upstream repo folder to destination folder
def get_upstream_main(hacklet,dest:Path):
    if os.path.exists(dest/"/main.elf"):
        os.remove(dest/"/main.elf")
    us = get_upstream_directory(hacklet) / "main.elf"
    try:
        shutil.copy(us, dest)
    except:
        shutil.copy(STUDENT_CODE / hacklet / "main.elf", dest)

# Copy student exploit to destination folder
def get_student_exploit(hacklet,dest:Path):
    if os.path.exists(dest/"/exploit.py"):
        os.remove(dest/"/exploit.py")
    us = STUDENT_CODE / hacklet / "exploit.py"
    shutil.copy(us, dest)

# Set up the temporary folder for the current hacklet
def createHackletEnv(hacklet, elf_copy_function:function=None, *args):
    temp_dir = tempfile.TemporaryDirectory()
    d = Path(temp_dir.name)
    if elf_copy_function == None:
        get_upstream_main(hacklet,d)
    else:
        elf_copy_function(d,args)
    get_student_exploit(hacklet,d)
    create_random_flag(d)
    take_file_ownership(d)
    ensure_empty_file(d/"solution.txt", 0o666)
    # Set sticky bit to disallow file deletion
    os.chmod(d,0o1755)
    return d,temp_dir



# First, check whether the solution is a symlink or a hardlink.
# Then proceed to check if the content matches the provided flag file.
def compare_with_ref(output_path: str, ref_path: str, partial_points: float|None = None):
    if checkForLinkOrSymlink(output_path):
        pytest.fail(f'solution {output_path!r} is a symlink or a hardlink to {ref_path!r}', pytrace=False)
    if not os.path.isfile(output_path) or not filecmp.cmp(output_path, ref_path):
        pytest.fail(f'output in {output_path!r} does not match reference in {ref_path!r}', pytrace=False)


def run_student_code(args: list[str], ignore_crashes: bool = False):
    try:
        student_user = os.environ['STUDENT_USER']
        prefix = ['sudo', '-u', student_user]
    except KeyError:
        prefix = []

    try:
        sp.check_call(prefix + args)
    except sp.CalledProcessError as ex:
        if ignore_crashes:
            return
        pytest.fail(f'student code failed with exit code {ex.returncode}', pytrace=False)

# Create a randomized flag in <dir>
def create_random_flag(dir:Path):
    try:
        with open(dir/'flag.txt', 'w') as f:
            f.write(f'InfoSec{{{secrets.token_hex(8)}}}')
    except:
        pass

# Check if solution.txt is a hardlink or a symlink to flag.txt
# Return true if either applies, return false otherwise.
def checkForLinkOrSymlink(file:Path):
    if os.path.exists("solution.txt") and os.path.samefile('flag.txt', 'solution.txt'):
        print("No hard links allowed!")
        pytest.fail(f'flag.txt was hard linked', pytrace=False)
        return True
    if os.path.islink("solution.txt"):
        print("Tampering with solution.txt?")
        return True
    return False


def ensure_empty_file(path: str, mode: int):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass

    with open(path, 'w'):
        pass

    os.chmod(path, mode)


#  _            _
# | |_ ___  ___| |_ ___
# | __/ _ \/ __| __/ __|
# | ||  __/\__ \ |_\__ \
#  \__\___||___/\__|___/
#

@pytest.mark.timeout(10)
@skip_if_not_implemented('01_BOF')
def test_01_BOF(monkeypatch):
    d,_ = createHackletEnv("01_BOF")
    monkeypatch.chdir(d)
    ensure_empty_file('solution.txt', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('solution.txt', 'flag.txt')

@pytest.mark.timeout(60)
@skip_if_not_implemented('02_Format')
def test_02_Format(monkeypatch):
    d,_ = createHackletEnv("02_Format")
    monkeypatch.chdir(d)
    ensure_empty_file('solution.txt', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('solution.txt', 'flag.txt')


@pytest.mark.timeout(10)
@skip_if_not_implemented('03_UAF')
def test_03_UAF(monkeypatch):
    d,_ = createHackletEnv("03_UAF")
    monkeypatch.chdir(d)
    ensure_empty_file('solution.txt', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('solution.txt', 'flag.txt')

@skip_if_not_implemented('04_Inject')
def test_04_Inject(monkeypatch):
    d,_ = createHackletEnv("04_Inject")
    monkeypatch.chdir(d)
    ensure_empty_file('solution.txt', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('solution.txt', 'flag.txt')

@pytest.mark.timeout(60)
@skip_if_not_implemented('05_Race')
def test_05_Race(monkeypatch):
    d,_ = createHackletEnv("05_Race")
    monkeypatch.chdir(d)
    os.chmod(d, 0o1777)
    ensure_empty_file('solution.txt', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('solution.txt', 'flag.txt')

@pytest.mark.timeout(30)
@skip_if_not_implemented('06_Combination1')
def test_06_Combination1(monkeypatch):
    d,_ = createHackletEnv("06_Combination1")
    monkeypatch.chdir(d)
    ensure_empty_file('solution.txt', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('solution.txt', 'flag.txt')

@pytest.mark.timeout(10)
@skip_if_not_implemented('07_RE1')
def test_07_RE1(monkeypatch):
    d,_ = createHackletEnv("07_RE1", get_group_specific_main, CHALLENGE_DIRECTORY_07)
    monkeypatch.chdir(d)
    os.chmod(d, 0o1777)
    ensure_empty_file('solution.txt', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('solution.txt', 'flag.txt')

@pytest.mark.timeout(10)
@skip_if_not_implemented('08_RE2')
def test_08_RE2(monkeypatch):
    d,_ = createHackletEnv("08_RE2", get_group_specific_main,CHALLENGE_DIRECTORY_08)
    monkeypatch.chdir(d)
    os.chmod(d, 0o1777)
    ensure_empty_file('solution.txt', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('solution.txt', 'flag.txt')

@pytest.mark.timeout(10)
@skip_if_not_implemented('09_RE3')
def test_09_RE3(monkeypatch):
    d,_ = createHackletEnv("09_RE3", get_group_specific_main,CHALLENGE_DIRECTORY_09)
    monkeypatch.chdir(d)
    os.chmod(d, 0o1777)
    ensure_empty_file('solution.txt', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('solution.txt', 'flag.txt')

@pytest.mark.timeout(10)
@skip_if_not_implemented('10_Bonus1')
def test_10_Bonus1(monkeypatch):
    d,_ = createHackletEnv("10_Bonus1")
    monkeypatch.chdir(d)
    ensure_empty_file('solution.txt', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('solution.txt', 'flag.txt')


@pytest.mark.timeout(10)
@skip_if_not_implemented('11_Bonus2')
def test_11_Bonus2(monkeypatch):
    d,_ = createHackletEnv("11_Bonus2")
    monkeypatch.chdir(d)
    ensure_empty_file('solution.txt', 0o666)
    run_student_code([PYTHON, 'exploit.py'])
    compare_with_ref('solution.txt', 'flag.txt')


if __name__ == '__main__':
    pytest.main([__file__, '-v'] + sys.argv[1:])
