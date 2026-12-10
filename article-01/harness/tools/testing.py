"""Run the project's unit tests in an experiment workspace."""

import re
import subprocess
import sys


def run_tests(workspace, *, test_name=None):
    """Run one named check or the full suite against the current billing.py."""
    command = [sys.executable, "-I", "-B", "-m", "unittest", "discover", "-s", str(workspace), "-v"]
    if test_name:
        command.extend(["-k", test_name])
    return subprocess.run(command, cwd=workspace, capture_output=True, text=True, env={}, timeout=5)


def read_test_error(output):
    for line in output.splitlines():
        if re.fullmatch(r"\w+(?:Error|Exception): .+", line):
            return line
    raise RuntimeError(f"No assertion or exception was reported by unittest:\n{output}")
