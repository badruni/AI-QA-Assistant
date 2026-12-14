"""B3.2 — Logger Isolation Foundation & Behavioral Verification.

Verifikasi bahwa core/logger.py:
- Menerima dan meneruskan client_id secara konsisten.
- Memverifikasi kepemilikan project sebelum menulis Project Log.
- Menolak akses lintas klien.
- Tidak membuat folder log di namespace klien yang bukan pemilik.
- Pertahankan kompatibilitas legacy (client_id=None).
- Sanitasi data sensitif (password, token, dll.) tetap berfungsi.
- Exception dan traceback disanitasi sebelum ditulis.

Semua tes menggunakan temporary DataRoot terisolasi.
"""

import contextlib
import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import data_paths
import core.logger as logger_module
import core.project_manager as project_manager_module
from core.client_registry import create_client, update_client_status
from core.logger import (
    write_project_log, project_log_info, project_log_error,
    project_log_exception, log_exception, log_info,
    _get_client_log_dir, sanitize_text,
)
from core.project_manager import create_project, get_project
from core.security import sanitize_text as security_sanitize_text


def _make_png(path, width, height):
    """Tulis PNG solid-color tanpa dependensi eksternal (untuk uji rotasi)."""
    raw = b"\x00" * width * height * 3
    path.write_bytes(raw)


