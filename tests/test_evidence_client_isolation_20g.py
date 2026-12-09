"""Checkpoint 20G: client-scoped evidence isolation tests."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import data_paths, evidence_manager, evidence_viewer


PROJECT_ID = "SHARED_PROJECT"
SAME_FILE_NAME = "shot.png"


class EvidenceClientIsolation20GTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

        # get_projects_dir() reads data_paths.DATA_ROOT at call time, so this
        # exercises the real namespace mapping and the real client_id rule.
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)

        self.legacy_root = self.root / "projects"
        for module in (evidence_manager, evidence_viewer):
            patcher = patch.object(module, "PROJECTS_DIR", self.legacy_root)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _client_projects_dir(self, client_id):
        return self.root / "clients" / client_id / "projects"

    def _make_project(self, projects_dir, project_id=PROJECT_ID):
        project_dir = projects_dir / project_id
        (project_dir / "evidence" / "screenshots").mkdir(parents=True)
        (project_dir / "project_config.json").write_text(
            json.dumps({"project_id": project_id}), encoding="utf-8"
        )
        return project_dir

    def _write_evidence(self, project_dir, data, name=SAME_FILE_NAME):
        path = project_dir / "evidence" / "screenshots" / name
        path.write_bytes(data)
        return path

    def test_legacy_mode_without_client_id_still_works(self):
        project_dir = self._make_project(self.legacy_root)
        image = self._write_evidence(project_dir, b"legacy-bytes")

        record = evidence_manager.register_evidence(
            PROJECT_ID, image, "screenshot", "test_fixture"
        )

        self.assertEqual(
            [item["evidence_id"] for item in evidence_manager.list_evidence(PROJECT_ID)],
            [record["evidence_id"]],
        )
        self.assertTrue(
            evidence_manager.verify_evidence(PROJECT_ID, record["evidence_id"])
        )
        self.assertTrue(
            (project_dir / "evidence" / "evidence_index.json").is_file()
        )
        self.assertEqual(
            evidence_viewer.resolve_evidence_path(PROJECT_ID, record["evidence_id"]),
            image.resolve(),
        )

    def test_two_clients_same_project_and_filename_are_isolated(self):
        alpha_dir = self._make_project(self._client_projects_dir("alpha"))
        beta_dir = self._make_project(self._client_projects_dir("beta"))
        alpha_image = self._write_evidence(alpha_dir, b"alpha-bytes")
        beta_image = self._write_evidence(beta_dir, b"beta-bytes")

        alpha_record = evidence_manager.register_evidence(
            PROJECT_ID, alpha_image, "screenshot", "test_fixture",
            client_id="alpha",
        )
        beta_record = evidence_manager.register_evidence(
            PROJECT_ID, beta_image, "screenshot", "test_fixture",
            client_id="beta",
        )

        # Identical file names must not overwrite each other.
        self.assertEqual(alpha_image.read_bytes(), b"alpha-bytes")
        self.assertEqual(beta_image.read_bytes(), b"beta-bytes")
        self.assertNotEqual(
            alpha_record["evidence_id"], beta_record["evidence_id"]
        )

        alpha_index = alpha_dir / "evidence" / "evidence_index.json"
        beta_index = beta_dir / "evidence" / "evidence_index.json"
        self.assertEqual(
            json.loads(alpha_index.read_text(encoding="utf-8"))["evidence"][0][
                "evidence_id"
            ],
            alpha_record["evidence_id"],
        )
        self.assertEqual(
            json.loads(beta_index.read_text(encoding="utf-8"))["evidence"][0][
                "evidence_id"
            ],
            beta_record["evidence_id"],
        )

        # Listing and verification stay inside each client namespace.
        self.assertEqual(
            [
                item["evidence_id"]
                for item in evidence_manager.list_evidence(
                    PROJECT_ID, client_id="alpha"
                )
            ],
            [alpha_record["evidence_id"]],
        )
        self.assertEqual(
            [
                item["evidence_id"]
                for item in evidence_manager.list_evidence(
                    PROJECT_ID, client_id="beta"
                )
            ],
            [beta_record["evidence_id"]],
        )
        self.assertTrue(
            evidence_manager.verify_evidence(
                PROJECT_ID, alpha_record["evidence_id"], client_id="alpha"
            )
        )
        self.assertTrue(
            evidence_manager.verify_evidence(
                PROJECT_ID, beta_record["evidence_id"], client_id="beta"
            )
        )
        with self.assertRaises(KeyError):
            evidence_manager.verify_evidence(
                PROJECT_ID, alpha_record["evidence_id"], client_id="beta"
            )
        with self.assertRaises(KeyError):
            evidence_manager.verify_evidence(
                PROJECT_ID, beta_record["evidence_id"], client_id="alpha"
            )

    def test_viewer_cannot_read_another_clients_evidence(self):
        alpha_dir = self._make_project(self._client_projects_dir("alpha"))
        self._make_project(self._client_projects_dir("beta"))
        alpha_image = self._write_evidence(alpha_dir, b"alpha-bytes")
        alpha_record = evidence_manager.register_evidence(
            PROJECT_ID, alpha_image, "screenshot", "test_fixture",
            client_id="alpha",
        )

        with self.assertRaises(KeyError):
            evidence_viewer.get_evidence_details(
                PROJECT_ID, alpha_record["evidence_id"], client_id="beta"
            )
        with self.assertRaises(KeyError):
            evidence_viewer.resolve_evidence_path(
                PROJECT_ID, alpha_record["evidence_id"], client_id="beta"
            )
        self.assertEqual(
            evidence_viewer.resolve_evidence_path(
                PROJECT_ID, alpha_record["evidence_id"], client_id="alpha"
            ),
            alpha_image.resolve(),
        )

    def test_legacy_and_client_namespaces_do_not_cross_read(self):
        legacy_dir = self._make_project(self.legacy_root)
        alpha_dir = self._make_project(self._client_projects_dir("alpha"))
        legacy_image = self._write_evidence(legacy_dir, b"legacy-bytes")
        alpha_image = self._write_evidence(alpha_dir, b"alpha-bytes")

        legacy_record = evidence_manager.register_evidence(
            PROJECT_ID, legacy_image, "screenshot", "test_fixture"
        )
        alpha_record = evidence_manager.register_evidence(
            PROJECT_ID, alpha_image, "screenshot", "test_fixture",
            client_id="alpha",
        )

        self.assertEqual(
            [item["evidence_id"] for item in evidence_manager.list_evidence(PROJECT_ID)],
            [legacy_record["evidence_id"]],
        )
        self.assertEqual(
            [
                item["evidence_id"]
                for item in evidence_manager.list_evidence(
                    PROJECT_ID, client_id="alpha"
                )
            ],
            [alpha_record["evidence_id"]],
        )
        with self.assertRaises(KeyError):
            evidence_viewer.get_evidence_details(
                PROJECT_ID, alpha_record["evidence_id"]
            )
        with self.assertRaises(KeyError):
            evidence_viewer.get_evidence_details(
                PROJECT_ID, legacy_record["evidence_id"], client_id="alpha"
            )

    def test_explicit_client_never_falls_back_to_legacy_namespace(self):
        self._make_project(self.legacy_root)

        self.assertEqual(evidence_manager.list_evidence(PROJECT_ID), ())

        with self.assertRaises(FileNotFoundError):
            evidence_manager.list_evidence(PROJECT_ID, client_id="alpha")
        with self.assertRaises(FileNotFoundError):
            evidence_viewer.list_project_evidence(PROJECT_ID, client_id="alpha")

    def test_invalid_client_id_is_rejected(self):
        for bad_client_id in ("../alpha", "alpha/beta", "alpha\\beta", ""):
            with self.subTest(client_id=bad_client_id):
                with self.assertRaises(ValueError):
                    evidence_manager.list_evidence(
                        PROJECT_ID, client_id=bad_client_id
                    )
                with self.assertRaises(ValueError):
                    evidence_viewer.list_project_evidence(
                        PROJECT_ID, client_id=bad_client_id
                    )

    def test_register_rejects_file_outside_client_evidence_dir(self):
        alpha_dir = self._make_project(self._client_projects_dir("alpha"))
        outside = alpha_dir / "outside.png"
        outside.write_bytes(b"not evidence")

        with self.assertRaises(ValueError):
            evidence_manager.register_evidence(
                PROJECT_ID, outside, "screenshot", "test_fixture",
                client_id="alpha",
            )

    def test_viewer_rejects_tampered_traversal_path(self):
        alpha_dir = self._make_project(self._client_projects_dir("alpha"))
        image = self._write_evidence(alpha_dir, b"alpha-bytes")
        (alpha_dir / "outside.png").write_bytes(b"outside")
        record = evidence_manager.register_evidence(
            PROJECT_ID, image, "screenshot", "test_fixture", client_id="alpha"
        )

        index = alpha_dir / "evidence" / "evidence_index.json"
        payload = json.loads(index.read_text(encoding="utf-8"))
        payload["evidence"][0]["file_path"] = "../outside.png"
        index.write_text(json.dumps(payload), encoding="utf-8")

        with self.assertRaises(ValueError):
            evidence_viewer.resolve_evidence_path(
                PROJECT_ID, record["evidence_id"], client_id="alpha"
            )

    def test_client_namespace_mapping_uses_data_paths_rule(self):
        self.assertEqual(
            data_paths.get_projects_dir(None), self.root / "projects"
        )
        self.assertEqual(
            data_paths.get_projects_dir("alpha"),
            self.root / "clients" / "alpha" / "projects",
        )
        with self.assertRaises(ValueError):
            data_paths.get_projects_dir("../alpha")


if __name__ == "__main__":
    unittest.main()
