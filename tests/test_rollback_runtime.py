"""Integration tests for application backup and rollback (V1-C4.3).

All tests use temporary directories outside the repository. No user DataRoot,
no credentials, no .venv, and no repository files are touched or modified by
these tests. Tests are repeatable (unique backup IDs per test) and clean up
their own temporary resources.

Scope: runtime rollback integration test on synthetic application root.

Isolation guarantees:
- app_backup.APP_ROOT is patched via unittest.mock.patch so create_backup()
  reads from the synthetic application root, never from the live repository.
- AI_QA_DATA_DIR is set to a temporary DataRoot per test and restored
  afterward, so DataRoot safety checks are exercised, not silently skipped.
- Every test uses tempfile.TemporaryDirectory() with addCleanup, so no
  repository file is written and no temporary file is left behind.
"""

import hashlib
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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


def _make_synthetic_data_root(root: Path) -> None:
    """Create a minimal synthetic DataRoot mirroring real DataRoot layout."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "projects").mkdir()
    (root / "evidence").mkdir()
    (root / "reports").mkdir()
    (root / "logs").mkdir()
    projects_dir = root / "projects"
    proj = projects_dir / "proj_alpha"
    proj.mkdir(parents=True)
    evidence_dir = proj / "evidence" / "screenshots"
    evidence_dir.mkdir(parents=True)
    (evidence_dir / "shot.png").write_bytes(b"synthetic image fixture")
    (proj / "evidence" / "evidence_index.json").write_text(
        '{"sha256": "placeholder"}', encoding="utf-8"
    )
    reports_dir = root / "reports"
    (reports_dir / "report.json").write_text('{"synthetic": true}', encoding="utf-8")


class AppRollbackRuntimeTests(unittest.TestCase):
    """Integration tests for application backup and rollback on synthetic root."""

    def setUp(self):
        # Temp directory for everything in this test.
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.temp_root = Path(self.temp.name)

        # Synthetic application root (backup source, NOT the live repo).
        self.app_root = self.temp_root / "synthetic_app"
        _make_synthetic_app_root(self.app_root)

        # Synthetic DataRoot (isolated per test).
        self.data_root = self.temp_root / "synthetic_dataroot"
        _make_synthetic_data_root(self.data_root)

        # Backup destination outside both synthetic app root and DataRoot.
        self.backup_root = self.temp_root / "backups"
        self.backup_root.mkdir()

        # Target application root (rollback target, NOT the live repo).
        self.target_app = self.temp_root / "target_app"
        _make_synthetic_app_root(self.target_app)

        # Patch app_backup.APP_ROOT so create_backup() reads from synthetic root.
        self._app_root_patcher = mock.patch(
            "core.app_backup.APP_ROOT", self.app_root
        )
        self._app_root_patcher.start()
        self.addCleanup(self._app_root_patcher.stop)

        # Set AI_QA_DATA_DIR to temporary DataRoot so DataRoot safety checks
        # are exercised, not silently skipped.
        self._old_data_dir = os.environ.get("AI_QA_DATA_DIR")
        os.environ["AI_QA_DATA_DIR"] = str(self.data_root)
        self.addCleanup(self._restore_data_dir)

    def _restore_data_dir(self):
        if self._old_data_dir is None:
            os.environ.pop("AI_QA_DATA_DIR", None)
        else:
            os.environ["AI_QA_DATA_DIR"] = self._old_data_dir

    def _make_backup(self):
        return app_backup.create_backup(self.backup_root)

    # ------------------------------------------------------------------
    # Scenario 1: Synthetic application root dapat dibackup.
    # ------------------------------------------------------------------
    def test_synthetic_app_root_can_be_backed_up(self):
        manifest = self._make_backup()
        self.assertIn("backup_id", manifest)
        self.assertIn("timestamp", manifest)
        self.assertIn("app_root", manifest)
        self.assertIn("file_count", manifest)
        self.assertIn("files", manifest)
        self.assertGreater(manifest["file_count"], 0)
        self.assertTrue(manifest["backup_id"].startswith("app-"))
        # app_root dalam manifest harus merujuk ke synthetic root, bukan live repo.
        self.assertEqual(manifest["app_root"], str(self.app_root))
        backup_dir = self.backup_root / manifest["backup_id"]
        self.assertTrue(backup_dir.is_dir())
        self.assertTrue((backup_dir / "manifest.json").is_file())

    # ------------------------------------------------------------------
    # Scenario 2: Backup menghasilkan manifest valid dan file_count > 0.
    # ------------------------------------------------------------------
    def test_backup_manifest_valid_and_file_count_gt_zero(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        result = app_backup.verify_backup(backup_dir)
        self.assertTrue(result["valid"], f"backup verify failed: {result['errors']}")
        self.assertEqual(result["errors"], [])
        self.assertGreater(result["verified_files"], 0)

    # ------------------------------------------------------------------
    # Scenario 3: SHA-256 file backup cocok dengan manifest.
    # ------------------------------------------------------------------
    def test_backup_sha256_matches_manifest(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        for rel, entry in manifest["files"].items():
            fpath = backup_dir / rel
            actual = _sha256_file(fpath)
            self.assertEqual(actual, entry["sha256"], f"SHA-256 mismatch for {rel}")

    # ------------------------------------------------------------------
    # Scenario 4: Target application root dapat dimodifikasi setelah backup.
    # ------------------------------------------------------------------
    def test_target_can_be_modified_after_backup(self):
        manifest = self._make_backup()
        target_agent = self.target_app / "agent.py"
        target_agent.write_text("modified agent\n", encoding="utf-8")
        modified_hash = _sha256_file(target_agent)
        backup_agent = self.backup_root / manifest["backup_id"] / "agent.py"
        backup_hash = _sha256_file(backup_agent)
        self.assertNotEqual(modified_hash, backup_hash)

    # ------------------------------------------------------------------
    # Scenario 5: Rollback memulihkan file target sesuai backup.
    # ------------------------------------------------------------------
    def test_rollback_restores_files(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (self.target_app / "agent.py").write_text("modified agent\n", encoding="utf-8")
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertTrue(result["ok"], f"rollback failed: {result['errors']}")
        self.assertEqual(result["stage"], "complete")
        self.assertGreater(len(result["restored_files"]), 0)
        backup_agent = backup_dir / "agent.py"
        target_agent = self.target_app / "agent.py"
        self.assertEqual(
            _sha256_file(target_agent), _sha256_file(backup_agent)
        )

    # ------------------------------------------------------------------
    # Scenario 6: SHA-256 file hasil rollback cocok dengan manifest.
    # ------------------------------------------------------------------
    def test_rollback_sha256_matches_manifest(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (self.target_app / "agent.py").write_text("modified agent\n", encoding="utf-8")
        app_backup.rollback(backup_dir, self.target_app)
        for rel, entry in manifest["files"].items():
            fpath = self.target_app / rel
            if fpath.is_file():
                actual = _sha256_file(fpath)
                self.assertEqual(actual, entry["sha256"], f"checksum mismatch: {rel}")

    # ------------------------------------------------------------------
    # Scenario 7: File target yang tidak tercantum dalam manifest tetap utuh.
    # ------------------------------------------------------------------
    def test_non_manifest_file_untouched(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        non_manifest_file = self.target_app / "extra_file.txt"
        non_manifest_file.write_text("extra content\n", encoding="utf-8")
        non_manifest_hash_before = _sha256_file(non_manifest_file)
        non_manifest_dir = self.target_app / "extra_dir"
        non_manifest_dir.mkdir()
        (non_manifest_dir / "nested.txt").write_text("nested\n", encoding="utf-8")
        app_backup.rollback(backup_dir, self.target_app)
        self.assertEqual(
            _sha256_file(non_manifest_file), non_manifest_hash_before
        )
        self.assertTrue((non_manifest_dir / "nested.txt").is_file())

    # ------------------------------------------------------------------
    # Scenario 8: Dry-run tidak mengubah file target.
    # ------------------------------------------------------------------
    def test_dry_run_does_not_modify(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (self.target_app / "agent.py").write_text("modified agent\n", encoding="utf-8")
        before_hash = _sha256_file(self.target_app / "agent.py")
        result = app_backup.rollback(backup_dir, self.target_app, dry_run=True)
        self.assertTrue(result["ok"])
        self.assertTrue(result["dry_run"])
        self.assertEqual(_sha256_file(self.target_app / "agent.py"), before_hash)

    # ------------------------------------------------------------------
    # Scenario 9: Pre-rollback backup dibuat dan berisi state sebelum rollback.
    # ------------------------------------------------------------------
    def test_pre_rollback_backup_created(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (self.target_app / "agent.py").write_text("modified agent\n", encoding="utf-8")
        modified_hash = _sha256_file(self.target_app / "agent.py")
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertTrue(result["ok"])
        self.assertIsNotNone(result["pre_backup_dir"])
        pre_backup = Path(result["pre_backup_dir"])
        self.assertTrue(pre_backup.is_dir())
        pre_agent = pre_backup / "agent.py"
        self.assertTrue(pre_agent.is_file())
        self.assertEqual(_sha256_file(pre_agent), modified_hash)

    # ------------------------------------------------------------------
    # Scenario 10: Backup rusak ditolak tanpa mengubah target.
    # ------------------------------------------------------------------
    def test_corrupt_backup_rejected(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (backup_dir / "manifest.json").write_text("{bad json", encoding="utf-8")
        target_agent_before = _sha256_file(self.target_app / "agent.py")
        result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "verify_backup")
        self.assertEqual(
            _sha256_file(self.target_app / "agent.py"), target_agent_before
        )

    # ------------------------------------------------------------------
    # Scenario 11: Path traversal ditolak tanpa mengubah file di luar target.
    # ------------------------------------------------------------------
    def test_path_traversal_rejected(self):
        backup_dir = self.temp_root / "traversal_backup"
        backup_dir.mkdir()
        manifest = {
            "backup_id": "app-20260101T000000000000",
            "timestamp": "2026-01-01T00:00:00+00:00",
            "app_root": str(self.app_root),
            "git_revision": None,
            "file_count": 1,
            "files": {
                "../../escape.txt": {"sha256": "deadbeef", "size": 1},
            },
        }
        (backup_dir / "manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        escape_path = self.temp_root / "escape.txt"
        escape_path.write_text("x", encoding="utf-8")
        manifest["files"]["../../escape.txt"]["sha256"] = _sha256_file(escape_path)
        (backup_dir / "manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        target_agent_before = _sha256_file(self.target_app / "agent.py")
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
            _sha256_file(self.target_app / "agent.py"), target_agent_before
        )
        self.assertFalse(list(self.target_app.glob(".pre-rollback-*")))

    # ------------------------------------------------------------------
    # Scenario 12: Active APP_ROOT target ditolak tanpa side effect.
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # Scenario 13: Missing DataRoot configuration fails closed.
    # ------------------------------------------------------------------
    def test_missing_dataroot_config_fails_closed(self):
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        target_before = _sha256_file(self.target_app / "agent.py")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AI_QA_DATA_DIR", None)
            result = app_backup.rollback(backup_dir, self.target_app)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "safety_check")
        self.assertTrue(any("DataRoot" in e for e in result["errors"]))
        self.assertEqual(
            _sha256_file(self.target_app / "agent.py"), target_before
        )
        self.assertFalse(list(self.target_app.glob(".pre-rollback-*")))

    # ------------------------------------------------------------------
    # Scenario 12: Smoke test setelah rollback berhasil.
    # ------------------------------------------------------------------
    def test_smoke_test_after_rollback(self):
        """Smoke test: key synthetic app files are restored after rollback.

        This is a FILE RESTORATION VERIFICATION, not an actual application
        runtime test. agent.py is not imported or executed as a process.
        """
        manifest = self._make_backup()
        backup_dir = self.backup_root / manifest["backup_id"]
        (self.target_app / "agent.py").write_text("modified agent\n", encoding="utf-8")
        app_backup.rollback(backup_dir, self.target_app)
        # Verify key synthetic app files exist and are readable.
        self.assertTrue((self.target_app / "agent.py").is_file())
        self.assertTrue((self.target_app / "requirements.txt").is_file())
        self.assertTrue((self.target_app / "core" / "data_paths.py").is_file())
        self.assertTrue((self.target_app / "modules" / "documentation_generator.py").is_file())
        self.assertTrue((self.target_app / "config" / "project_template.json").is_file())
        # Verify rollback actually restored content (target differs from modification).
        agent_content = (self.target_app / "agent.py").read_text(encoding="utf-8")
        self.assertNotEqual(agent_content, "modified agent\n")
        # Verify restored content matches backup content.
        backup_agent = backup_dir / "agent.py"
        self.assertTrue(backup_agent.is_file())
        self.assertEqual(
            _sha256_file(self.target_app / "agent.py"),
            _sha256_file(backup_agent),
        )


if __name__ == "__main__":
    unittest.main()