class ClientIsolationLoggerTests(unittest.TestCase):
    """Isolasi klien: Project Log terikat client_id."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager_module, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        # Patch logger.PROJECTS_DIR as well, since _get_client_log_dir uses
        # logger's own PROJECTS_DIR variable (imported from data_paths at
        # import time), separate from project_manager.PROJECTS_DIR.
        self.logger_projects_patch = patch.object(
            logger_module, "PROJECTS_DIR", self.root / "projects"
        )
        self.logger_projects_patch.start()
        self.addCleanup(self.logger_projects_patch.stop)
        self.system_patch = patch.object(logger_module, "SYSTEM_LOG_DIR", self.root / "logs")
        self.system_patch.start()
        self.addCleanup(self.system_patch.stop)

    def _make_project(self, client_id, project_id="PROJ"):
        create_client(client_id, f"Klien {client_id}")
        return create_project(
            project_id, f"Project {project_id}", "https://example.com",
            client_id=client_id,
        )

    def test_owner_client_can_write_project_log(self):
        """Owner client dapat menulis Project Log ke namespace miliknya."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")

        write_project_log(
            "PROJ", "INFO", "aktivitas", "penjelasan", client_id="alpha",
        )

        log_dir = _get_client_log_dir("alpha") / "PROJ" / "logs"
        log_files = list(log_dir.glob("project_log_*.txt"))
        self.assertEqual(len(log_files), 1)
        content = log_files[0].read_text(encoding="utf-8")
        self.assertIn("aktivitas", content)
        self.assertIn("penjelasan", content)

    def test_other_client_cannot_write_project_log(self):
        """Client lain tidak dapat menulis log ke project milik client pertama."""
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")

        # Beta mencoba menulis ke project milik alpha
        with self.assertRaises((FileNotFoundError, ValueError)):
            write_project_log(
                "PROJ", "INFO", "aktivitas", "penjelasan", client_id="beta",
            )

    def test_cross_client_write_creates_no_log_file(self):
        """Penolakan cross-client tidak membuat direktori atau file log baru."""
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")

        log_dir_beta = _get_client_log_dir("beta") / "PROJ" / "logs"
        # Direktori log beta untuk PROJ seharusnya belum ada sebelum percobaan
        self.assertFalse(log_dir_beta.exists())

        with self.assertRaises((FileNotFoundError, ValueError)):
            write_project_log("PROJ", "INFO", "aktivitas", "penjelasan", client_id="beta")

        # Direktori log beta untuk PROJ masih harus tidak ada setelah penolakan
        self.assertFalse(log_dir_beta.exists())

    def test_project_not_found_rejected(self):
        """Project yang tidak ditemukan ditolak."""
        create_client("alpha", "A")
        # Project PROJ tidak ada di namespace alpha

        with self.assertRaises(FileNotFoundError):
            write_project_log("PROJ", "INFO", "aktivitas", "penjelasan", client_id="alpha")

    def test_suspended_client_rejected(self):
        """Client suspended ditolak."""
        create_client("alpha", "A")
        update_client_status("alpha", "suspended")
        # Tidak perlu create_project - get_client akan ditolak dulu

        with self.assertRaises(ValueError):
            write_project_log("PROJ", "INFO", "aktivitas", "penjelasan", client_id="alpha")

    def test_unregistered_client_rejected(self):
        """Client tidak terdaftar ditolak."""
        # Tidak perlu create_client atau create_project

        with self.assertRaises(FileNotFoundError):
            write_project_log("PROJ", "INFO", "aktivitas", "penjelasan", client_id="alpha")

    def test_invalid_client_id_rejected(self):
        """Client ID invalid ditolak."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")

        with self.assertRaises(ValueError):
            write_project_log("PROJ", "INFO", "aktivitas", "penjelasan", client_id="../alpha")

    def test_legacy_client_id_none_still_works(self):
        """Legacy client_id=None tetap berfungsi."""
        proj_dir = self.root / "projects" / "LEGACY_TEST_UNIQUE"
        proj_dir.mkdir(parents=True)
        (proj_dir / "project_config.json").write_text(
            json.dumps({"project_id": "LEGACY_TEST_UNIQUE"})
        )

        write_project_log("LEGACY_TEST_UNIQUE", "INFO", "aktivitas", "penjelasan")

        log_dir = proj_dir / "logs"
        log_files = list(log_dir.glob("project_log_*.txt"))
        self.assertEqual(len(log_files), 1)
        content = log_files[0].read_text(encoding="utf-8")
        self.assertIn("aktivitas", content)


class SystemLogSensitiveDataTests(unittest.TestCase):
    """System Log tidak boleh menyimpan secret."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.system_patch = patch.object(logger_module, "SYSTEM_LOG_DIR", self.root / "logs")
        self.system_patch.start()
        self.addCleanup(self.system_patch.stop)

    def test_system_log_does_not_store_password(self):
        """System Log tidak menyimpan password."""
        secret = "SYSTEM_PASSWORD_98765"
        log_info("Security Test", f"password={secret}")

        log_files = list((self.root / "logs").glob("system_log_*.txt"))
        self.assertTrue(log_files, "System Log tidak ditemukan.")
        content = log_files[0].read_text(encoding="utf-8")
        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)

    def test_system_log_does_not_store_access_token(self):
        """System Log tidak menyimpan access token."""
        secret = "ACCESS_TOKEN_98765"
        log_info("Token Test", f"access_token={secret}")

        log_files = list((self.root / "logs").glob("system_log_*.txt"))
        content = log_files[0].read_text(encoding="utf-8")
        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)

    def test_system_log_does_not_store_bearer_token(self):
        """System Log tidak menyimpan Bearer token."""
        secret = "BEARER_TOKEN_98765"
        log_info("Auth Test", f"Authorization: Bearer {secret}")

        log_files = list((self.root / "logs").glob("system_log_*.txt"))
        content = log_files[0].read_text(encoding="utf-8")
        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED", content)


