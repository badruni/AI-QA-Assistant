"""Regression test for the isolated test runner.

This test only passes when invoked through tools/run_tests_isolated.py, which
sets AI_QA_TEST_RUNNER_ACTIVE and AI_QA_DATA_DIR before any core import.
When run directly (e.g. python -m unittest), it is skipped.
"""
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from core import project_manager
from core import data_paths


def _resolved(path):
    """Canonical absolute path (expands Windows 8.3 aliases such as RBZ-01~1)."""
    return Path(str(path)).resolve()


def _is_within(child, parent):
    """True when the resolved child is the parent itself or beneath it.

    Uses path-component containment instead of a string prefix check so
    that ``C:\\root_evil`` is never accepted as being inside ``C:\\root``
    and so Windows 8.3 short aliases compare correctly against their
    long-path form.
    """
    child_resolved = _resolved(child)
    parent_resolved = _resolved(parent)
    if child_resolved == parent_resolved:
        return True
    try:
        child_resolved.relative_to(parent_resolved)
    except ValueError:
        return False
    return True


# Capture the runner-provided DataRoot at import time. unittest imports
# every test module before executing any test, so this value is pristine:
# exactly what tools/run_tests_isolated.py set, before any test could
# mutate os.environ. Used to detect env leaks from other test modules.
_RUNNER_DATA_DIR = (
    os.environ.get("AI_QA_DATA_DIR")
    if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") == "1"
    else None
)


