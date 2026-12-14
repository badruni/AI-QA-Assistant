"""Fondasi isolasi multi-klien B2.2: registry, kepemilikan project, otorisasi, logger fail-closed, dan path safety DOCX.

Semua tes menggunakan temporary DataRoot terisolasi (tidak menyentuh DataRoot utama).
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import data_paths
from core.client_registry import (
    create_client, get_client, list_clients, update_client_status,
)
from core.project_manager import create_project, get_project
from core.data_paths import get_projects_dir
import core.project_manager as project_manager
from core.authorization_manager import (
    create_authorization, validate_authorization,
)
from core.logger import _get_client_log_dir, write_project_log
from core import docx_renderer
from core.evidence_manager import register_evidence, list_evidence


class ClientRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def test_create_and_retrieve_client(self):
        c = create_client("alpha", "Client Alpha")
        self.assertEqual(c["client_id"], "alpha")
        self.assertEqual(c["client_name"], "Client Alpha")
        self.assertEqual(c["status"], "active")
        c2 = get_client("alpha")
        self.assertEqual(c2["client_id"], "alpha")
        self.assertEqual(c2["status"], "active")

    def test_duplicate_client_id_rejected(self):
        create_client("alpha", "Client Alpha")
        with self.assertRaises(FileExistsError):
            create_client("alpha", "Client Alpha Lagi")

    def test_invalid_client_id_rejected(self):
        for bad in ("../alpha", "alpha/beta", "alpha\\beta", "", "a b", "a.b"):
            with self.subTest(client_id=bad):
                with self.assertRaises(ValueError):
                    create_client(bad, "X")

    def test_get_unknown_client_raises(self):
        with self.assertRaises(FileNotFoundError):
            get_client("tidak-terdaftar")

    def test_list_clients(self):
        create_client("alpha", "A")
        create_client("beta", "B")
        ids = sorted(item["client_id"] for item in list_clients())
        self.assertEqual(ids, ["alpha", "beta"])

    def test_update_client_status(self):
        create_client("alpha", "Client Alpha")
        update_client_status("alpha", "suspended")
        self.assertEqual(get_client("alpha")["status"], "suspended")
        update_client_status("alpha", "active")
        self.assertEqual(get_client("alpha")["status"], "active")

    def test_suspended_client_rejected_by_registry(self):
        create_client("alpha", "Client Alpha")
        update_client_status("alpha", "suspended")
        with self.assertRaises(ValueError):
            _get_client_log_dir("alpha")


class ProjectOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def _make_project(self, client_id, project_id="PROJ"):
        create_client(client_id, f"Klien {client_id}")
        return create_project(project_id, f"Project {project_id}", "https://example.com", client_id=client_id)

    def test_create_project_for_alpha_and_beta(self):
        pa = self._make_project("alpha", "SAME_PROJECT")
        pb = self._make_project("beta", "SAME_PROJECT")
        self.assertNotEqual(pa, pb)
        self.assertEqual(Path(pa).parts[-4:], ("clients", "alpha", "projects", "SAME_PROJECT"))
        self.assertEqual(Path(pb).parts[-4:], ("clients", "beta", "projects", "SAME_PROJECT"))

    def test_project_metadata_records_client_id(self):
        self._make_project("alpha", "PROJ")
        config = get_project("PROJ", client_id="alpha")
        self.assertEqual(config.get("client_id"), "alpha")

    def test_cross_client_project_lookup_rejected(self):
        self._make_project("alpha", "PROJ")
        # Project milik alpha tidak boleh diakses dengan client beta.
        # Penolakan bisa berupa FileNotFoundError (belum ada di namespace beta)
        # atau ValueError (metadata client_id tidak cocok).
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_project("PROJ", client_id="beta")
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_project("LAINNYA", client_id="beta")

    def test_invalid_client_no_fallback_to_legacy(self):
        self._make_project("alpha", "PROJ")
        # client_id tidak valid / tidak terdaftar harus ditolak, bukan fallback ke legacy.
        with self.assertRaises(ValueError):
            get_project("PROJ", client_id="../alpha")
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_project("PROJ", client_id="tidak-ada")

    def test_legacy_project_still_works(self):
        project_dir = create_project("LEGACY", "Legacy", "https://example.com")
        config = get_project("LEGACY")
        self.assertIsNone(config.get("client_id"))
        self.assertEqual(Path(project_dir).parts[-2:], ("projects", "LEGACY"))


class AuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def _setup(self):
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("PROJ", "P", "https://example.com", client_id="alpha")
        create_authorization(
            "PROJ", "https://example.com", "admin", ["frontend", "read_only"],
            "2099-12-31T00:00:00+00:00", admin_access_confirmed=True, client_id="alpha",
        )

    def test_cross_client_authorization_rejected(self):
        self._setup()
        allowed, reason = validate_authorization(
            "PROJ", "https://example.com", client_id="beta",
        )
        self.assertFalse(allowed)

    def test_same_client_authorization_allowed(self):
        self._setup()
        allowed, reason = validate_authorization(
            "PROJ", "https://example.com", client_id="alpha",
        )
        self.assertTrue(allowed)

    def test_authorization_for_unknown_client_rejected(self):
        self._setup()
        allowed, reason = validate_authorization(
            "PROJ", "https://example.com", client_id="gamma",
        )
        self.assertFalse(allowed)

    def test_legacy_authorization_still_works(self):
        create_project("LEGACY", "L", "https://example.com")
        create_authorization(
            "LEGACY", "https://example.com", "admin", ["frontend"],
            "2099-12-31T00:00:00+00:00", admin_access_confirmed=True,
        )
        allowed, reason = validate_authorization("LEGACY", "https://example.com")
        self.assertTrue(allowed)


class LoggerFailClosedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def test_logger_writes_to_client_namespace(self):
        create_client("alpha", "A")
        self._make_project("alpha", "PROJ")
        write_project_log(
            "PROJ", "INFO", "aktivitas", "penjelasan", client_id="alpha",
        )
        log_dir = _get_client_log_dir("alpha") / "PROJ" / "logs"
        self.assertTrue(any(log_dir.glob("project_log_*.txt")))

    def _make_project(self, client_id, project_id="PROJ"):
        try:
            create_client(client_id, f"Klien {client_id}")
        except FileExistsError:
            pass
        create_project(project_id, f"Project {project_id}", "https://example.com", client_id=client_id)

    def test_logger_rejects_suspended_client(self):
        create_client("alpha", "A")
        update_client_status = None
        from core.client_registry import update_client_status as ucs
        ucs("alpha", "suspended")
        with self.assertRaises(ValueError):
            write_project_log("PROJ", "INFO", "aktivitas", "penjelasan", client_id="alpha")


class DocxPathSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def _setup(self):
        create_client("alpha", "A")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")
        proj_dir = Path(get_projects_dir("alpha")) / "PROJ"
        evidence_dir = proj_dir / "evidence" / "screenshots"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        img = evidence_dir / "shot.png"
        img.write_bytes(b"image-data")
        record = register_evidence("PROJ", img, "screenshot", "test_fixture", client_id="alpha")
        records = list_evidence("PROJ", client_id="alpha")
        return proj_dir, img, record, records

    def test_verified_image_returns_correct_path(self):
        proj_dir, img, record, records = self._setup()
        path = docx_renderer._verified_image(
            "PROJ", record["evidence_id"], records, client_id="alpha",
        )
        self.assertEqual(path, img.resolve())

    def test_verified_image_rejects_traversal(self):
        proj_dir, img, record, records = self._setup()
        bad_record = dict(record)
        bad_record["file_path"] = "../outside.png"
        with self.assertRaises(ValueError):
            docx_renderer._verified_image(
                "PROJ", record["evidence_id"], [bad_record], client_id="alpha",
            )


if __name__ == "__main__":
    unittest.main()
