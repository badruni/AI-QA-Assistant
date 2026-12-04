"""Regression test for the isolated test runner.

This test only passes when invoked through tools/run_tests_isolated.py, which
sets AI_QA_TEST_RUNNER_ACTIVE and AI_QA_DATA_DIR before any core import.
When run directly (e.g. python -m unittest), it is skipped.
"""
import os
import unittest
from pathlib import Path

from core import project_manager
from core import data_paths


class TestIsolatedRunner(unittest.TestCase):
    def test_runner_isolated_dataroot(self):
        if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") != "1":
            self.skipTest("Not running under the isolated test runner.")

        data_root = data_paths.PROJECTS_DIR.parent
        self.assertNotEqual(data_root, Path("C:/Users/ASUS/AI_QA_Assistant_Data"))
        self.assertTrue((data_root / "projects").is_dir())
        if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") == "1":
            self.assertTrue((data_root / "runner_marker.txt").is_file())

        # core.data_paths must have resolved to a temp root, not user DataRoot.
        self.assertTrue("Temp" in str(data_root) or "tmp" in str(data_root).lower())

        # Creating a project must not land in user DataRoot.
        project_manager.create_project("RUNNERISO", "Runner Iso", "http://127.0.0.1:8000/", "")
        user_proj = Path("C:/Users/ASUS/AI_QA_Assistant_Data/projects/RUNNERISO")
        self.assertFalse(user_proj.exists())


if __name__ == "__main__":
    unittest.main()
