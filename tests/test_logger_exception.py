
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import data_paths, logger
from core.security import sanitize_text as security_sanitize_text


ROOT = Path(__file__).resolve().parent.parent


class TestLoggerException(unittest.TestCase):
    """Focused tests for log_exception() and project_log_exception().

    Covers B1.1 findings: missing traceback import and _get_log_path dead code.
    Uses temporary directories and synthetic data only; never touches the
    real DataRoot or user data.
    """

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.system_patch = patch.object(logger, "SYSTEM_LOG_DIR", self.root / "logs")
        self.system_patch.start()
        self.addCleanup(self.system_patch.stop)
        self.projects_patch = patch.object(logger, "PROJECTS_DIR", self.root / "projects")
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)

    def _latest_log(self, directory, prefix):
        files = list(directory.glob(f"{prefix}_*.txt"))
        self.assertTrue(files, f"No {prefix} log files found in {directory}")
        return max(files, key=lambda p: p.stat().st_mtime)

    def _read_log(self, path):
        return path.read_text(encoding="utf-8")

    def test_log_exception_writes_technical_details(self):
        """log_exception() writes traceback details to system log."""
        try:
            raise ValueError("synthetic_test_error_12345")
        except ValueError as error:
            logger.log_exception(
                "B1.2 Exception Test",
                error,
                "Synthetic exception for B1.2 verification",
                ["Check the traceback below."]
            )

        log_file = self._latest_log(self.root / "logs", "system_log")
        content = self._read_log(log_file)

        self.assertIn("DETAIL TEKNIS:", content)
        self.assertIn("ValueError", content)
        self.assertIn("synthetic_test_error_12345", content)
        self.assertIn("Traceback", content)
        # Traceback should contain frame information
        self.assertIn("File \"", content)
        self.assertIn("line ", content)

    def test_log_exception_sanitizes_sensitive_data(self):
        """log_exception() redacts sensitive values in exception output."""
        secret = "SYNTHETIC_PASSWORD_98765"
        try:
            raise RuntimeError(f"connection failed: password={secret}")
        except RuntimeError as error:
            logger.log_exception(
                "B1.2 Sanitization Test",
                error,
                "Synthetic exception containing a password",
            )

        log_file = self._latest_log(self.root / "logs", "system_log")
        content = self._read_log(log_file)

        # The secret value should be redacted by sanitize_text delegation
        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)

    def test_log_exception_does_not_produce_secondary_exception(self):
        """log_exception() completes without raising a secondary exception."""
        try:
            raise KeyError("synthetic_key_error_12345")
        except KeyError as error:
            # Should not raise NameError (was the missing traceback import bug)
            logger.log_exception(
                "B1.2 No Secondary Error Test",
                error,
                "Verify no secondary exception",
            )

    def test_log_exception_includes_custom_actions(self):
        """log_exception() includes custom actions in the log."""
        try:
            raise TypeError("synthetic_type_error_12345")
        except TypeError as error:
            logger.log_exception(
                "B1.2 Custom Actions Test",
                error,
                "Custom actions verification",
                actions=["Custom action 1", "Custom action 2"],
            )

        log_file = self._latest_log(self.root / "logs", "system_log")
        content = self._read_log(log_file)

        self.assertIn("SARAN PENANGANAN:", content)
        self.assertIn("Custom action 1", content)
        self.assertIn("Custom action 2", content)

    def test_project_log_exception_writes_to_project_folder(self):
        """project_log_exception() writes to the project's logs folder."""
        project_id = "B1_2_PROJECT_TEST"
        try:
            raise IOError("synthetic_io_error_12345")
        except IOError as error:
            logger.project_log_exception(
                project_id,
                "B1.2 Project Exception Test",
                error,
                "Synthetic project exception for B1.2 verification",
            )

        project_log_dir = self.root / "projects" / project_id / "logs"
        log_file = self._latest_log(project_log_dir, "project_log")
        content = self._read_log(log_file)

        self.assertIn("DETAIL TEKNIS:", content)
        self.assertIn("IOError", content)
        self.assertIn("synthetic_io_error_12345", content)
        self.assertIn("Traceback", content)

    def test_project_log_exception_sanitizes_sensitive_data(self):
        """project_log_exception() redacts sensitive values."""
        secret = "SYNTHETIC_TOKEN_98765"
        project_id = "B1_2_SANITIZE_TEST"
        try:
            raise ConnectionError(f"token={secret}")
        except ConnectionError as error:
            logger.project_log_exception(
                project_id,
                "B1.2 Project Sanitization Test",
                error,
                "Synthetic project exception containing a token",
            )

        project_log_dir = self.root / "projects" / project_id / "logs"
        log_file = self._latest_log(project_log_dir, "project_log")
        content = self._read_log(log_file)

        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)

    def test_project_log_exception_invalid_project_id_rejected(self):
        """project_log_exception() rejects invalid project IDs without writing."""
        try:
            raise ValueError("synthetic_invalid_project_12345")
        except ValueError as error:
            # Invalid project ID (contains path traversal characters)
            logger.project_log_exception(
                "../invalid_project",
                "B1.2 Invalid Project ID Test",
                error,
                "Invalid project ID should be rejected",
            )

        # No log files should be created for invalid project IDs
        project_log_dir = self.root / "projects"
        if project_log_dir.exists():
            log_files = list(project_log_dir.rglob("project_log_*.txt"))
            self.assertEqual(len(log_files), 0)

    def test_log_exception_sanitizes_authorization_header(self):
        """log_exception() redacts authorization headers in exception messages."""
        header = "Authorization: Bearer SYNTHETIC_TOKEN_12345"
        try:
            raise PermissionError(header)
        except PermissionError as error:
            logger.log_exception(
                "B1.2 Auth Header Test",
                error,
                "Authorization header in exception",
            )

        log_file = self._latest_log(self.root / "logs", "system_log")
        content = self._read_log(log_file)

        self.assertNotIn("SYNTHETIC_TOKEN_12345", content)
        # Bearer tokens are redacted as "[REDACTED AUTH TOKEN]" by sanitize_text
        self.assertIn("[REDACTED", content)

    def test_log_exception_output_is_idempotent_for_placeholders(self):
        """Redacted placeholders are not double-redacted."""
        try:
            raise ValueError("password=[REDACTED]")
        except ValueError as error:
            logger.log_exception(
                "B1.2 Idempotency Test",
                error,
                "Placeholder idempotency",
            )

        log_file = self._latest_log(self.root / "logs", "system_log")
        content = self._read_log(log_file)

        # Placeholder should remain intact, not be redacted again
        self.assertIn("[REDACTED]", content)


if __name__ == "__main__":
    unittest.main()
