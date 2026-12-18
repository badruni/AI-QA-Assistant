"""Behavioral tests for core.app_backup - application backup and rollback.

Isolation guarantees:
- core.app_backup.APP_ROOT is patched to a synthetic temporary application root
  for every test that can create, collect, or copy application files.
- AI_QA_DATA_DIR is set to a temporary DataRoot per test and restored afterward.
- Backup destinations and rollback targets are temporary directories outside
  the synthetic application root and outside the temporary DataRoot.
- No live repository files, production DataRoot, credentials, .venv, or client
  data are touched or modified by these tests.
"""

import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from unittest.mock import patch

from core import app_backup


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _make_synthetic_app_root(root: Path) -> None:
    """Create a minimal synthetic application root mirroring APP_ROOT layout."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "agent.py").write_text("print('agent')\n", encoding="utf-8")
    (root / "requirements.txt").write_text("playwright==1.65.1\n", encoding="utf-8")
    (root / "setup.ps1").write_text("# setup\n", encoding="utf-8")

    core_dir = root / "core"
    core_dir.mkdir()
    (core_dir / "data_paths.py").write_text("APP_ROOT = Path('.')\n", encoding="utf-8")
    (core_dir / "document_manager.py").write_text(
        "def create_document(): pass\n", encoding="utf-8"
    )
    (core_dir / "__pycache__").mkdir()
    (core_dir / "__pycache__" / "data_paths.cpython-311.pyc").write_bytes(b"\x00")

    modules_dir = root / "modules"
    modules_dir.mkdir()
    (modules_dir / "documentation_generator.py").write_text(
        "def generate(): pass\n", encoding="utf-8"
    )

    config_dir = root / "config"
    config_dir.mkdir()
    (config_dir / "project_template.json").write_text(
        '{"project_name": "Example"}\n', encoding="utf-8"
    )

    # Excluded items that must NOT appear in backup.
    venv_dir = root / ".venv"
    venv_dir.mkdir()
    (venv_dir / "Scripts" / "python.exe").mkdir(parents=True)
    (venv_dir / "pyvenv.cfg").write_text("home = /usr\n", encoding="utf-8")

    log_dir = root / "logs"
    log_dir.mkdir()
    (log_dir / "app.log").write_text("log entry\n", encoding="utf-8")

    bak_file = root / "core" / "document_manager.py.bak"
    bak_file.write_text("# backup artifact\n", encoding="utf-8")

    tmp_file = root / "temp.tmp"
    tmp_file.write_text("temp\n", encoding="utf-8")


def _write_manifest(backup_dir: Path, manifest) -> None:
    backup_dir.mkdir(parents=True, exist_ok=True)
    (backup_dir / "manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )


def _valid_manifest(files=None, backup_id="app-20260101T000000000000"):
    return {
        "backup_id": backup_id,
        "timestamp": "2026-01-01T00:00:00+00:00",
        "app_root": "C:/synthetic/app",
        "git_revision": None,
        "file_count": len(files or {}),
        "files": files if files is not None else {},
    }


def _make_junction_or_dir_symlink(link: Path, target: Path) -> bool:
    """Create a Windows junction or POSIX directory symlink; return success."""
    try:
        if os.name == "nt":
            result = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(target)],
                capture_output=True,
                text=True,
                check=False,
            )
            return result.returncode == 0 and link.exists()
        os.symlink(target, link, target_is_directory=True)
        return link.is_symlink()
    except (OSError, subprocess.SubprocessError):
        return False


def _make_file_symlink(link: Path, target: Path) -> bool:
    try:
        os.symlink(target, link)
        return link.is_symlink()
    except OSError:
        return False


def _remove_link(link: Path) -> None:
    try:
        if link.is_symlink():
            try:
                link.unlink()
            except OSError:
                os.rmdir(link)
        elif link.is_dir():
            os.rmdir(link)
        elif link.exists():
            link.unlink()
    except OSError:
        pass


class AppBackupTestBase(unittest.TestCase):
    """Shared synthetic APP_ROOT, temporary DataRoot, and temp backup root."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.temp_root = Path(self.temp.name)

        self.app_root = self.temp_root / "synthetic_app"
        _make_synthetic_app_root(self.app_root)

        self.data_root = self.temp_root / "synthetic_dataroot"
        self.data_root.mkdir()
        (self.data_root / "projects").mkdir()

        self.backup_root = self.temp_root / "backups"
        self.backup_root.mkdir()

        self._old_data_dir = os.environ.get("AI_QA_DATA_DIR")
        os.environ["AI_QA_DATA_DIR"] = str(self.data_root)
        self.addCleanup(self._restore_data_dir)

        self._app_root_patcher = mock.patch(
            "core.app_backup.APP_ROOT", self.app_root
        )
        self._app_root_patcher.start()
        self.addCleanup(self._app_root_patcher.stop)

    def _restore_data_dir(self):
        if self._old_data_dir is None:
            os.environ.pop("AI_QA_DATA_DIR", None)
        else:
            os.environ["AI_QA_DATA_DIR"] = self._old_data_dir

    def _make_backup(self):
        return app_backup.create_backup(self.backup_root)


