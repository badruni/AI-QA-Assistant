#!/usr/bin/env python
"""Run the AI QA Assistant test suite with an isolated DataRoot.

This runner sets AI_QA_DATA_DIR to a temporary directory BEFORE any application
or test module is imported (including import-time evaluation of
core.data_paths.get_data_root()), eliminating the residual risk that tests
inherit the user's DataRoot.

Usage:
    python tools/run_tests_isolated.py                       # run all tests
    python tools/run_tests_isolated.py tests.test_foo        # run one module
    python tools/run_tests_isolated.py -k test_bar           # filter by name
    python tools/run_tests_isolated.py -v                    # verbose

No new dependencies are required.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile

# --- Isolate DataRoot BEFORE any application/test import in the child process ---
_TEMP_ROOT = tempfile.mkdtemp(prefix="ai_qa_test_")
os.makedirs(os.path.join(_TEMP_ROOT, "projects"), exist_ok=True)
_MARKER = os.path.join(_TEMP_ROOT, "runner_marker.txt")
with open(_MARKER, "w", encoding="utf-8") as _f:
    _f.write("isolated runner active\n")

# Set TEMP, TMP, and TMPDIR under the temporary root so that
# tempfile.mkdtemp() and other Python temp operations are contained
# within the diagnostic root rather than the system OS temp directory.
_TMP_SUBDIR = os.path.join(_TEMP_ROOT, "os_tmp")
os.makedirs(_TMP_SUBDIR, exist_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run tests with isolated DataRoot.")
    parser.add_argument("tests", nargs="*", help="Test module names (e.g. tests.test_foo).")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output.")
    parser.add_argument("-k", "--pattern", default=None, help="Discovery file pattern (default test_*.py).")
    parser.add_argument("-s", "--start-dir", default="tests", help="Discovery start directory.")
    args = parser.parse_args()

    env = os.environ.copy()
    env["AI_QA_DATA_DIR"] = _TEMP_ROOT
    env["AI_QA_TEST_RUNNER_ACTIVE"] = "1"
    env["TEMP"] = _TMP_SUBDIR
    env["TMP"] = _TMP_SUBDIR
    env["TMPDIR"] = _TMP_SUBDIR

    if args.tests:
        cmd = [sys.executable, "-m", "unittest"] + args.tests
    else:
        cmd = [sys.executable, "-m", "unittest", "discover",
               "-s", args.start_dir, "-p", args.pattern or "test_*.py"]

    if args.verbose:
        cmd.append("-v")

    try:
        proc = subprocess.run(cmd, env=env)
        return proc.returncode
    finally:
        shutil.rmtree(_TEMP_ROOT)


if __name__ == "__main__":
    sys.exit(main())