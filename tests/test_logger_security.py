
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import data_paths, logger
from core.security import sanitize_text as security_sanitize_text


ROOT = Path(__file__).resolve().parent.parent


class TestLoggerSecurityIntegration(unittest.TestCase):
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

    def test_system_log_redacts_password(self):
        secret = "SYSTEM_FAKE_PASSWORD_98765"

        logger.log_info(
            "Security Integration Test",
            f"password={secret}"
        )

        log_files = list((self.root / "logs").glob("system_log_*.txt"))

        self.assertTrue(log_files, "System Log tidak ditemukan.")

        latest_log = max(log_files, key=lambda path: path.stat().st_mtime)
        content = latest_log.read_text(encoding="utf-8")

        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)

    def test_project_log_redacts_token(self):
        project_id = "SECURITY_TEST"
        secret = "PROJECT_FAKE_TOKEN_98765"

        logger.project_log_info(
            project_id,
            "Security Integration Test",
            f"access_token={secret}"
        )

        project_log_dir = self.root / "projects" / project_id / "logs"
        log_files = list(project_log_dir.glob("project_log_*.txt"))

        self.assertTrue(log_files, "Project Log tidak ditemukan.")

        latest_log = max(log_files, key=lambda path: path.stat().st_mtime)
        content = latest_log.read_text(encoding="utf-8")

        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)

    def test_system_log_redacts_signed_url_and_keeps_safe_query(self):
        secret = "SYNTHETIC_SECRET_2026"
        logger.log_info(
            "Signed URL Security Test",
            "Observed https://example.test/path?lang=id&page=2&"
            f"X-Amz-Signature={secret}",
        )
        log_files = list((self.root / "logs").glob("system_log_*.txt"))
        content = "\n".join(path.read_text(encoding="utf-8") for path in log_files)
        self.assertNotIn(secret, content)
        self.assertIn("lang=id", content)
        self.assertIn("page=2", content)
        self.assertIn("[REDACTED]", content)

    def test_sanitization_failure_does_not_write_raw_secret(self):
        secret = "SYSTEM_FAKE_PASSWORD_98765"
        with patch.object(
            logger, "sanitize_sensitive_text", side_effect=RuntimeError("boom")
        ):
            logger.log_info("Sanitization Failure Test", f"password={secret}")

        log_files = list((self.root / "logs").glob("*.txt"))
        all_content = "\n".join(
            path.read_text(encoding="utf-8") for path in log_files
        )
        self.assertNotIn(secret, all_content)

    def test_write_failure_does_not_expose_path_or_secret(self):
        secret = "SYSTEM_FAKE_PASSWORD_98765"
        raw_path = "C:\\secret\\path\\should\\not\\appear"
        buffer = io.StringIO()
        with patch.object(logger, "_get_log_path", side_effect=OSError(raw_path)):
            with contextlib.redirect_stdout(buffer):
                logger.log_info("Write Failure Test", f"password={secret}")
        output = buffer.getvalue()
        self.assertNotIn(secret, output)
        self.assertNotIn(raw_path, output)
        self.assertIn("[LOG ERROR]", output)

    def test_logger_sanitize_text_delegates_to_security(self):
        jwt = (
            "eyJhbGciOiJIUzI1NiJ9."
            "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
            "abcdefghijklmnop123456"
        )
        samples = (
            "Authorization: Bearer TESTTOKEN123",
            "https://user:pass@example.com/login",
            'password=MySecret123',
            jwt,
            "Cookie: sessionid=SESSION123; csrf=CSRF456",
            "https://example.com/?token=URLTOKEN123",
        )
        for sample in samples:
            self.assertEqual(
                logger.sanitize_text(sample),
                security_sanitize_text(sample),
                msg=f"Sanitizers differ for {sample!r}",
            )


if __name__ == "__main__":
    unittest.main()