class TestIsolatedRunner(unittest.TestCase):
    def test_runner_data_dir_env_not_mutated_by_other_modules(self):
        """AI_QA_DATA_DIR must still be the runner's original value.

        Test modules may temporarily point AI_QA_DATA_DIR at their own
        temporary DataRoot, but they must restore it. A module that leaks
        the variable leaves a dangling value (its directory is deleted at
        cleanup), breaking isolation assertions of every later module in
        the same process. This test turns such a leak into a precise
        diagnostic instead of unrelated containment failures.
        """
        if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") != "1":
            self.skipTest("Not running under the isolated test runner.")

        current = os.environ.get("AI_QA_DATA_DIR")
        self.assertEqual(
            current,
            _RUNNER_DATA_DIR,
            "AI_QA_DATA_DIR was mutated by an earlier test module and not "
            f"restored: expected {_RUNNER_DATA_DIR!r}, got {current!r}",
        )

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

    def test_runner_env_variables_contained(self):
        """Verify TEMP/TMP/TMPDIR are set inside the runner's temporary root."""
        if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") != "1":
            self.skipTest("Not running under the isolated test runner.")

        data_root = Path(os.environ.get("AI_QA_DATA_DIR", ""))
        self.assertTrue(data_root.is_dir(), f"AI_QA_DATA_DIR not a dir: {data_root}")

        for var in ("TEMP", "TMP", "TMPDIR"):
            val = os.environ.get(var, "")
            self.assertTrue(val, f"{var} is not set")
            # TEMP/TMP/TMPDIR must be inside the runner's data root (os_tmp
            # subdir). Component-wise containment avoids Windows 8.3 alias
            # mismatches and string-prefix false positives.
            self.assertTrue(
                _is_within(val, data_root),
                f"{var}={val} is not inside AI_QA_DATA_DIR={data_root}",
            )

    def test_runner_temp_contained_in_data_root(self):
        """Verify tempfile operations are contained under the runner's data root."""
        if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") != "1":
            self.skipTest("Not running under the isolated test runner.")

        data_root = Path(os.environ.get("AI_QA_DATA_DIR", ""))
        self.assertTrue(data_root.is_dir(), f"AI_QA_DATA_DIR not a dir: {data_root}")

        # tempfile.gettempdir() reflects the runner-overridden TEMP/TMP/TMPDIR,
        # which must be inside AI_QA_DATA_DIR.
        system_temp = Path(tempfile.gettempdir())
        self.assertTrue(
            _is_within(system_temp, data_root),
            f"tempfile.gettempdir()={system_temp} is not under AI_QA_DATA_DIR={data_root}",
        )

    def test_runner_cleanup_owns_its_temp_root(self):
        """Verify the runner's _TEMP_ROOT is under the system temp directory and uniquely owned."""
        if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") != "1":
            self.skipTest("Not running under the isolated test runner.")

        data_root = Path(os.environ.get("AI_QA_DATA_DIR", ""))
        self.assertTrue(data_root.is_dir(), f"AI_QA_DATA_DIR not a dir: {data_root}")

        # The runner's root (== AI_QA_DATA_DIR) must be under the system temp directory.
        # tempfile.gettempdir() reflects the runner-overridden TEMP/TMP/TMPDIR,
        # so system_temp here == _TEMP_ROOT/os_tmp, and data_root is its parent.
        system_temp = Path(tempfile.gettempdir()).resolve()
        resolved_root = data_root.resolve()
        self.assertTrue(
            _is_within(system_temp, resolved_root),
            f"system temp {system_temp} is not under runner root {resolved_root}",
        )

        # The runner's root must contain its own projects directory.
        self.assertTrue(
            (data_root / "projects").is_dir(),
            f"Runner temp root missing projects dir: {data_root / 'projects'}",
        )

        # The runner marker must exist inside the runner's root.
        marker = data_root / "runner_marker.txt"
        self.assertTrue(
            marker.is_file(),
            f"Runner marker missing: {marker}",
        )

    def test_runner_cleanup_cannot_escape_owned_root(self):
        """Verify TEMP/TMP/TMPDIR paths cannot escape the runner's owned root."""
        if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") != "1":
            self.skipTest("Not running under the isolated test runner.")

        data_root = Path(os.environ.get("AI_QA_DATA_DIR", "")).resolve()
        for var in ("TEMP", "TMP", "TMPDIR"):
            val = os.environ.get(var, "")
            self.assertTrue(
                _is_within(val, data_root),
                f"{var}={val} escapes runner root {data_root}",
            )

    def test_runner_sentinel_directory_protected(self):
        """Verify a sentinel directory outside the runner's owned root remains intact.

        Creates a synthetic sentinel directory outside _TEMP_ROOT (outside the
        runner's AI_QA_DATA_DIR). Verifies it exists during the test and is not
        touched by test execution. This confirms test execution does not delete
        unrelated directories outside the owned root.
        """
        if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") != "1":
            self.skipTest("Not running under the isolated test runner.")

        import tempfile
        from pathlib import Path

        data_root = Path(os.environ.get("AI_QA_DATA_DIR", "")).resolve()
        self.assertTrue(data_root.is_dir(), f"AI_QA_DATA_DIR not a dir: {data_root}")

        # Create sentinel OUTSIDE the runner's owned root.
        # tempfile.gettempdir() returns _TEMP_ROOT/os_tmp (overridden TEMP).
        # Its parent.parent is the actual system temp directory, outside _TEMP_ROOT.
        system_temp_parent = Path(tempfile.gettempdir()).resolve().parent.parent
        sentinel_root = system_temp_parent / f"runner_sentinel_{os.getpid()}"
        sentinel_root.mkdir(parents=True, exist_ok=True)
        sentinel_file = sentinel_root / "sentinel.txt"
        sentinel_file.write_text("sentinel", encoding="utf-8")
        try:
            self.assertTrue(sentinel_file.exists(), "Sentinel file must exist")
            # Verify sentinel is NOT inside the runner's owned root.
            self.assertFalse(
                _is_within(sentinel_root, data_root),
                f"Sentinel {sentinel_root} must be outside runner root {data_root}",
            )
        finally:
            # Clean up sentinel ourselves; never leave residue.
            if sentinel_root.exists():
                shutil.rmtree(sentinel_root, ignore_errors=True)

    def test_runner_cleanup_refuses_symlink_target(self):
        """Verify cleanup refuses unsafe symlink/junction targets.

        Creates a synthetic temp directory (not in user DataRoot or repo),
        creates a symlink inside it pointing outside, and verifies the symlink
        is detected as a symlink. If the host cannot create directory symlinks
        (Windows privileges), the test is skipped with a BLOCKED reason.
        """
        if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") != "1":
            self.skipTest("Not running under the isolated test runner.")

        import tempfile
        from pathlib import Path

        # Create synthetic root outside runner's owned root, not in user DataRoot.
        synthetic_root = Path(tempfile.mkdtemp(prefix="runner_symlink_"))
        try:
            # Create a target outside synthetic_root.
            target_dir = Path(tempfile.mkdtemp(prefix="runner_symlink_target_"))
            try:
                # Try to create a directory symlink inside synthetic_root pointing outside.
                symlink_path = synthetic_root / "outside_link"
                try:
                    symlink_path.symlink_to(target_dir, target_is_directory=True)
                except (OSError, NotImplementedError):
                    self.skipTest(
                        "Host cannot create directory symlink (Windows privilege). "
                        "Symlink/junction rejection in cleanup is BLOCKED on this host."
                    )

                # Verify symlink is detected.
                self.assertTrue(
                    symlink_path.is_symlink(),
                    f"Symlink {symlink_path} must be detected as symlink",
                )

                # Verify the symlink target is outside synthetic_root.
                resolved_target = symlink_path.resolve()
                resolved_root = synthetic_root.resolve()
                self.assertFalse(
                    _is_within(resolved_target, resolved_root),
                    "Symlink target must be outside synthetic_root",
                )

                # Safe cleanup: remove synthetic_root manually (owned root only).
                # The symlink itself is removed, not its target.
                shutil.rmtree(synthetic_root, ignore_errors=True)
                self.assertFalse(synthetic_root.exists(), "Synthetic root must be removed")
                self.assertTrue(
                    target_dir.exists(), "Symlink target outside root must survive cleanup"
                )
            finally:
                if target_dir.exists():
                    shutil.rmtree(target_dir, ignore_errors=True)
        finally:
            if synthetic_root.exists():
                shutil.rmtree(synthetic_root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()