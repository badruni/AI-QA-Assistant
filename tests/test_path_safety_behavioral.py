
import os
import tempfile
import unittest
from pathlib import Path

from core.path_safety import (
    _is_link_or_junction,
    resolve_project_directory,
    resolve_project_path,
)


class TestPathSafetyBehavioral(unittest.TestCase):
    """Behavioral verification of path safety with synthetic paths in
    isolated temporary directories. Never touches the real DataRoot."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "projects"
        self.root.mkdir()
        self.project = self.root / "PROJECT_A"
        self.project.mkdir(parents=True)
        # Create some nested structure
        (self.project / "evidence").mkdir()
        (self.project / "evidence" / "screenshots").mkdir()
        (self.project / "logs").mkdir()
        (self.project / "documentation").mkdir()
        # Create a real file
        (self.project / "evidence" / "shot.png").write_text("synthetic")

    def _resolve_ok(self, project_dir, *parts):
        """Resolve a path and return the resolved Path, or None if rejected."""
        try:
            return resolve_project_path(project_dir, *parts)
        except (ValueError, FileNotFoundError, OSError):
            return None

    # ---- A. Normal path resolution ----

    def test_valid_project_directory_resolved(self):
        """Valid project directory resolves to its canonical path."""
        result = resolve_project_directory(self.root, "PROJECT_A")
        self.assertEqual(result, self.project.resolve())
        self.assertTrue(result.is_dir())

    def test_valid_child_path_resolved(self):
        """Valid child path resolves within the project."""
        result = self._resolve_ok(self.project, "evidence", "shot.png")
        self.assertIsNotNone(result)
        self.assertTrue(result.is_file())
        self.assertIn(str(self.project.resolve()), str(result))

    def test_nested_child_directory_resolved(self):
        """Nested child directory resolves within the project."""
        result = self._resolve_ok(self.project, "evidence", "screenshots")
        self.assertIsNotNone(result)
        self.assertTrue(result.is_dir())

    def test_nonexistent_child_when_creation_allowed(self):
        """Nonexistent child path resolves (resolve_project_path does not
        require existence)."""
        result = self._resolve_ok(self.project, "evidence", "new_file.png")
        self.assertIsNotNone(result)
        self.assertEqual(result.name, "new_file.png")

    def test_existing_file_versus_directory(self):
        """Existing file is a file, existing directory is a directory."""
        file_result = self._resolve_ok(self.project, "evidence", "shot.png")
        dir_result = self._resolve_ok(self.project, "evidence")
        self.assertIsNotNone(file_result)
        self.assertIsNotNone(dir_result)
        self.assertTrue(file_result.is_file())
        self.assertTrue(dir_result.is_dir())

    def test_canonical_path_resolution(self):
        """Resolved path is canonical (no .. or . components)."""
        # Direct child path resolves to canonical form
        result = self._resolve_ok(self.project, "evidence", "shot.png")
        self.assertIsNotNone(result)
        self.assertEqual(result, self.project.resolve() / "evidence" / "shot.png")
        self.assertNotIn("..", str(result))
        self.assertNotIn(".", str(result.parent))

    def test_traversal_via_dotdot_is_rejected_not_resolved(self):
        """.. traversal is rejected, not resolved to a path."""
        result = self._resolve_ok(self.project, "evidence", "screenshots", "..", "shot.png")
        self.assertIsNone(result)

    # ---- B. Path traversal ----

    def test_double_dot_traversal_rejected(self):
        """.. traversal is rejected."""
        result = self._resolve_ok(self.project, "reports", "..", "outside.json")
        self.assertIsNone(result)

    def test_repeated_traversal_sequences_rejected(self):
        """Repeated .. sequences are rejected."""
        result = self._resolve_ok(self.project, "a", "..", "..", "outside")
        self.assertIsNone(result)

    def test_mixed_separators_traversal_rejected(self):
        """Mixed / and \ traversal is rejected."""
        result = self._resolve_ok(self.project, "a/../../outside")
        self.assertIsNone(result)

    def test_traversal_through_nested_components_rejected(self):
        """Traversal through nested path components is rejected."""
        result = self._resolve_ok(self.project, "evidence", "..", "..", "outside")
        self.assertIsNone(result)

    def test_escape_project_root_rejected(self):
        """Attempt to escape project root is rejected."""
        outside = self.root / "outside"
        outside.mkdir()
        result = self._resolve_ok(self.project, "..", "outside")
        self.assertIsNone(result)

    def test_traversal_to_parent_of_project_rejected(self):
        """Traversal to parent of project root is rejected."""
        result = self._resolve_ok(self.project, "..", "..")
        self.assertIsNone(result)

    # ---- C. Absolute path handling ----

    def test_absolute_path_inside_root_rejected(self):
        """Absolute path inside the project root is rejected (must be relative)."""
        abs_path = str(self.project / "evidence" / "shot.png")
        result = self._resolve_ok(self.project, abs_path)
        self.assertIsNone(result)

    def test_absolute_path_outside_root_rejected(self):
        """Absolute path outside the project root is rejected."""
        abs_path = str(self.temp.name)
        result = self._resolve_ok(self.project, abs_path)
        self.assertIsNone(result)

    def test_drive_letter_rejected_on_windows(self):
        """Drive-letter path is rejected."""
        result = self._resolve_ok(self.project, "C:/Windows/System32")
        self.assertIsNone(result)

    def test_unc_path_rejected(self):
        """UNC path is rejected."""
        result = self._resolve_ok(self.project, "\\\\server\\share")
        self.assertIsNone(result)

    # ---- D. Symlink containment ----

    def test_symlink_inside_project_pointing_inside_rejected(self):
        """Symlink inside project pointing inside is rejected (symlinks not
        allowed anywhere in path per implementation)."""
        target = self.project / "evidence" / "shot.png"
        link = self.project / "evidence" / "link_to_shot.png"
        try:
            link.symlink_to(target)
        except OSError as exc:
            self.skipTest(f"Symlink creation unavailable: {exc}")
        result = self._resolve_ok(self.project, "evidence", "link_to_shot.png")
        self.assertIsNone(result)

    def test_symlink_inside_project_pointing_outside_rejected(self):
        """Symlink inside project pointing outside is rejected."""
        outside = self.root / "outside_target.txt"
        outside.write_text("outside")
        link = self.project / "link_outside.txt"
        try:
            link.symlink_to(outside)
        except OSError as exc:
            self.skipTest(f"Symlink creation unavailable: {exc}")
        result = self._resolve_ok(self.project, "link_outside.txt")
        self.assertIsNone(result)

    def test_broken_symlink_rejected(self):
        """Broken symlink is rejected."""
        link = self.project / "broken_link.txt"
        try:
            link.symlink_to(self.project / "nonexistent_target.txt")
        except OSError as exc:
            self.skipTest(f"Symlink creation unavailable: {exc}")
        result = self._resolve_ok(self.project, "broken_link.txt")
        self.assertIsNone(result)

    def test_project_directory_symlink_rejected_when_supported(self):
        """Project directory that is a symlink is rejected."""
        outside = self.root / "outside_dir"
        outside.mkdir()
        link = self.root / "PROJECT_LINK"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"Symlink creation unavailable: {exc}")
        with self.assertRaises(ValueError):
            resolve_project_directory(self.root, "PROJECT_LINK")

    # ---- E. Client/project path boundaries ----

    def test_project_paths_isolated_per_project(self):
        """Project A cannot access Project B's files."""
        project_b = self.root / "PROJECT_B"
        project_b.mkdir()
        (project_b / "secret.txt").write_text("secret")
        result = self._resolve_ok(self.project, "..", "PROJECT_B", "secret.txt")
        self.assertIsNone(result)

    def test_invalid_identifiers_rejected(self):
        """Invalid project identifiers are rejected."""
        for bad_id in ["../PROJECT_B", "../../outside", "PROJECT A", ""]:
            with self.assertRaises(ValueError):
                resolve_project_directory(self.root, bad_id)

    def test_cross_client_path_substitution_denied(self):
        """Cross-client path substitution is denied."""
        client_b_root = self.root / "CLIENT_B"
        client_b_root.mkdir()
        project_c = client_b_root / "PROJECT_C"
        project_c.mkdir()
        (project_c / "secret.txt").write_text("secret")
        result = self._resolve_ok(project_c, "..", "PROJECT_A", "evidence", "shot.png")
        self.assertIsNone(result)

    def test_missing_directory_no_unsafe_fallback(self):
        """Missing directory does not trigger unsafe fallback."""
        result = self._resolve_ok(self.project, "nonexistent_dir", "file.txt")
        # resolve_project_path does not require existence, so it resolves
        # but the path is still contained within the project
        self.assertIsNotNone(result)
        self.assertIn(str(self.project.resolve()), str(result))

    # ---- F. Failure behavior ----

    def test_invalid_path_types_rejected(self):
        """Invalid path types are rejected."""
        with self.assertRaises((ValueError, TypeError)):
            resolve_project_path(self.project, None)

    def test_error_does_not_leak_filesystem_info(self):
        """Error messages do not leak full filesystem paths."""
        try:
            resolve_project_path(self.project, "../outside")
        except ValueError as exc:
            msg = str(exc)
            self.assertNotIn(str(self.temp.name), msg)
            self.assertNotIn(str(self.root), msg)


if __name__ == "__main__":
    unittest.main()