class AppBackupCreateTests(AppBackupTestBase):
    """Tests for create_backup()."""

    def test_backup_created_with_manifest(self):
        manifest = app_backup.create_backup(self.backup_root)
        self.assertIn("backup_id", manifest)
        self.assertIn("timestamp", manifest)
        self.assertIn("app_root", manifest)
        self.assertIn("file_count", manifest)
        self.assertIn("files", manifest)
        self.assertGreater(manifest["file_count"], 0)
        self.assertTrue(manifest["backup_id"].startswith("app-"))
        backup_dir = self.backup_root / manifest["backup_id"]
        self.assertTrue(backup_dir.is_dir())
        self.assertTrue((backup_dir / "manifest.json").is_file())

    def test_backup_includes_app_files(self):
        manifest = app_backup.create_backup(self.backup_root)
        files = manifest["files"]
        self.assertIn("agent.py", files)
        self.assertIn("requirements.txt", files)
        self.assertIn("core/data_paths.py", files)
        self.assertIn("core/document_manager.py", files)
        self.assertIn("modules/documentation_generator.py", files)
        self.assertIn("config/project_template.json", files)
        ps1_files = [k for k in files if k.endswith(".ps1")]
        self.assertGreater(
            len(ps1_files), 0, f"No .ps1 files found in {list(files.keys())}"
        )

    def test_backup_excludes_venv(self):
        manifest = app_backup.create_backup(self.backup_root)
        self.assertFalse(any("venv" in key for key in manifest["files"]))

    def test_backup_excludes_pycache(self):
        manifest = app_backup.create_backup(self.backup_root)
        self.assertFalse(any("__pycache__" in key for key in manifest["files"]))

    def test_backup_excludes_bak_and_tmp(self):
        manifest = app_backup.create_backup(self.backup_root)
        files = manifest["files"]
        self.assertFalse(any(key.endswith(".bak") for key in files))
        self.assertFalse(any(key.endswith(".tmp") for key in files))

    def test_backup_excludes_logs(self):
        manifest = app_backup.create_backup(self.backup_root)
        self.assertFalse(any("logs" in key for key in manifest["files"]))

    def test_backup_creates_unique_folders(self):
        m1 = app_backup.create_backup(self.backup_root)
        m2 = app_backup.create_backup(self.backup_root)
        self.assertNotEqual(m1["backup_id"], m2["backup_id"])
        self.assertTrue((self.backup_root / m1["backup_id"]).is_dir())
        self.assertTrue((self.backup_root / m2["backup_id"]).is_dir())

    def test_backup_duplicate_folder_rejected(self):
        fixed_id = "app-20260101T000000000000"
        existing = self.backup_root / fixed_id
        existing.mkdir()
        marker = existing / "marker.txt"
        marker.write_text("keep\n", encoding="utf-8")

        with mock.patch.object(
            app_backup, "_generate_backup_id", return_value=fixed_id
        ):
            with self.assertRaises(app_backup.AppBackupError):
                app_backup.create_backup(self.backup_root)

        self.assertEqual(marker.read_text(encoding="utf-8"), "keep\n")
        self.assertEqual(len(list(self.backup_root.iterdir())), 1)

    def test_backup_sha256_matches_actual_file(self):
        manifest = app_backup.create_backup(self.backup_root)
        backup_dir = self.backup_root / manifest["backup_id"]
        for rel, entry in manifest["files"].items():
            fpath = backup_dir / rel
            actual = _sha256_file(fpath)
            self.assertEqual(actual, entry["sha256"], f"SHA-256 mismatch for {rel}")

    def test_backup_valid_external_destination_succeeds(self):
        external = self.temp_root / "external_backups" / "nested"
        manifest = app_backup.create_backup(external)
        self.assertTrue(manifest["backup_id"].startswith("app-"))
        backup_dir = external / manifest["backup_id"]
        self.assertTrue((backup_dir / "manifest.json").is_file())
        self.assertFalse(str(external).startswith(str(self.app_root)))
        self.assertFalse(str(external).startswith(str(self.data_root)))

    def test_backup_rejects_app_root_destination(self):
        nested = self.app_root / "nested_backup_location"
        with self.assertRaises(app_backup.AppBackupSafetyError):
            app_backup.create_backup(nested)
        self.assertFalse(nested.exists())

    def test_backup_rejects_app_root_equal_destination(self):
        marker_before = sorted(
            p.relative_to(self.app_root).as_posix()
            for p in self.app_root.rglob("*")
        )
        with self.assertRaises(app_backup.AppBackupSafetyError):
            app_backup.create_backup(self.app_root)
        marker_after = sorted(
            p.relative_to(self.app_root).as_posix()
            for p in self.app_root.rglob("*")
        )
        self.assertEqual(marker_before, marker_after)

    def test_backup_rejects_dataroot_destination_and_leaves_no_directory(self):
        nested = self.data_root / "nested" / "not-yet-existing"
        with self.assertRaises(app_backup.AppBackupSafetyError):
            app_backup.create_backup(nested)
        self.assertFalse((self.data_root / "nested").exists())

    def test_backup_rejects_dataroot_equal_destination(self):
        with self.assertRaises(app_backup.AppBackupSafetyError):
            app_backup.create_backup(self.data_root)
        self.assertEqual(
            [p.name for p in self.data_root.iterdir()], ["projects"]
        )

    def test_backup_missing_dataroot_fails_closed(self):
        target = self.temp_root / "no_dataroot_backups"
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AI_QA_DATA_DIR", None)
            with self.assertRaises(app_backup.AppBackupSafetyError):
                app_backup.create_backup(target)
        self.assertFalse(target.exists())

    def test_backup_relative_dataroot_fails_closed(self):
        target = self.temp_root / "relative_dataroot_backups"
        with mock.patch.dict(
            os.environ, {"AI_QA_DATA_DIR": "relative_data_root"}, clear=False
        ):
            with self.assertRaises(app_backup.AppBackupSafetyError):
                app_backup.create_backup(target)
        self.assertFalse(target.exists())

    def test_backup_dataroot_inside_app_root_fails_closed(self):
        target = self.temp_root / "inside_app_dataroot_backups"
        inside = self.app_root / "data_inside_app"
        inside.mkdir()
        with mock.patch.dict(
            os.environ, {"AI_QA_DATA_DIR": str(inside)}, clear=False
        ):
            with self.assertRaises(app_backup.AppBackupSafetyError):
                app_backup.create_backup(target)
        self.assertTrue(inside.is_dir())
        self.assertEqual(list(inside.iterdir()), [])
        self.assertFalse(target.exists())

    def test_backup_inaccessible_dataroot_fails_closed(self):
        target = self.temp_root / "inaccessible_dataroot_backups"
        missing = self.temp_root / "does_not_exist_dataroot"
        with mock.patch.dict(
            os.environ, {"AI_QA_DATA_DIR": str(missing)}, clear=False
        ):
            with self.assertRaises(app_backup.AppBackupSafetyError):
                app_backup.create_backup(target)
        self.assertFalse(target.exists())

    def test_backup_import_failure_fails_closed(self):
        target = self.temp_root / "import_failure_backups"
        with mock.patch.dict(sys.modules, {"core.data_paths": None}):
            with self.assertRaises(app_backup.AppBackupSafetyError):
                app_backup.create_backup(target)
        self.assertFalse(target.exists())

    def test_backup_dataroot_file_fails_closed(self):
        target = self.temp_root / "file_dataroot_backups"
        not_a_dir = self.temp_root / "dataroot_is_a_file.txt"
        not_a_dir.write_text("not a directory\n", encoding="utf-8")
        with mock.patch.dict(
            os.environ, {"AI_QA_DATA_DIR": str(not_a_dir)}, clear=False
        ):
            with self.assertRaises(app_backup.AppBackupSafetyError):
                app_backup.create_backup(target)
        self.assertFalse(target.exists())

    def test_backup_inaccessible_dataroot_permission_fails_closed(self):
        target = self.temp_root / "permission_dataroot_backups"
        with mock.patch.object(
            app_backup.os, "access", return_value=False
        ):
            with self.assertRaises(app_backup.AppBackupSafetyError):
                app_backup.create_backup(target)
        self.assertFalse(target.exists())