class ExceptionSanitizationTests(unittest.TestCase):
    """Exception dan traceback harus disanitasi sebelum ditulis."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.system_patch = patch.object(logger_module, "SYSTEM_LOG_DIR", self.root / "logs")
        self.system_patch.start()
        self.addCleanup(self.system_patch.stop)

    def test_system_log_exception_sanitizes_password(self):
        """Exception dengan password di system log tetap disanitasi."""
        secret = "EXCEPTION_PASSWORD_98765"
        try:
            raise RuntimeError(f"connection failed: password={secret}")
        except RuntimeError as error:
            log_exception(
                "Exception Test",
                error,
                "Exception dengan password",
            )

        log_files = list((self.root / "logs").glob("system_log_*.txt"))
        self.assertTrue(log_files, "System Log tidak ditemukan.")
        content = log_files[0].read_text(encoding="utf-8")
        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)
        # Traceback tetap berguna (dapat dibaca untuk diagnosis)
        self.assertIn("RuntimeError", content)
        self.assertIn("Traceback", content)

    def test_project_log_exception_sanitizes_token(self):
        """Project Log exception dengan token tetap disanitasi."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")

        secret = "PROJECT_TOKEN_98765"
        try:
            raise ConnectionError(f"token={secret}")
        except ConnectionError as error:
            # project_log_exception tidak menerima client_id, gunakan write_project_log
            # dengan exception parameter dan client_id
            write_project_log(
                "PROJ", "ERROR", "Project Exception Test",
                f"Exception dengan token: {secret}",
                exception=str(error),
                client_id="alpha",
            )

        log_dir = _get_client_log_dir("alpha") / "PROJ" / "logs"
        log_files = list(log_dir.glob("project_log_*.txt"))
        self.assertEqual(len(log_files), 1)
        content = log_files[0].read_text(encoding="utf-8")
        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)
        # Aktivitas dan exception class name ada dalam log
        self.assertIn("Project Exception Test", content)

    def test_sanitization_failure_does_not_write_raw_secret(self):
        """Sanitization failure tidak menulis raw secret."""
        import io as io_module
        secret = "SANITIZATION_FAILURE_SECRET_98765"

        with patch.object(logger_module, "sanitize_sensitive_text", side_effect=RuntimeError("boom")):
            log_info("Sanitization Failure Test", f"password={secret}")

        log_files = list((self.root / "logs").glob("system_log_*.txt"))
        all_content = "\n".join(p.read_text(encoding="utf-8") for p in log_files)
        self.assertNotIn(secret, all_content)
        # Saat sanitize gagal, log entry tidak ditulis, sehingga tidak ada
        # file log yang dibuat
        self.assertEqual(len(log_files), 0)

    def test_write_failure_does_not_expose_secret(self):
        """Write failure tidak membocorkan raw secret."""
        import io as io_module
        secret = "WRITE_FAILURE_SECRET_98765"
        raw_path = "C:\\secret\\path\\should\\not\\appear"

        with patch.object(logger_module, "_get_log_path", side_effect=OSError(raw_path)):
            buffer = io_module.StringIO()
            with contextlib.redirect_stdout(buffer):
                log_info("Write Failure Test", f"password={secret}")
        output = buffer.getvalue()
        self.assertNotIn(secret, output)
        self.assertNotIn(raw_path, output)
        self.assertIn("[LOG ERROR]", output)


class LogRotationTests(unittest.TestCase):
    """Rotasi log tetap bekerja pada batas ukuran."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager_module, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        # Patch logger.PROJECTS_DIR as well, since _get_client_log_dir uses
        # logger's own PROJECTS_DIR variable (imported from data_paths at
        # import time), separate from project_manager.PROJECTS_DIR.
        self.logger_projects_patch = patch.object(
            logger_module, "PROJECTS_DIR", self.root / "projects"
        )
        self.logger_projects_patch.start()
        self.addCleanup(self.logger_projects_patch.stop)

    def test_log_rotation_at_size_limit(self):
        """Log berukuran lebih dari 5 MB membuat file baru."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")

        from core.logger import MAX_LOG_SIZE, write_project_log

        # Tulis data cukup besar untuk melebihi batas 5 MB
        chunk = b"x" * (1024 * 1024)  # 1 MB per write
        total_writes = 6  # 6 MB total

        for i in range(total_writes):
            write_project_log(
                "PROJ", "INFO", f"aktivitas_{i}",
                f"Data padding: {chunk.decode('latin-1')}",
                client_id="alpha",
            )

        log_dir = _get_client_log_dir("alpha") / "PROJ" / "logs"
        log_files = sorted(log_dir.glob("project_log_*.txt"))
        self.assertGreaterEqual(len(log_files), 2, "Log rotation harus membuat file baru")


