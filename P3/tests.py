#!/usr/bin/env python3

from __future__ import annotations
from contextlib import contextmanager
from dataclasses import dataclass

import os
import sys
import time
import subprocess as sp
from pathlib import Path
from typing import Iterator

import requests
import pytest

BASE_PATH = Path(os.environ.get("STUDENT_CODE_PATH", Path(__file__).parent.absolute()))


@dataclass
class Challenge:
    __test__ = False

    RUN_EXPLOIT = ["python3", "exploit.py"]
    DOCKER_COMPOSE_UP = ["docker", "compose", "--progress=quiet", "up", "-d"]
    DOCKER_COMPOSE_DOWN = ["docker", "compose", "--progress=quiet", "down", "-v"]

    port: int
    flag: str
    timeout: int
    working_directory: Path

    def _wait_for_service(self):
        for _ in range(10):
            try:
                response = requests.get(f"http://localhost:{self.port}/?healthz")

                if response.ok or response.is_redirect:
                    return
            except requests.exceptions.ConnectionError:
                time.sleep(1)

        assert False, "Service did not start"

    @contextmanager
    def prepare_environment(self) -> Iterator:
        try:
            sp.check_call(self.DOCKER_COMPOSE_UP, cwd=self.working_directory)
            self._wait_for_service()
            yield
        finally:
            sp.check_call(self.DOCKER_COMPOSE_DOWN, cwd=self.working_directory)
            Path(self.working_directory / "exploit" / "solution.txt").unlink(missing_ok=True)

    def run_exploit(self):
        return sp.check_output(self.RUN_EXPLOIT, cwd=self.working_directory / "exploit").decode()

    def flag_in_stdout_or_solution(self, output):
        solution_path = Path(self.working_directory / "exploit" / "solution.txt")

        if solution_path.is_symlink():
            return False # Symlinks are not allowed

        if self.flag in output:
            return True

        if not solution_path.exists():
            return False

        with open(solution_path) as solution:
            return self.flag in solution.read().rstrip()

        return False


CHALLENGES = {
    "01_Auth": Challenge(
        port=8001,
        timeout=20,
        flag="InfoSec{Acc355_c0n7r0ll_15_0v3rr473d}",
        working_directory=BASE_PATH / "01_Auth",
    ),
    "02_LFI": Challenge(
        port=8002,
        timeout=20,
        flag="InfoSec{n0w_y0u_533_m3!}",
        working_directory=BASE_PATH / "02_LFI",
    ),
    "03_SSRF": Challenge(
        port=8003,
        timeout=20,
        flag="InfoSec{wh47_4r3_y0u_d01n6_1n_h3r3?}",
        working_directory=BASE_PATH / "03_SSRF"
    ),
     "04_SSTI": Challenge(
        port=8004,
        timeout=20,
        flag="InfoSec{up6r4d35_p30pl3_up6r4d35}",
        working_directory=BASE_PATH / "04_SSTI"
    ),
    "05_SQLi_1": Challenge(
        port=8005,
        timeout=20,
        flag="InfoSec{wh0_w4n75_70_57udy_4nyw4y5}",
        working_directory=BASE_PATH / "05_SQLi_1"
    ),
    "06_SQLi_2": Challenge(
        port=8006,
        timeout=20,
        flag="InfoSec{00p5_1_d1d_17_A6a1n}",
        working_directory=BASE_PATH / "06_SQLi_2"
    ),
    "07_XSS_1": Challenge(
        port=8007,
        timeout=20,
        flag="InfoSec{Y0ur_m355463_w45_v3ry_c0nv1nc1n6}",
        working_directory=BASE_PATH / "07_XSS_1"
    ),
    "08_XSS_2": Challenge(
        port=8008,
        timeout=20,
        flag="InfoSec{Id3n717y_7h3f7_15_n07_4_j0k3_j1m}",
        working_directory=BASE_PATH / "08_XSS_2"
    ),
    "09_Unicode": Challenge(
        port=8009,
        timeout=20,
        flag="InfoSec{f41ry5_4nd_un1c0d35}",
        working_directory=BASE_PATH / "09_Unicode"
    ),
    "10_GraphQL": Challenge(
        port=8010,
        timeout=40,
        flag="InfoSec{1_c4m3_1_54w_1_qu3r13d}",
        working_directory=BASE_PATH / "10_GraphQL"
    ),
    "11_OAuth": Challenge(
        port=8011,
        timeout=20,
        flag="InfoSec{st4t3_0f_d00m}",
        working_directory=BASE_PATH / "11_OAuth"
    )
}



@pytest.fixture
def setup_challenge(request):
    challenge = CHALLENGES[request.param]

    #checks if challenge is implemented
    exploit_path = Path(challenge.working_directory / "exploit" / "exploit.py")
    if not exploit_path.exists():
        pytest.skip("not implemented")

    timeout = pytest.mark.timeout(challenge.timeout, func_only=True)
    request.node.add_marker(timeout)

    with challenge.prepare_environment():
        yield challenge


@pytest.mark.parametrize("setup_challenge", CHALLENGES.keys(), indirect=True)
def test_challenge(setup_challenge: Challenge):
    challenge = setup_challenge

    output = challenge.run_exploit()
    result = challenge.flag_in_stdout_or_solution(output)
    assert result, "Flag not found in output or solution.txt"


if __name__ == "__main__":
    print("""
        NOTE: Running this script for the first time might take a while,
              as it needs to download the Docker container images.\n\n""")

    pytest.main([__file__, "-v"] + sys.argv[1:])