class AppBackupVerifyTests(AppBackupTestBase):
    """Tests for verify_backup()."""

    def _make_backup(self):
        return app_backup.create_backup(self.backup_root)

    def test_verify_valid_backup(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        result = app_backup.verify_backup(backup_dir)
        self.assertTrue(result["valid"])
        self.assertEqual(result["errors"], [])
        self.assertGreater(result["verified_files"], 0)

    def test_verify_missing_manifest(self):
        backup_dir = self.temp_root / "no_manifest"
        backup_dir.mkdir()
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertIn("manifest.json tidak ditemukan", result["errors"][0])

    def test_verify_missing_file(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (backup_dir / "agent.py").unlink()
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("File hilang" in e for e in result["errors"]))

    def test_verify_checksum_mismatch(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        original = (backup_dir / "agent.py").read_bytes()
        (backup_dir / "agent.py").write_bytes(b"X" * len(original))
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("Checksum tidak cocok" in e for e in result["errors"]))

    def test_verify_corrupt_manifest(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (backup_dir / "manifest.json").write_text("{not valid json", encoding="utf-8")
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])

    def test_verify_non_dictionary_manifest(self):
        backup_dir = self.temp_root / "list_manifest"
        _write_manifest(backup_dir, [])
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("root harus dictionary" in e for e in result["errors"]))

    def test_verify_non_dictionary_files(self):
        backup_dir = self.temp_root / "list_files"
        manifest = _valid_manifest()
        manifest["files"] = []
        _write_manifest(backup_dir, manifest)
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("'files' harus dictionary" in e for e in result["errors"]))

    def test_verify_non_dictionary_entry(self):
        backup_dir = self.temp_root / "null_entry"
        _write_manifest(
            backup_dir,
            _valid_manifest({"agent.py": None}),
        )
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("Entry manifest tidak valid" in e for e in result["errors"]))

    def test_verify_missing_sha256(self):
        backup_dir = self.temp_root / "missing_sha"
        _write_manifest(
            backup_dir,
            _valid_manifest({"agent.py": {"size": 1}}),
        )
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("SHA-256 tidak valid" in e for e in result["errors"]))

    def test_verify_invalid_sha256(self):
        backup_dir = self.temp_root / "invalid_sha"
        _write_manifest(
            backup_dir,
            _valid_manifest({"agent.py": {"sha256": "deadbeef", "size": 1}}),
        )
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("SHA-256 tidak valid" in e for e in result["errors"]))

    def test_verify_invalid_size_field(self):
        backup_dir = self.temp_root / "invalid_size"
        sha = "a" * 64
        _write_manifest(
            backup_dir,
            _valid_manifest({"agent.py": {"sha256": sha, "size": "1"}}),
        )
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("Ukuran file tidak valid" in e for e in result["errors"]))

    def test_verify_missing_backup_id(self):
        backup_dir = self.temp_root / "missing_id"
        manifest = _valid_manifest()
        del manifest["backup_id"]
        _write_manifest(backup_dir, manifest)
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("backup_id" in e for e in result["errors"]))

    def test_verify_traversal_backup_id(self):
        backup_dir = self.temp_root / "traversal_id"
        _write_manifest(
            backup_dir, _valid_manifest(backup_id="../../outside")
        )
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("backup_id" in e for e in result["errors"]))

    def test_verify_rejects_absolute_path(self):
        backup_dir = self.temp_root / "absolute_path"
        _write_manifest(
            backup_dir,
            _valid_manifest({"/outside.txt": {"sha256": "a" * 64}}),
        )
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("absolute" in e.lower() for e in result["errors"]))

    def test_verify_rejects_drive_qualified_path(self):
        backup_dir = self.temp_root / "drive_path"
        _write_manifest(
            backup_dir,
            _valid_manifest({"C:/outside.txt": {"sha256": "a" * 64}}),
        )
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(
            any("drive" in e.lower() or "terlarang" in e.lower() for e in result["errors"])
        )

    def test_verify_rejects_unc_path(self):
        backup_dir = self.temp_root / "unc_path"
        _write_manifest(
            backup_dir,
            _valid_manifest({"//server/share/file.txt": {"sha256": "a" * 64}}),
        )
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(
            any(
                "absolute" in e.lower()
                or "drive" in e.lower()
                or "terlarang" in e.lower()
                or "tidak valid" in e.lower()
                for e in result["errors"]
            )
        )

    def test_verify_rejects_ambiguous_casefold_duplicate_paths(self):
        backup_dir = self.temp_root / "duplicate_paths"
        files = {
            "agent.py": {"sha256": "a" * 64},
            "Agent.py": {"sha256": "b" * 64},
        }
        _write_manifest(backup_dir, _valid_manifest(files))
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(any("duplikat/ambigu" in e.lower() for e in result["errors"]))

    def test_verify_rejects_duplicate_json_keys(self):
        backup_dir = self.temp_root / "duplicate_json"
        backup_dir.mkdir()
        payload = (
            '{"backup_id": "app-20260101T000000000000", '
            '"backup_id": "app-20260101T000000000001", "files": {}}'
        )
        (backup_dir / "manifest.json").write_text(payload, encoding="utf-8")
        result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])

    def test_verify_rejects_parent_traversal_before_outside_read(self):
        backup_dir = self.temp_root / "traversal_backup"
        backup_dir.mkdir()
        escape_path = self.temp_root / "escape_sentinel.txt"
        escape_path.write_text("sentinel", encoding="utf-8")
        manifest = _valid_manifest(
            {
                "../../escape_sentinel.txt": {
                    "sha256": _sha256_file(escape_path),
                    "size": escape_path.stat().st_size,
                }
            }
        )
        _write_manifest(backup_dir, manifest)

        with mock.patch.object(
            app_backup,
            "_sha256_file",
            side_effect=AssertionError("outside file must not be hashed"),
        ) as hashed:
            result = app_backup.verify_backup(backup_dir)

        self.assertFalse(result["valid"])
        self.assertTrue(
            any("traversal" in e.lower() or "batas" in e.lower() for e in result["errors"])
        )
        hashed.assert_not_called()
        self.assertEqual(escape_path.read_text(encoding="utf-8"), "sentinel")