class ConcurrentClientTests(unittest.TestCase):
    """Penulisan bersamaan dari beberapa klien tidak mencampur namespace log."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager_module, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        # Patch logger.PROJECTS_DIR as well, since _get_client_log_dir uses
        # logger's own PROJECTS_DIR variable (imported from data_paths at
        # import time), separate from project_manager.PROJECTS_DIR.
        self.logger_projects_patch = patch.object(
            logger_module, "PROJECTS_DIR", self.root / "projects"
        )
        self.logger_projects_patch.start()
        self.addCleanup(self.logger_projects_patch.stop)

    def test_multiple_clients_write_to_separate_namespaces(self):
        """Penulisan bersamaan dari beberapa klien tidak mencampur namespace."""
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("PROJ_ALPHA", "Project Alpha", "https://alpha.example.com", client_id="alpha")
        create_project("PROJ_BETA", "Project Beta", "https://beta.example.com", client_id="beta")

        write_project_log(
            "PROJ_ALPHA", "INFO", "aktivitas alpha", "penjelasan alpha",
            client_id="alpha",
        )
        write_project_log(
            "PROJ_BETA", "INFO", "aktivitas beta", "penjelasan beta",
            client_id="beta",
        )

        alpha_log_dir = _get_client_log_dir("alpha") / "PROJ_ALPHA" / "logs"
        beta_log_dir = _get_client_log_dir("beta") / "PROJ_BETA" / "logs"

        alpha_files = list(alpha_log_dir.glob("project_log_*.txt"))
        beta_files = list(beta_log_dir.glob("project_log_*.txt"))

        self.assertEqual(len(alpha_files), 1)
        self.assertEqual(len(beta_files), 1)

        alpha_content = alpha_files[0].read_text(encoding="utf-8")
        beta_content = beta_files[0].read_text(encoding="utf-8")

        self.assertIn("aktivitas alpha", alpha_content)
        self.assertIn("penjelasan alpha", alpha_content)
        self.assertNotIn("aktivitas beta", alpha_content)

        self.assertIn("aktivitas beta", beta_content)
        self.assertIn("penjelasan beta", beta_content)
        self.assertNotIn("aktivitas alpha", beta_content)


class UrlSanitizationTests(unittest.TestCase):
    """URL query sensitif disanitasi."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager_module, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        # Patch logger.PROJECTS_DIR as well, since _get_client_log_dir uses
        # logger's own PROJECTS_DIR variable (imported from data_paths at
        # import time), separate from project_manager.PROJECTS_DIR.
        self.logger_projects_patch = patch.object(
            logger_module, "PROJECTS_DIR", self.root / "projects"
        )
        self.logger_projects_patch.start()
        self.addCleanup(self.logger_projects_patch.stop)

    def test_url_query_sanitized_in_project_log(self):
        """URL dengan query sensitif disanitasi dalam project log."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")

        write_project_log(
            "PROJ", "INFO", "aktivitas",
            "URL: https://example.com/path?token=URL_TOKEN_98765&lang=id",
            client_id="alpha",
        )

        log_dir = _get_client_log_dir("alpha") / "PROJ" / "logs"
        log_files = list(log_dir.glob("project_log_*.txt"))
        self.assertEqual(len(log_files), 1)
        content = log_files[0].read_text(encoding="utf-8")
        self.assertNotIn("URL_TOKEN_98765", content)
        self.assertIn("[REDACTED]", content)
        self.assertIn("lang=id", content)


class FragmentAndNestedTests(unittest.TestCase):
    """URL fragment dan nested exception diuji; limitasi didokumentasikan."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.system_patch = patch.object(logger_module, "SYSTEM_LOG_DIR", self.root / "logs")
        self.system_patch.start()
        self.addCleanup(self.system_patch.stop)

    def test_opaque_url_fragment_not_redacted_documented_limitation(self):
        """Opaque URL fragment tidak terdeteksi — dokumentasi limitation."""
        # Token opaque dalam fragment URL tidak terdeteksi oleh sanitize_text
        value = "https://example.com/#opaque_token_xxx"
        result = sanitize_text(value)
        # Opaque token dalam fragment tidak terdeteksi (dokumentasi limitation)
        self.assertIn("opaque_token_xxx", result)
        self.assertNotIn("[REDACTED]", result)

    def test_nested_exception_sanitized(self):
        """Nested exception dengan sensitive data disanitasi."""
        try:
            try:
                raise ValueError(f"inner: password=SECRET_NESTED_33333")
            except ValueError as inner:
                raise RuntimeError(f"outer: {inner}")
        except RuntimeError as error:
            log_exception("Nested Exception Test", error, "Nested exception test")

        log_files = list((self.root / "logs").glob("system_log_*.txt"))
        self.assertTrue(log_files, "System Log tidak ditemukan.")
        content = log_files[0].read_text(encoding="utf-8")
        self.assertNotIn("SECRET_NESTED_33333", content)
        self.assertIn("[REDACTED]", content)


if __name__ == "__main__":
    unittest.main()