class AppBackupRollbackTests(AppBackupTestBase):
    """Tests for rollback()."""

    def setUp(self):
        super().setUp()
        self.target_app = self.temp_root / "target_app"
        _make_synthetic_app_root(self.target_app)

    def test_rollback_restores_files(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (self.target_app / "agent.py").write_text("modified agent\n", encoding="utf-8")

        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertTrue(result["ok"], f"rollback failed: {result['errors']}")
        self.assertEqual(result["stage"], "complete")
        self.assertGreater(len(result["restored_files"]), 0)
        self.assertEqual(
            _sha256_file(self.target_app / "agent.py"),
            _sha256_file(backup_dir / "agent.py"),
        )

    def test_rollback_verifies_checksum_after_restore(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertTrue(result["ok"])
        for rel, entry in manifest["files"].items():
            fpath = self.target_app / rel
            if fpath.is_file():
                actual = _sha256_file(fpath)
                self.assertEqual(actual, entry["sha256"], f"checksum mismatch: {rel}")

    def test_rollback_dry_run_does_not_modify(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (self.target_app / "agent.py").write_text("modified agent\n", encoding="utf-8")
        before_hash = _sha256_file(self.target_app / "agent.py")
        result = app_backup.rollback(backup_dir, self.target_app, dry_run=True)
        self.assertTrue(result["ok"])
        self.assertTrue(result["dry_run"])
        self.assertEqual(_sha256_file(self.target_app / "agent.py"), before_hash)
        self.assertIsNone(result["pre_backup_dir"])

    def test_rollback_creates_pre_backup(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertTrue(result["ok"])
        self.assertIsNotNone(result["pre_backup_dir"])
        pre_backup = Path(result["pre_backup_dir"])
        self.assertTrue(pre_backup.is_dir())
        pre_agent = pre_backup / "agent.py"
        self.assertTrue(pre_agent.is_file())

    def test_rollback_rejects_corrupt_backup(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (backup_dir / "manifest.json").write_text("{bad json", encoding="utf-8")
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "verify_backup")
        self.assertEqual(
            _sha256_file(self.target_app / "agent.py"),
            _sha256_file(self.app_root / "agent.py"),
        )

    def test_rollback_rejects_path_traversal_in_backup(self):
        backup_dir = self.temp_root / "traversal_backup"
        backup_dir.mkdir()
        escape_path = self.temp_root / "escape.txt"
        escape_path.write_text("x", encoding="utf-8")
        manifest = _valid_manifest(
            {
                "../../escape.txt": {
                    "sha256": _sha256_file(escape_path),
                    "size": 1,
                }
            }
        )
        _write_manifest(backup_dir, manifest)
        target_hash_before = _sha256_file(self.target_app / "agent.py")

        with mock.patch.object(
            app_backup,
            "_sha256_file",
            side_effect=AssertionError("outside file must not be hashed"),
        ) as hashed:
            result = app_backup.rollback(backup_dir, self.target_app)

        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "verify_backup")
        hashed.assert_not_called()
        self.assertEqual(
            _sha256_file(self.target_app / "agent.py"), target_hash_before
        )
        self.assertFalse(
            list(self.target_app.glob(".pre-rollback-*"))
        )

    def test_rollback_dry_run_traversal_rejected_without_outside_read(self):
        backup_dir = self.temp_root / "dry_traversal"
        backup_dir.mkdir()
        escape_path = self.temp_root / "dry_escape.txt"
        escape_path.write_text("x", encoding="utf-8")
        _write_manifest(
            backup_dir,
            _valid_manifest(
                {
                    "../../dry_escape.txt": {
                        "sha256": _sha256_file(escape_path),
                        "size": 1,
                    }
                }
            ),
        )
        with mock.patch.object(
            app_backup,
            "_sha256_file",
            side_effect=AssertionError("outside file must not be hashed"),
        ) as hashed:
            result = app_backup.rollback(
                backup_dir, self.target_app, dry_run=True
            )
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "verify_backup")
        hashed.assert_not_called()
        self.assertEqual(escape_path.read_text(encoding="utf-8"), "x")

    def test_rollback_rejects_dataroot_target(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        dataroot = self.temp_root / "fake_dataroot"
        dataroot.mkdir()

        with patch("core.data_paths.get_data_root", return_value=dataroot):
            result = app_backup.rollback(backup_dir, dataroot)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "safety_check")
        self.assertTrue(any("DataRoot" in e for e in result["errors"]))
        self.assertFalse(list(dataroot.glob(".pre-rollback-*")))

    def test_rollback_rejects_active_app_root_target(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        before = {
            p.relative_to(self.app_root).as_posix(): _sha256_file(p)
            for p in self.app_root.rglob("*")
            if p.is_file()
        }
        result = app_backup.rollback(backup_dir, self.app_root)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "safety_check")
        self.assertTrue(any("APP_ROOT" in e for e in result["errors"]))
        self.assertFalse(list(self.app_root.glob(".pre-rollback-*")))
        after = {
            p.relative_to(self.app_root).as_posix(): _sha256_file(p)
            for p in self.app_root.rglob("*")
            if p.is_file()
        }
        self.assertEqual(before, after)

    def test_rollback_rejects_target_inside_app_root(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        inside_target = self.app_root / "nested_target"
        result = app_backup.rollback(backup_dir, inside_target)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "safety_check")
        self.assertFalse(inside_target.exists())
        self.assertFalse(list(self.app_root.glob(".pre-rollback-*")))

    def test_rollback_rejects_missing_dataroot_config(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        target_hash = _sha256_file(self.target_app / "agent.py")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AI_QA_DATA_DIR", None)
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "safety_check")
        self.assertTrue(any("DataRoot" in e for e in result["errors"]))
        self.assertEqual(_sha256_file(self.target_app / "agent.py"), target_hash)
        self.assertFalse(list(self.target_app.glob(".pre-rollback-*")))

    def test_rollback_rejects_relative_dataroot_config(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        with mock.patch.dict(
            os.environ, {"AI_QA_DATA_DIR": "relative_data_root"}, clear=False
        ):
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "safety_check")
        self.assertTrue(any("DataRoot" in e for e in result["errors"]))

    def test_rollback_rejects_import_failure_dataroot_config(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        with mock.patch.dict(sys.modules, {"core.data_paths": None}):
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "safety_check")
        self.assertTrue(any("DataRoot" in e for e in result["errors"]))

    def test_rollback_rejects_missing_backup_id(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        raw = json.loads((backup_dir / "manifest.json").read_text(encoding="utf-8"))
        del raw["backup_id"]
        (backup_dir / "manifest.json").write_text(json.dumps(raw), encoding="utf-8")
        target_hash = _sha256_file(self.target_app / "agent.py")
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "verify_backup")
        self.assertEqual(_sha256_file(self.target_app / "agent.py"), target_hash)
        self.assertFalse(list(self.target_app.glob(".pre-rollback-*")))

    def test_rollback_rejects_traversal_backup_id(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        raw = json.loads((backup_dir / "manifest.json").read_text(encoding="utf-8"))
        raw["backup_id"] = "../../outside"
        (backup_dir / "manifest.json").write_text(json.dumps(raw), encoding="utf-8")
        target_hash = _sha256_file(self.target_app / "agent.py")
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "verify_backup")
        self.assertEqual(_sha256_file(self.target_app / "agent.py"), target_hash)
        self.assertFalse(
            (self.temp_root / "outside").exists()
        )

    def test_rollback_rejects_missing_backup_file(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (backup_dir / "core" / "data_paths.py").unlink()
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "verify_backup")
        self.assertTrue(any("File hilang dalam backup" in e for e in result["errors"]))

    def test_rollback_rejects_destination_directory_before_prebackup(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        dest = self.target_app / "agent.py"
        dest.unlink()
        dest.mkdir()
        marker = dest / "keep.txt"
        marker.write_text("keep\n", encoding="utf-8")
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "restore")
        self.assertTrue(any("direktori" in e.lower() for e in result["errors"]))
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep\n")
        self.assertFalse(list(self.target_app.glob(".pre-rollback-*")))

    def test_rollback_rejects_destination_reparse_before_prebackup_write(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        external = self.temp_root / "external_restore_target"
        external.mkdir()
        outside_file = external / "data_paths.py"
        outside_file.write_text("outside sentinel\n", encoding="utf-8")
        outside_hash = _sha256_file(outside_file)

        target_core = self.target_app / "core"
        shutil.rmtree(target_core)
        junction = target_core
        if not _make_junction_or_dir_symlink(junction, external):
            self.skipTest("host cannot create directory junction/symlink")
        self.addCleanup(_remove_link, junction)

        agent_before = _sha256_file(self.target_app / "agent.py")
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "restore")
        self.assertTrue(
            any("reparse" in e.lower() or "symlink" in e.lower() for e in result["errors"])
        )
        self.assertEqual(_sha256_file(self.target_app / "agent.py"), agent_before)
        self.assertEqual(_sha256_file(outside_file), outside_hash)
        self.assertFalse(list(self.target_app.glob(".pre-rollback-*")))
        self.assertFalse(list(external.rglob(".*.tmp")))

    def test_pre_backup_creation_failure_structured(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        before = _sha256_file(self.target_app / "agent.py")
        with mock.patch.object(
            Path, "mkdir", side_effect=PermissionError("pre-backup denied")
        ):
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "pre_backup")
        self.assertIsNone(result["pre_backup_dir"])
        self.assertEqual(_sha256_file(self.target_app / "agent.py"), before)
        self.assertFalse(list(self.target_app.glob(".pre-rollback-*")))

    def test_pre_backup_copy_failure_structured_and_cleaned(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        before = _sha256_file(self.target_app / "agent.py")
        with mock.patch.object(
            app_backup.shutil,
            "copy2",
            side_effect=OSError("pre-backup copy failed"),
        ):
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "pre_backup")
        self.assertIsNone(result["pre_backup_dir"])
        self.assertEqual(_sha256_file(self.target_app / "agent.py"), before)
        self.assertFalse(list(self.target_app.glob(".pre-rollback-*")))

    def test_pre_backup_existing_folder_rejected(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        existing = self.target_app / f".pre-rollback-{manifest['backup_id']}"
        existing.mkdir()
        marker = existing / "marker.txt"
        marker.write_text("keep\n", encoding="utf-8")
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "pre_backup")
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep\n")

    def test_restore_uses_atomic_replace(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (self.target_app / "agent.py").write_text("modified agent\n", encoding="utf-8")
        with mock.patch.object(
            app_backup.os, "replace", wraps=os.replace
        ) as replaced:
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertTrue(result["ok"], result["errors"])
        self.assertGreaterEqual(replaced.call_count, 1)
        self.assertEqual(
            _sha256_file(self.target_app / "agent.py"),
            _sha256_file(backup_dir / "agent.py"),
        )
        self.assertFalse(list(self.target_app.rglob(".*.tmp")))

    def test_restore_copy_exception_preserves_original_and_cleans_temp(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (self.target_app / "agent.py").write_text("modified agent\n", encoding="utf-8")
        original_hash = _sha256_file(self.target_app / "agent.py")
        with mock.patch.object(
            app_backup.shutil,
            "copyfileobj",
            side_effect=OSError("disk full"),
        ):
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "restore")
        self.assertTrue(any("disk full" in e for e in result["errors"]))
        self.assertEqual(_sha256_file(self.target_app / "agent.py"), original_hash)
        self.assertFalse(list(self.target_app.rglob(".*.tmp")))
        self.assertIsNotNone(result["pre_backup_dir"])
        pre_backup = Path(result["pre_backup_dir"])
        self.assertEqual(_sha256_file(pre_backup / "agent.py"), original_hash)

    def test_restore_checksum_mismatch_preserves_original_and_cleans_temp(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (self.target_app / "agent.py").write_text("modified agent\n", encoding="utf-8")
        original_hash = _sha256_file(self.target_app / "agent.py")
        real_sha = app_backup._sha256_file

        def fake_sha(path):
            p = Path(path)
            if p.name.endswith(".tmp"):
                return "0" * 64
            return real_sha(p)

        with mock.patch.object(app_backup, "_sha256_file", side_effect=fake_sha):
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "restore")
        self.assertTrue(any("Checksum" in e for e in result["errors"]))
        self.assertEqual(_sha256_file(self.target_app / "agent.py"), original_hash)
        self.assertFalse(list(self.target_app.rglob(".*.tmp")))
        pre_backup = Path(result["pre_backup_dir"])
        self.assertEqual(_sha256_file(pre_backup / "agent.py"), original_hash)

    def test_restore_replacement_exception_preserves_original_and_cleans_temp(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (self.target_app / "agent.py").write_text("modified agent\n", encoding="utf-8")
        original_hash = _sha256_file(self.target_app / "agent.py")
        with mock.patch.object(
            app_backup.os,
            "replace",
            side_effect=PermissionError("locked destination"),
        ):
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "restore")
        self.assertTrue(any("locked destination" in e for e in result["errors"]))
        self.assertEqual(_sha256_file(self.target_app / "agent.py"), original_hash)
        self.assertFalse(list(self.target_app.rglob(".*.tmp")))
        self.assertIsNotNone(result["pre_backup_dir"])
        self.assertTrue(Path(result["pre_backup_dir"]).is_dir())

    def test_restore_fail_fast_stops_after_first_failure(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        before = {
            p.relative_to(self.target_app).as_posix(): _sha256_file(p)
            for p in self.target_app.rglob("*")
            if p.is_file()
        }
        with mock.patch.object(
            app_backup.os,
            "replace",
            side_effect=PermissionError("stop on first failure"),
        ) as replaced:
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "restore")
        self.assertEqual(replaced.call_count, 1)
        self.assertEqual(result["restored_files"], [])
        after = {
            p.relative_to(self.target_app).as_posix(): _sha256_file(p)
            for p in self.target_app.rglob("*")
            if p.is_file()
            and not p.relative_to(self.target_app).as_posix().startswith(
                ".pre-rollback-"
            )
        }
        self.assertEqual(before, after)
        self.assertIsNotNone(result["pre_backup_dir"])
        self.assertTrue(Path(result["pre_backup_dir"]).is_dir())
        self.assertFalse(list(self.target_app.rglob(".*.tmp")))

    def test_restore_structured_failure_result_shape(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        with mock.patch.object(
            app_backup.os,
            "replace",
            side_effect=PermissionError("blocked"),
        ):
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertEqual(
            set(result.keys()),
            {
                "ok",
                "errors",
                "restored_files",
                "dry_run",
                "pre_backup_dir",
                "manifest_backup_id",
                "stage",
            },
        )
        self.assertIsInstance(result["errors"], list)
        self.assertIsInstance(result["restored_files"], list)
        self.assertFalse(result["dry_run"])
        self.assertEqual(result["manifest_backup_id"], manifest["backup_id"])

    def test_restore_readonly_destination_rejected(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        dest = self.target_app / "agent.py"
        dest.write_text("modified agent\n", encoding="utf-8")
        original_hash = _sha256_file(dest)
        os.chmod(dest, stat.S_IREAD)
        self.addCleanup(lambda: os.chmod(dest, stat.S_IREAD | stat.S_IWRITE))
        result = app_backup.rollback(backup_dir, self.target_app)
        if result["ok"]:
            self.skipTest("host permits replacement of read-only destination")
        self.assertEqual(result["stage"], "restore")
        self.assertEqual(_sha256_file(dest), original_hash)
        self.assertFalse(list(self.target_app.rglob(".*.tmp")))
        self.assertIsNotNone(result["pre_backup_dir"])


class AppBackupListTests(AppBackupTestBase):
    """Tests for list_backups()."""

    def test_list_empty(self):
        self.assertEqual(app_backup.list_backups(self.backup_root), [])

    def test_list_valid_backups(self):
        m1 = self._make_backup()
        m2 = self._make_backup()
        backups = app_backup.list_backups(self.backup_root)
        self.assertEqual(len(backups), 2)
        ids = {b["backup_id"] for b in backups}
        self.assertIn(m1["backup_id"], ids)
        self.assertIn(m2["backup_id"], ids)

    def test_list_skips_invalid_backup(self):
        self._make_backup()
        invalid = self.backup_root / "invalid-backup"
        invalid.mkdir()
        (invalid / "manifest.json").write_text("{bad", encoding="utf-8")
        backups = app_backup.list_backups(self.backup_root)
        self.assertEqual(len(backups), 1)


class AppBackupReparseTests(AppBackupTestBase):
    """Windows junction/symlink/reparse-point containment tests."""

    def test_collect_skips_directory_junction_or_symlink(self):
        external = self.temp_root / "external_tree"
        external.mkdir()
        (external / "leak.py").write_text("SECRET = 'outside'\n", encoding="utf-8")
        junction = self.app_root / "core" / "linked_external"
        if not _make_junction_or_dir_symlink(junction, external):
            self.skipTest("host cannot create directory junction/symlink")
        self.addCleanup(_remove_link, junction)
        self.assertTrue(app_backup._is_reparse_or_symlink(junction))
        manifest = self._make_backup()
        files = manifest["files"]
        self.assertFalse(any("linked_external" in key for key in files))
        backup_dir = self.backup_root / manifest["backup_id"]
        self.assertFalse(
            any("leak.py" in p.name for p in backup_dir.rglob("*"))
        )

    def test_collect_skips_symlink_file_to_external_file(self):
        external = self.temp_root / "external_script.ps1"
        external.write_text("Write-Host 'outside'\n", encoding="utf-8")
        link = self.app_root / "linked_script.ps1"
        if not _make_file_symlink(link, external):
            self.skipTest("host cannot create file symlink")
        self.addCleanup(_remove_link, link)
        self.assertTrue(app_backup._is_reparse_or_symlink(link))
        manifest = self._make_backup()
        self.assertNotIn("linked_script.ps1", manifest["files"])

    def test_verify_rejects_symlink_entry_pointing_inside(self):
        backup_dir = self.temp_root / "symlink_entry_backup"
        backup_dir.mkdir()
        real_file = backup_dir / "real_agent.py"
        real_file.write_text("print('real')\n", encoding="utf-8")
        link = backup_dir / "agent.py"
        if not _make_file_symlink(link, real_file):
            self.skipTest("host cannot create file symlink")
        self.addCleanup(_remove_link, link)
        _write_manifest(
            backup_dir,
            _valid_manifest(
                {
                    "agent.py": {
                        "sha256": _sha256_file(real_file),
                        "size": real_file.stat().st_size,
                    }
                }
            ),
        )
        with mock.patch.object(
            app_backup,
            "_sha256_file",
            side_effect=AssertionError("reparse entry must not be hashed"),
        ) as hashed:
            result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(
            any("symlink/reparse" in e.lower() for e in result["errors"])
        )
        hashed.assert_not_called()

    def test_verify_rejects_junction_entry_pointing_outside(self):
        external = self.temp_root / "external_outside"
        external.mkdir()
        outside_file = external / "agent.py"
        outside_file.write_text("print('outside')\n", encoding="utf-8")
        backup_dir = self.temp_root / "junction_entry_backup"
        backup_dir.mkdir()
        junction = backup_dir / "linked"
        if not _make_junction_or_dir_symlink(junction, external):
            self.skipTest("host cannot create directory junction/symlink")
        self.addCleanup(_remove_link, junction)
        _write_manifest(
            backup_dir,
            _valid_manifest(
                {
                    "linked/agent.py": {
                        "sha256": _sha256_file(outside_file),
                        "size": outside_file.stat().st_size,
                    }
                }
            ),
        )
        with mock.patch.object(
            app_backup,
            "_sha256_file",
            side_effect=AssertionError("outside entry must not be hashed"),
        ) as hashed:
            result = app_backup.verify_backup(backup_dir)
        self.assertFalse(result["valid"])
        self.assertTrue(
            any("batas" in e.lower() or "symlink/reparse" in e.lower() for e in result["errors"])
        )
        hashed.assert_not_called()
        self.assertEqual(
            outside_file.read_text(encoding="utf-8"), "print('outside')\n"
        )


if __name__ == "__main__":
    unittest.main()
