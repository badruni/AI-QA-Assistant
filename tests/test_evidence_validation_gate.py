"""Test untuk Evidence Validation Gate pada AIIntegrationManager.explain_findings().

Menguji perilaku gate validasi evidence sebelum provider AI dipanggil:
- AI tidak dipanggil untuk finding dengan evidence PARTIAL/INVALID/NOT_PROVIDED
- AI hanya dipanggil untuk finding dengan evidence VALID
- Deterministic fallback digunakan untuk finding non-VALID
- Metadata per finding: ai_called, fallback_used, review_required, error
- Aggregate ai_used dan fallback dihitung dari masing-masing finding
- Project/client isolation dalam verifikasi evidence
- Backward compatibility dengan pemanggil lama

Test menggunakan mock provider (tidak ada live AI/Ollama request).
"""

import hashlib
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

import core.data_paths as data_paths
import core.evidence_manager as evidence_manager
import core.findings as findings_module
import core.project_manager as project_manager
from core.ai_provider import AIConfig, AIProvider, AIProviderUnavailable
from core.data_paths import get_projects_dir
from core.evidence_manager import register_evidence, verify_evidence, list_evidence
from core.findings import (
    Finding,
    FindingCategory,
    FindingConfidence,
    FindingSeverity,
    FindingSource,
    FindingStatus,
)
from modules.ai_integration import AIIntegrationConfig, AIIntegrationManager


# ============================================================================
# Helper: Fake AI Provider
# ============================================================================

class _FakeProvider(AIProvider):
    """Fake AI provider yang dapat dikontrol untuk pengujian."""

    def __init__(self, response='"AI deskripsi finding."', available=True,
                 raise_on_generate=False, exception_type=RuntimeError):
        self.response = response
        self.available = available
        self.prompts = []
        self.generate_call_count = 0
        self.raise_on_generate = raise_on_generate
        self.exception_type = exception_type

    def is_available(self):
        return self.available

    def generate(self, prompt, response_format=None):
        self.prompts.append(prompt)
        self.generate_call_count += 1
        if self.raise_on_generate:
            raise self.exception_type("Provider generate error")
        return self.response


# ============================================================================
# Helper: Buat Finding dengan evidence_ids
# ============================================================================

def _make_finding(finding_id="FND-EVG-20261216-0001",
                  project_id="TEST-PROJECT",
                  evidence_ids=(),
                  url="https://example.test/",
                  description="Halaman gagal dimuat dengan status HTTP 500",
                  client_id=None):
    """Buat Finding asli dari core.findings untuk pengujian."""
    f = Finding(
        finding_id=finding_id,
        project_id=project_id,
        category=FindingCategory.STRUCTURE,
        title="Halaman gagal dimuat",
        description=description,
        severity=FindingSeverity.HIGH,
        confidence=FindingConfidence.HIGH,
        status=FindingStatus.NEEDS_REVIEW,
        source=FindingSource.GENERIC_UAT,
        url=url,
        evidence_ids=evidence_ids,
        first_seen_at="2026-12-16T08:00:00Z",
        last_seen_at="2026-12-16T08:00:00Z",
        occurrence_count=1,
        fingerprint="evg123",
    )
    object.__setattr__(f, "client_id", client_id)
    return f


# ============================================================================
# Helper: Siapkan project dengan evidence terverifikasi
# ============================================================================

def _active_data_root():
    """DataRoot aktif yang di-patch oleh setUp (legacy projects = <root>/projects)."""
    return get_projects_dir(None).parent


def _setup_project_with_evidence(project_id="TEST-PROJECT", client_id=None):
    """Buat project dan register evidence yang valid di DataRoot isolasi aktif."""
    projects_dir = get_projects_dir(client_id)
    project_dir = projects_dir / project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    # Buat project_config.json. Untuk multi-client, sertakan client_id agar
    # get_project() menolak pembacaan lintas klien.
    config = {
        "project_id": project_id,
        "project_name": "Test Project",
        "base_url": "https://example.test/",
    }
    if client_id is not None:
        config["client_id"] = client_id
    (project_dir / "project_config.json").write_text(
        json.dumps(config), encoding="utf-8"
    )

    # Buat file screenshot palsu
    evidence_dir = project_dir / "evidence" / "screenshots"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    # Evidence valid
    ev_valid_path = evidence_dir / "valid_screenshot.png"
    ev_valid_path.write_bytes(b"valid screenshot content")
    ev_valid_hash = hashlib.sha256(b"valid screenshot content").hexdigest()

    # Register evidence
    rec = register_evidence(
        project_id=project_id,
        file_path=str(ev_valid_path),
        evidence_type="screenshot",
        source="playwright_chromium_browser",
        page_url="https://example.test/",
        title="Valid screenshot",
        client_id=client_id,
    )

    return {
        "temp_dir": str(_active_data_root()),
        "project_dir": project_dir,
        "project_id": project_id,
        "client_id": client_id,
        "evidence_id": rec["evidence_id"],
        "evidence_hash": rec["sha256"],
        "file_path": str(ev_valid_path),
    }


def _setup_project_with_missing_evidence(project_id="TEST-PROJECT-MISSING"):
    """Buat project dengan evidence yang terdaftar tapi file sudah dihapus."""
    project_dir = get_projects_dir(None) / project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    config_file = project_dir / "project_config.json"
    config_file.write_text(
        '{"project_id": "%s", "project_name": "Test Project Missing", "base_url": "https://example.test/"}' % project_id,
        encoding="utf-8",
    )

    evidence_dir = project_dir / "evidence" / "screenshots"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    # Buat file, register, lalu hapus
    ev_path = evidence_dir / "missing_screenshot.png"
    ev_path.write_bytes(b"content that will be deleted")

    rec = register_evidence(
        project_id=project_id,
        file_path=str(ev_path),
        evidence_type="screenshot",
        source="playwright_chromium_browser",
        page_url="https://example.test/",
        title="Missing screenshot",
    )

    # Hapus file
    ev_path.unlink()

    return {
        "temp_dir": str(_active_data_root()),
        "evidence_id": rec["evidence_id"],
    }


def _setup_project_with_hash_mismatch(project_id="TEST-PROJECT-HASH"):
    """Buat project dengan evidence yang file-nya diubah setelah registrasi."""
    project_dir = get_projects_dir(None) / project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    config_file = project_dir / "project_config.json"
    config_file.write_text(
        '{"project_id": "%s", "project_name": "Test Project Hash", "base_url": "https://example.test/"}' % project_id,
        encoding="utf-8",
    )

    evidence_dir = project_dir / "evidence" / "screenshots"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    ev_path = evidence_dir / "hash_mismatch.png"
    ev_path.write_bytes(b"original content")
    rec = register_evidence(
        project_id=project_id,
        file_path=str(ev_path),
        evidence_type="screenshot",
        source="playwright_chromium_browser",
        page_url="https://example.test/",
        title="Hash mismatch",
    )

    # Ubah konten file setelah registrasi
    ev_path.write_bytes(b"MODIFIED CONTENT - hash will not match")

    return {
        "temp_dir": str(_active_data_root()),
        "evidence_id": rec["evidence_id"],
    }


# ============================================================================
# Test Class
# ============================================================================

class EvidenceValidationGateTests(unittest.TestCase):
    """Test Evidence Validation Gate pada AIIntegrationManager."""

    _ENV_KEYS = (
        "AI_QA_DATA_DIR",
        "AI_QA_AI_ENABLED",
        "AI_QA_AI_PROVIDER",
        "AI_QA_AI_ENDPOINT",
        "AI_QA_AI_MODEL",
    )

    def setUp(self):
        # Setiap test memakai DataRoot sementara yang terisolasi. Semua modul
        # yang menyimpan referensi path saat import di-patch agar konsisten
        # menunjuk ke root ini (bukan DataRoot bersama C:\tmp\test_ev).
        self._saved_env = {key: os.environ.get(key) for key in self._ENV_KEYS}
        self.temp_dirs = []
        self._temp_root = Path(tempfile.mkdtemp(prefix="evg_dataroot_"))
        legacy_projects = self._temp_root / "projects"
        self._patchers = [
            patch.object(data_paths, "DATA_ROOT", self._temp_root),
            patch.object(data_paths, "PROJECTS_DIR", legacy_projects),
            patch.object(project_manager, "PROJECTS_DIR", legacy_projects),
            patch.object(evidence_manager, "PROJECTS_DIR", legacy_projects),
            patch.object(findings_module, "PROJECTS_DIR", legacy_projects),
        ]
        for patcher in self._patchers:
            patcher.start()

        # Gate: DataRoot aktif harus benar-benar root sementara per test.
        self.assertEqual(Path(data_paths.DATA_ROOT).resolve(), self._temp_root.resolve())
        self.assertEqual(get_projects_dir(None).resolve(), legacy_projects.resolve())
        self.assertNotEqual(
            self._temp_root.resolve(),
            Path(r"C:\tmp\test_ev").resolve(),
            "Test tidak boleh memakai DataRoot bersama C:\\tmp\\test_ev",
        )

    def tearDown(self):
        for patcher in reversed(self._patchers):
            patcher.stop()
        for d in self.temp_dirs:
            shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(self._temp_root, ignore_errors=True)
        # Kembalikan environment ke kondisi sebelum test (jangan hapus konfigurasi
        # yang sudah ada sebelum test dijalankan).
        for key, value in self._saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def _make_manager(self, ai_enabled=True, ai_provider="ollama", client_id=None):
        config = AIIntegrationConfig(
            ai_enabled=ai_enabled,
            ai_provider=ai_provider,
        )
        manager = AIIntegrationManager(config, client_id=client_id)
        return manager

    @staticmethod
    def _evidence_map(setup):
        """Bangun evidence_map dari hasil _setup_project_with_evidence."""
        return {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Evidence for " + setup["project_id"],
            }
        }

    def _manager_with_fake_provider(self, client_id=None):
        """Manager dengan provider palsu (tidak ada live AI/Ollama)."""
        manager = self._make_manager(ai_enabled=True, client_id=client_id)
        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer
        return manager, fake

    # ------------------------------------------------------------------
    # Test A: AI OFF dengan evidence VALID
    # ------------------------------------------------------------------
    def test_ai_off_with_valid_evidence_does_not_call_provider(self):
        """AI OFF: provider tidak dipanggil, deterministic explanation digunakan."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        finding = _make_finding(
            evidence_ids=(setup["evidence_id"],),
        )

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=False, ai_provider="ollama")
        manager = AIIntegrationManager(config)

        result = manager.explain_findings([finding], evidence_map)

        # Provider tidak dipanggil (AI OFF)
        self.assertFalse(result["ai_used"], "AI OFF: ai_used harus False")
        self.assertTrue(result["fallback"], "AI OFF: fallback harus True")

        # Metadata per finding
        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 1, "Harus ada metadata untuk 1 finding")
        m = metadata[0]
        self.assertEqual(m["evidence_validation_status"], "VALID",
                         "Evidence status harus VALID saat AI OFF")
        self.assertFalse(m["ai_called"], "AI OFF: ai_called harus False")
        self.assertTrue(m["fallback_used"], "AI OFF: fallback_used harus True")
        self.assertFalse(m["review_required"], "VALID: review_required mengikuti kebijakan (False default)")

        # Explanation tidak kosong
        self.assertEqual(len(result["explanations"]), 1)
        self.assertTrue(len(result["explanations"][0]) > 0,
                        "Explanation tidak boleh string kosong")
        self.assertTrue(result["requires_human_review"])

    # ------------------------------------------------------------------
    # Test B: Provider unavailable
    # ------------------------------------------------------------------
    def test_provider_unavailable_does_not_call_generate(self):
        """Provider unavailable: generate tidak dipanggil, deterministic fallback."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        finding = _make_finding(evidence_ids=(setup["evidence_id"],))

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        # Inject fake provider yang unavailable
        fake = _FakeProvider(available=False)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding], evidence_map)

        # Provider tidak pernah dipanggil
        self.assertEqual(fake.generate_call_count, 0,
                         "Provider unavailable: generate_call_count harus 0")
        self.assertTrue(result["fallback"], "Provider unavailable: fallback harus True")
        self.assertFalse(result["ai_used"], "Provider unavailable: ai_used harus False")
        self.assertIsNotNone(result["provider_unavailable"],
                             "provider_unavailable harus diisi")

        # Metadata
        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 1)
        m = metadata[0]
        self.assertEqual(m["evidence_validation_status"], "VALID")
        self.assertFalse(m["ai_called"], "Provider unavailable: ai_called harus False")
        self.assertTrue(m["fallback_used"], "Provider unavailable: fallback_used harus True")

    # ------------------------------------------------------------------
    # Test C: Provider success
    # ------------------------------------------------------------------
    def test_provider_success_uses_ai_description(self):
        """Provider berhasil: deskripsi AI digunakan, fallback_used=False, ai_called=True."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        finding = _make_finding(evidence_ids=(setup["evidence_id"],))

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(response='"Halaman gagal dimuat karena server HTTP 500."',
                             available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding], evidence_map)

        # Provider dipanggil
        self.assertEqual(fake.generate_call_count, 1,
                         "Provider success: generate_call_count harus 1")
        self.assertTrue(result["ai_used"], "Provider success: ai_used harus True")
        self.assertFalse(result["fallback"], "Provider success: fallback harus False")

        # Metadata
        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 1)
        m = metadata[0]
        self.assertEqual(m["evidence_validation_status"], "VALID")
        self.assertTrue(m["ai_called"], "Provider success: ai_called harus True")
        self.assertFalse(m["fallback_used"], "Provider success: fallback_used harus False")
        self.assertIsNone(m["error"], "Provider success: error harus None")

        # Explanation dari AI
        self.assertEqual(len(result["explanations"]), 1)
        self.assertIn("HTTP 500", result["explanations"][0],
                      "Explanation harus mengandung deskripsi AI")

    # ------------------------------------------------------------------
    # Test D: Provider exception
    # ------------------------------------------------------------------
    def test_provider_exception_uses_fallback(self):
        """Provider exception: deterministic fallback digunakan, fallback_used=True, error tercatat."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        finding = _make_finding(evidence_ids=(setup["evidence_id"],))

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=True, raise_on_generate=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding], evidence_map)

        # Provider dipanggil tapi gagal
        self.assertEqual(fake.generate_call_count, 1,
                         "Provider exception: generate_call_count harus 1")
        self.assertTrue(result["fallback"], "Provider exception: fallback harus True")
        self.assertFalse(result["ai_used"], "Provider exception: ai_used harus False")
        self.assertIsNotNone(result["ai_error"], "Provider exception: ai_error harus diisi")

        # Metadata
        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 1)
        m = metadata[0]
        self.assertEqual(m["evidence_validation_status"], "VALID")
        self.assertTrue(m["ai_called"], "Provider exception: ai_called harus True (provider dipanggil)")
        self.assertTrue(m["fallback_used"], "Provider exception: fallback_used harus True")
        self.assertIsNotNone(m["error"], "Provider exception: error harus tercatat")

    # ------------------------------------------------------------------
    # Test E: Invalid AI response
    # ------------------------------------------------------------------
    def test_invalid_ai_response_uses_fallback(self):
        """Respons provider tidak valid: deterministic fallback digunakan."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        finding = _make_finding(evidence_ids=(setup["evidence_id"],))

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        # Respons yang terlalu pendek (< 10 chars) akan dianggap invalid
        fake = _FakeProvider(response='"Hi"', available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding], evidence_map)

        self.assertEqual(fake.generate_call_count, 1,
                         "Invalid response: generate_call_count harus 1")
        self.assertTrue(result["fallback"], "Invalid response: fallback harus True")

        # Metadata harus menunjukkan fallback_used=True
        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 1)
        m = metadata[0]
        self.assertTrue(m["fallback_used"], "Invalid response: fallback_used harus True")
        self.assertEqual(m["evidence_validation_status"], "VALID",
                         "Invalid response: evidence status masih VALID (hanya respons AI yang invalid)")

    # ------------------------------------------------------------------
    # Test F: Two findings with different results
    # ------------------------------------------------------------------
    def test_two_findings_different_results_no_cross_contamination(self):
        """Dua findings: pertama exception, kedua berhasil. Metadata tidak tercampur."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        finding1 = _make_finding(
            finding_id="FND-EVG-20261216-0001",
            evidence_ids=(setup["evidence_id"],),
        )
        finding2 = _make_finding(
            finding_id="FND-EVG-20261216-0002",
            evidence_ids=(setup["evidence_id"],),
        )

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        # Finding 1 akan exception, finding 2 berhasil
        call_count = [0]

        class _SplitProvider(AIProvider):
            def __init__(self):
                self.available = True
                self.prompts = []

            def is_available(self):
                return self.available

            def generate(self, prompt, response_format=None):
                self.prompts.append(prompt)
                call_count[0] += 1
                if call_count[0] == 1:
                    raise RuntimeError("First call fails")
                return '"Deskripsi finding kedua sukses."'

        fake = _SplitProvider()
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding1, finding2], evidence_map)

        self.assertEqual(call_count[0], 2, "Provider dipanggil 2 kali (satu per finding)")
        self.assertTrue(result["fallback"], "Test F: aggregate fallback harus True")
        self.assertTrue(result["ai_used"], "Test F: ai_used harus True (salah satu sukses)")

        # Metadata per finding
        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 2)

        m1 = metadata[0]
        self.assertEqual(m1["finding_id"], "FND-EVG-20261216-0001")
        self.assertEqual(m1["evidence_validation_status"], "VALID")
        self.assertTrue(m1["ai_called"], "Finding 1: ai_called harus True")
        self.assertTrue(m1["fallback_used"], "Finding 1: fallback_used harus True (exception)")

        m2 = metadata[1]
        self.assertEqual(m2["finding_id"], "FND-EVG-20261216-0002")
        self.assertEqual(m2["evidence_validation_status"], "VALID")
        self.assertTrue(m2["ai_called"], "Finding 2: ai_called harus True")
        self.assertFalse(m2["fallback_used"], "Finding 2: fallback_used harus False (sukses)")

        # Explanations urutan preserved
        self.assertEqual(len(result["explanations"]), 2)
        # Finding 1: provider exception, fallback digunakan
        self.assertIn("https://example.test/", result["explanations"][0])
        self.assertIn("HTTP 500", result["explanations"][0])
        # Finding 2: AI berhasil
        self.assertIn("sukses", result["explanations"][1])

    # ------------------------------------------------------------------
    # Test G: PARTIAL, INVALID, NOT_PROVIDED - provider tidak dipanggil
    # ------------------------------------------------------------------
    def test_partial_invalid_not_provided_no_provider_call(self):
        """PARTIAL/INVALID/NOT_PROVIDED: provider tidak dipanggil, fallback, review_required=True."""
        setup_valid = _setup_project_with_evidence()
        self.temp_dirs.append(setup_valid["temp_dir"])

        setup_missing = _setup_project_with_missing_evidence()
        self.temp_dirs.append(setup_missing["temp_dir"])

        # Finding dengan PARTIAL evidence (salah satu valid, salah satu missing)
        finding_partial = _make_finding(
            finding_id="FND-EVG-20261216-0010",
            evidence_ids=(setup_valid["evidence_id"], setup_missing["evidence_id"]),
        )

        # Finding dengan INVALID evidence (tidak terdaftar)
        finding_invalid = _make_finding(
            finding_id="FND-EVG-20261216-0011",
            evidence_ids=("EV-NONEXISTENT-ID",),
        )

        # Finding dengan NOT_PROVIDED (tanpa evidence)
        finding_not_provided = _make_finding(
            finding_id="FND-EVG-20261216-0012",
            evidence_ids=(),
        )

        evidence_map = {
            setup_valid["evidence_id"]: {
                "file_path": setup_valid["file_path"],
                "sha256": setup_valid["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        # Inject provider yang akan mencatat pemanggilan
        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings(
            [finding_partial, finding_invalid, finding_not_provided],
            evidence_map,
        )

        # Provider TIDAK boleh dipanggil untuk PARTIAL, INVALID, NOT_PROVIDED
        self.assertEqual(fake.generate_call_count, 0,
                         "PARTIAL/INVALID/NOT_PROVIDED: provider tidak boleh dipanggil")
        self.assertTrue(result["fallback"], "Test G: aggregate fallback harus True")
        self.assertFalse(result["ai_used"], "Test G: ai_used harus False")

        # Metadata
        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 3)

        m_partial = metadata[0]
        self.assertEqual(m_partial["evidence_validation_status"], "PARTIAL")
        self.assertFalse(m_partial["ai_called"], "PARTIAL: ai_called harus False")
        self.assertTrue(m_partial["fallback_used"], "PARTIAL: fallback_used harus True")
        self.assertTrue(m_partial["review_required"], "PARTIAL: review_required harus True")

        m_invalid = metadata[1]
        self.assertEqual(m_invalid["evidence_validation_status"], "INVALID")
        self.assertFalse(m_invalid["ai_called"], "INVALID: ai_called harus False")
        self.assertTrue(m_invalid["fallback_used"], "INVALID: fallback_used harus True")
        self.assertTrue(m_invalid["review_required"], "INVALID: review_required harus True")

        m_noprov = metadata[2]
        self.assertEqual(m_noprov["evidence_validation_status"], "NOT_PROVIDED")
        self.assertFalse(m_noprov["ai_called"], "NOT_PROVIDED: ai_called harus False")
        self.assertTrue(m_noprov["fallback_used"], "NOT_PROVIDED: fallback_used harus True")
        self.assertTrue(m_noprov["review_required"], "NOT_PROVIDED: review_required harus True")

    # ------------------------------------------------------------------
    # Test H: Evidence VALID - hanya evidence terverifikasi yang dikirim ke AI
    # ------------------------------------------------------------------
    def test_valid_evidence_only_sent_to_ai(self):
        """Evidence VALID: hanya evidence yang lolos verify_evidence yang dikirim ke AI."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        finding = _make_finding(evidence_ids=(setup["evidence_id"],))

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            },
            # Evidence invalid juga ada di map tapi tidak boleh digunakan
            "EV-FAKE": {
                "file_path": "/nonexistent/path.png",
                "sha256": "fake_hash",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding], evidence_map)

        # Provider dipanggil dengan evidence_map yang difilter (hanya EV-001)
        self.assertEqual(fake.generate_call_count, 1,
                         "Valid evidence: generate_call_count harus 1")
        self.assertTrue(result["ai_used"], "Valid evidence: ai_used harus True")
        self.assertFalse(result["fallback"], "Valid evidence: fallback harus False")

        # Periksa prompt yang dikirim ke provider - tidak boleh mengandung EV-FAKE
        prompts = fake.prompts
        self.assertEqual(len(prompts), 1)
        prompt = prompts[0]
        self.assertNotIn("EV-FAKE", prompt,
                         "Prompt tidak boleh mengandung evidence ID yang tidak valid")
        self.assertNotIn("/nonexistent/path.png", prompt,
                         "Prompt tidak boleh mengandung path evidence yang tidak valid")

    # ------------------------------------------------------------------
    # Test I: Evidence map None dan kosong
    # ------------------------------------------------------------------
    def test_evidence_map_none_is_validated(self):
        """evidence_map=None: validasi tetap berjalan, evidence dianggap INVALID."""
        finding = _make_finding(evidence_ids=("EV-001",))

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding], None)

        # evidence_map=None: evidence dianggap tidak terdaftar
        self.assertEqual(fake.generate_call_count, 0,
                         "evidence_map=None: provider tidak boleh dipanggil")
        self.assertTrue(result["fallback"], "evidence_map=None: fallback harus True")

        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 1)
        m = metadata[0]
        self.assertEqual(m["evidence_validation_status"], "INVALID",
                         "evidence_map=None: status harus INVALID")
        self.assertTrue(m["review_required"], "evidence_map=None: review_required harus True")

    def test_evidence_map_empty_is_validated(self):
        """evidence_map={}: validasi tetap berjalan, evidence dianggap INVALID."""
        finding = _make_finding(evidence_ids=("EV-001",))

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding], {})

        self.assertEqual(fake.generate_call_count, 0,
                         "evidence_map={}: provider tidak boleh dipanggil")
        self.assertTrue(result["fallback"], "evidence_map={}: fallback harus True")

        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 1)
        m = metadata[0]
        self.assertEqual(m["evidence_validation_status"], "INVALID",
                         "evidence_map={}: status harus INVALID")

    # ------------------------------------------------------------------
    # Test J: Missing evidence file dan SHA-256 mismatch
    # ------------------------------------------------------------------
    def test_missing_evidence_file(self):
        """File evidence hilang: verify_evidence mengembalikan False, status INVALID."""
        setup = _setup_project_with_missing_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        finding = _make_finding(evidence_ids=(setup["evidence_id"],))

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding], {})

        self.assertEqual(fake.generate_call_count, 0,
                         "Missing file: provider tidak boleh dipanggil")
        self.assertTrue(result["fallback"], "Missing file: fallback harus True")

        metadata = result.get("evidence_validation_metadata", [])
        m = metadata[0]
        self.assertEqual(m["evidence_validation_status"], "INVALID",
                         "Missing file: status harus INVALID")
        self.assertTrue(m["review_required"], "Missing file: review_required harus True")

    def test_sha256_mismatch(self):
        """SHA-256 mismatch: verify_evidence mengembalikan False, status INVALID."""
        setup = _setup_project_with_hash_mismatch()
        self.temp_dirs.append(setup["temp_dir"])

        finding = _make_finding(evidence_ids=(setup["evidence_id"],))

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding], {})

        self.assertEqual(fake.generate_call_count, 0,
                         "SHA-256 mismatch: provider tidak boleh dipanggil")
        self.assertTrue(result["fallback"], "SHA-256 mismatch: fallback harus True")

        metadata = result.get("evidence_validation_metadata", [])
        m = metadata[0]
        self.assertEqual(m["evidence_validation_status"], "INVALID",
                         "SHA-256 mismatch: status harus INVALID")

    # ------------------------------------------------------------------
    # Test K: Aggregate fallback
    # ------------------------------------------------------------------
    def test_aggregate_fallback_when_any_finding_uses_fallback(self):
        """Aggregate fallback: True jika minimal satu finding menggunakan fallback."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        finding_valid = _make_finding(
            finding_id="FND-EVG-20261216-0001",
            evidence_ids=(setup["evidence_id"],),
        )
        finding_invalid = _make_finding(
            finding_id="FND-EVG-20261216-0002",
            evidence_ids=("EV-NONEXISTENT",),
        )

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding_valid, finding_invalid], evidence_map)

        self.assertTrue(result["fallback"], "Aggregate fallback harus True")
        self.assertTrue(result["ai_used"], "Aggregate ai_used harus True (salah satu sukses)")

    # ------------------------------------------------------------------
    # Test L: Urutan dan jumlah output
    # ------------------------------------------------------------------
    def test_output_order_and_count_match_input(self):
        """Urutan dan jumlah explanations sama dengan input findings."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        findings = [
            _make_finding(finding_id="FND-EVG-20261216-0001", evidence_ids=()),
            _make_finding(finding_id="FND-EVG-20261216-0002", evidence_ids=(setup["evidence_id"],)),
            _make_finding(finding_id="FND-EVG-20261216-0003", evidence_ids=()),
        ]

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings(findings, evidence_map)

        self.assertEqual(len(result["explanations"]), 3,
                         "Jumlah explanations harus sama dengan jumlah findings")
        self.assertEqual(len(result.get("evidence_validation_metadata", [])), 3,
                         "Jumlah metadata harus sama dengan jumlah findings")

        # Urutan preserved
        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(metadata[0]["finding_id"], "FND-EVG-20261216-0001")
        self.assertEqual(metadata[1]["finding_id"], "FND-EVG-20261216-0002")
        self.assertEqual(metadata[2]["finding_id"], "FND-EVG-20261216-0003")

    # ------------------------------------------------------------------
    # Test M: Backward compatibility
    # ------------------------------------------------------------------
    def test_backward_compatibility_old_fields_present(self):
        """Pemanggil lama: semua field lama masih ada dalam output."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        finding = _make_finding(evidence_ids=(setup["evidence_id"],))

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=False, ai_provider="ollama")
        manager = AIIntegrationManager(config)

        result = manager.explain_findings([finding], evidence_map)

        # Semua field lama harus ada
        self.assertIn("explanations", result)
        self.assertIn("ai_used", result)
        self.assertIn("fallback", result)
        self.assertIn("ai_error", result)
        self.assertIn("provider_unavailable", result)
        self.assertIn("requires_human_review", result)

        # Field baru opsional
        self.assertIn("evidence_validation_metadata", result)

    # ------------------------------------------------------------------
    # Test N: Project/client mismatch
    # ------------------------------------------------------------------
    def test_project_mismatch_rejected(self):
        """Project mismatch: evidence dari project berbeda ditolak."""
        setup_a = _setup_project_with_evidence(project_id="PROJECT-A")
        self.temp_dirs.append(setup_a["temp_dir"])

        setup_b = _setup_project_with_evidence(project_id="PROJECT-B")
        self.temp_dirs.append(setup_b["temp_dir"])

        # Finding di project A, tapi evidence dari project B
        finding = _make_finding(
            finding_id="FND-EVG-20261216-0020",
            project_id="PROJECT-A",
            evidence_ids=(setup_b["evidence_id"],),
        )

        evidence_map = {
            setup_b["evidence_id"]: {
                "file_path": setup_b["file_path"],
                "sha256": setup_b["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Screenshot project B",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding], evidence_map)

        # Evidence dari project berbeda: verify_evidence dengan project_id finding
        # akan mencari di project A, tidak menemukan evidence dari project B
        self.assertEqual(fake.generate_call_count, 0,
                         "Project mismatch: provider tidak boleh dipanggil")
        self.assertTrue(result["fallback"], "Project mismatch: fallback harus True")

        metadata = result.get("evidence_validation_metadata", [])
        m = metadata[0]
        self.assertEqual(m["evidence_validation_status"], "INVALID",
                         "Project mismatch: status harus INVALID")

    # ------------------------------------------------------------------
    # Test: Duplicate finding_id
    # ------------------------------------------------------------------
    def test_duplicate_finding_id_metadata_independent(self):
        """Dua finding dengan ID sama memiliki metadata validasi independen (per posisi)."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        finding1 = _make_finding(
            finding_id="FND-EVG-20261216-0051",
            evidence_ids=(setup["evidence_id"],),
        )
        finding2 = _make_finding(
            finding_id="FND-EVG-20261216-0051",  # Same ID - shares validation result
            evidence_ids=(),
        )

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings([finding1, finding2], evidence_map)

        # Setiap finding harus memiliki entri metadata (meskipun ID sama)
        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 2)

        # Setiap finding memiliki validasi terpisah meskipun ID sama
        m1 = metadata[0]
        m2 = metadata[1]
        self.assertEqual(m1["finding_id"], m2["finding_id"])
        self.assertEqual(m1["evidence_validation_status"], "VALID")
        self.assertEqual(m2["evidence_validation_status"], "NOT_PROVIDED")
        self.assertTrue(m1["ai_called"])
        self.assertFalse(m2["ai_called"])

        # Jumlah explanations harus sama dengan jumlah input
        self.assertEqual(len(result["explanations"]), 2)

    # ------------------------------------------------------------------
    # Test: Empty findings
    # ------------------------------------------------------------------
    def test_empty_findings(self):
        """Daftar findings kosong harus mengembalikan output kosong tanpa error."""
        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        result = manager.explain_findings([], {})

        self.assertEqual(result["explanations"], [])
        self.assertEqual(result["evidence_validation_metadata"], [])
        self.assertTrue(result["requires_human_review"])
        self.assertFalse(result["fallback"])
        self.assertFalse(result["ai_used"])

    # ------------------------------------------------------------------
    # Test: AI OFF dengan beberapa finding
    # ------------------------------------------------------------------
    def test_ai_off_multiple_findings(self):
        """AI OFF dengan beberapa finding: semua menggunakan deterministic fallback."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        findings = [
            _make_finding(finding_id="FND-EVG-20261216-0052",
                          evidence_ids=(setup["evidence_id"],)),
            _make_finding(finding_id="FND-EVG-20261216-0053",
                          evidence_ids=()),
        ]

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=False, ai_provider="ollama")
        manager = AIIntegrationManager(config)

        result = manager.explain_findings(findings, evidence_map)

        self.assertEqual(len(result["explanations"]), 2)
        self.assertFalse(result["ai_used"])
        self.assertTrue(result["fallback"])
        self.assertTrue(result["requires_human_review"])

        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 2)

        m1 = metadata[0]
        self.assertEqual(m1["evidence_validation_status"], "VALID")
        self.assertFalse(m1["ai_called"])
        self.assertTrue(m1["fallback_used"])

        m2 = metadata[1]
        self.assertEqual(m2["evidence_validation_status"], "NOT_PROVIDED")
        self.assertFalse(m2["ai_called"])
        self.assertTrue(m2["fallback_used"])

    # ------------------------------------------------------------------
    # Test: Provider unavailable dengan beberapa finding
    # ------------------------------------------------------------------
    def test_provider_unavailable_multiple_findings(self):
        """Provider unavailable dengan beberapa finding: semua fallback."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        findings = [
            _make_finding(finding_id="FND-EVG-20261216-0054",
                          evidence_ids=(setup["evidence_id"],)),
            _make_finding(finding_id="FND-EVG-20261216-0055",
                          evidence_ids=()),
        ]

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=False)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        manager._finding_explainer = explainer

        result = manager.explain_findings(findings, evidence_map)

        self.assertEqual(len(result["explanations"]), 2)
        self.assertFalse(result["ai_used"])
        self.assertTrue(result["fallback"])
        self.assertIsNotNone(result["provider_unavailable"])

        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 2)

        for m in metadata:
            self.assertFalse(m["ai_called"])
            self.assertTrue(m["fallback_used"])
            self.assertEqual(m["ai_execution_status"], "NOT_CALLED")

    # ------------------------------------------------------------------
    # Test: requires_human_review dan review_required tidak bertentangan
    # ------------------------------------------------------------------
    def test_review_required_consistency(self):
        """requires_human_review selalu True di tingkat output,
        sedangkan review_required per finding mengikuti kebijakan."""
        setup = _setup_project_with_evidence()
        self.temp_dirs.append(setup["temp_dir"])

        findings = [
            _make_finding(finding_id="FND-EVG-20261216-0056",
                          evidence_ids=(setup["evidence_id"],)),
            _make_finding(finding_id="FND-EVG-20261216-0057",
                          evidence_ids=()),
        ]

        evidence_map = {
            setup["evidence_id"]: {
                "file_path": setup["file_path"],
                "sha256": setup["evidence_hash"],
                "page_url": "https://example.test/",
                "title": "Valid screenshot",
            }
        }

        config = AIIntegrationConfig(ai_enabled=True, ai_provider="ollama")
        manager = self._make_manager(ai_enabled=True)

        fake = _FakeProvider(available=True)
        from modules.ai_finding_explainer import AIFindingExplainer
        explainer = AIFindingExplainer(AIIntegrationConfig().finding_explanation)
        explainer._provider = fake
        explainer.config.enabled = True
        manager._finding_explainer = explainer

        result = manager.explain_findings(findings, evidence_map)

        # requires_human_review selalu True di tingkat output
        self.assertTrue(result["requires_human_review"])

        # review_required per finding mengikuti kebijakan
        metadata = result.get("evidence_validation_metadata", [])
        self.assertEqual(len(metadata), 2)

        m1 = metadata[0]  # VALID finding
        self.assertEqual(m1["evidence_validation_status"], "VALID")
        self.assertFalse(m1["review_required"],
                         "VALID: review_required mengikuti kebijakan (False)")

        m2 = metadata[1]  # NOT_PROVIDED finding
        self.assertEqual(m2["evidence_validation_status"], "NOT_PROVIDED")
        self.assertTrue(m2["review_required"],
                         "NOT_PROVIDED: review_required harus True")

    # ------------------------------------------------------------------
    # Test: Client isolation
    # ------------------------------------------------------------------
    def test_client_isolation_same_client(self):
        """Client A memvalidasi evidence A; client B memvalidasi evidence B."""
        # C: DataRoot aktif adalah temporary root per test, bukan DataRoot bersama.
        self.assertEqual(
            Path(data_paths.DATA_ROOT).resolve(), self._temp_root.resolve()
        )
        self.assertNotEqual(
            self._temp_root.resolve(),
            Path(r"C:\tmp\test_ev").resolve(),
            "Test tidak boleh memakai DataRoot bersama",
        )

        setup_a = _setup_project_with_evidence(project_id="SHARED-PROJ", client_id="client-A")
        self.temp_dirs.append(setup_a["temp_dir"])
        setup_b = _setup_project_with_evidence(project_id="SHARED-PROJ", client_id="client-B")
        self.temp_dirs.append(setup_b["temp_dir"])

        # C: file evidence dan index benar-benar berada di temporary root aktif.
        for setup in (setup_a, setup_b):
            evidence_path = Path(setup["file_path"]).resolve()
            evidence_path.relative_to(self._temp_root.resolve())
            self.assertTrue(evidence_path.is_file())
            index_path = Path(setup["project_dir"]) / "evidence" / "evidence_index.json"
            self.assertTrue(index_path.is_file())
            index_path.resolve().relative_to(self._temp_root.resolve())

        # D1/D2: resolver asli memvalidasi evidence pada namespace yang sama.
        self.assertTrue(
            verify_evidence("SHARED-PROJ", setup_a["evidence_id"], client_id="client-A")
        )
        self.assertTrue(
            verify_evidence("SHARED-PROJ", setup_b["evidence_id"], client_id="client-B")
        )

        # D1: manager client-A meneruskan konteksnya ke resolver.
        manager_a, _ = self._manager_with_fake_provider(client_id="client-A")
        finding_a = _make_finding(
            finding_id="FND-EVG-20261216-0070",
            project_id="SHARED-PROJ",
            evidence_ids=(setup_a["evidence_id"],),
        )
        m_a = manager_a.explain_findings(
            [finding_a], self._evidence_map(setup_a)
        )["evidence_validation_metadata"][0]
        self.assertEqual(m_a["evidence_validation_status"], "VALID")
        self.assertTrue(m_a["ai_called"])

        # D2: manager client-B meneruskan konteksnya ke resolver.
        manager_b, _ = self._manager_with_fake_provider(client_id="client-B")
        finding_b = _make_finding(
            finding_id="FND-EVG-20261216-0071",
            project_id="SHARED-PROJ",
            evidence_ids=(setup_b["evidence_id"],),
        )
        m_b = manager_b.explain_findings(
            [finding_b], self._evidence_map(setup_b)
        )["evidence_validation_metadata"][0]
        self.assertEqual(m_b["evidence_validation_status"], "VALID")
        self.assertTrue(m_b["ai_called"])

    def test_client_isolation_cross_client_rejected(self):
        """Client A tidak dapat memvalidasi evidence B, dan sebaliknya."""
        setup_a = _setup_project_with_evidence(project_id="SHARED-PROJ", client_id="client-A")
        self.temp_dirs.append(setup_a["temp_dir"])
        setup_b = _setup_project_with_evidence(project_id="SHARED-PROJ", client_id="client-B")
        self.temp_dirs.append(setup_b["temp_dir"])

        # D3/D4: resolver asli menolak evidence lintas klien (project sama).
        with self.assertRaises(KeyError):
            verify_evidence("SHARED-PROJ", setup_b["evidence_id"], client_id="client-A")
        with self.assertRaises(KeyError):
            verify_evidence("SHARED-PROJ", setup_a["evidence_id"], client_id="client-B")

        # D3: manager client-A tidak dapat memvalidasi evidence client B.
        manager_a, _ = self._manager_with_fake_provider(client_id="client-A")
        finding_b = _make_finding(
            finding_id="FND-EVG-20261216-0072",
            project_id="SHARED-PROJ",
            evidence_ids=(setup_b["evidence_id"],),
        )
        m_b = manager_a.explain_findings(
            [finding_b], self._evidence_map(setup_b)
        )["evidence_validation_metadata"][0]
        self.assertEqual(m_b["evidence_validation_status"], "INVALID")
        self.assertFalse(m_b["ai_called"])
        self.assertTrue(m_b["fallback_used"])

        # D4: manager client-B tidak dapat memvalidasi evidence client A.
        manager_b, _ = self._manager_with_fake_provider(client_id="client-B")
        finding_a = _make_finding(
            finding_id="FND-EVG-20261216-0073",
            project_id="SHARED-PROJ",
            evidence_ids=(setup_a["evidence_id"],),
        )
        m_a = manager_b.explain_findings(
            [finding_a], self._evidence_map(setup_a)
        )["evidence_validation_metadata"][0]
        self.assertEqual(m_a["evidence_validation_status"], "INVALID")
        self.assertFalse(m_a["ai_called"])

        # D8: client_id per-panggilan diteruskan sampai ke resolver.
        manager_none, _ = self._manager_with_fake_provider(client_id=None)
        ok = manager_none.explain_findings(
            [finding_b], self._evidence_map(setup_b), client_id="client-B"
        )["evidence_validation_metadata"][0]
        self.assertEqual(ok["evidence_validation_status"], "VALID")
        wrong = manager_none.explain_findings(
            [finding_a], self._evidence_map(setup_a), client_id="client-B"
        )["evidence_validation_metadata"][0]
        self.assertEqual(wrong["evidence_validation_status"], "INVALID")

    def test_client_id_none_legacy_namespace(self):
        """client_id=None hanya legacy; legacy tidak dapat membaca evidence client."""
        setup_legacy = _setup_project_with_evidence(project_id="LEGACY-PROJ", client_id=None)
        self.temp_dirs.append(setup_legacy["temp_dir"])
        setup_a = _setup_project_with_evidence(project_id="SHARED-PROJ", client_id="client-A")
        self.temp_dirs.append(setup_a["temp_dir"])
        setup_b = _setup_project_with_evidence(project_id="SHARED-PROJ", client_id="client-B")
        self.temp_dirs.append(setup_b["temp_dir"])

        # D5: client_id=None memakai legacy single-tenant namespace.
        self.assertTrue(
            verify_evidence("LEGACY-PROJ", setup_legacy["evidence_id"], client_id=None)
        )
        manager_legacy, _ = self._manager_with_fake_provider(client_id=None)
        finding_legacy = _make_finding(
            finding_id="FND-EVG-20261216-0074",
            project_id="LEGACY-PROJ",
            evidence_ids=(setup_legacy["evidence_id"],),
        )
        m_legacy = manager_legacy.explain_findings(
            [finding_legacy], self._evidence_map(setup_legacy)
        )["evidence_validation_metadata"][0]
        self.assertEqual(m_legacy["evidence_validation_status"], "VALID")

        # D6: legacy tidak dapat membaca project/evidence client A/B.
        for setup in (setup_a, setup_b):
            with self.assertRaises((KeyError, FileNotFoundError)):
                verify_evidence("SHARED-PROJ", setup["evidence_id"], client_id=None)

        finding_client_proj = _make_finding(
            finding_id="FND-EVG-20261216-0075",
            project_id="SHARED-PROJ",
            evidence_ids=(setup_a["evidence_id"],),
        )
        m_client = manager_legacy.explain_findings(
            [finding_client_proj], self._evidence_map(setup_a)
        )["evidence_validation_metadata"][0]
        self.assertEqual(m_client["evidence_validation_status"], "INVALID")
        self.assertFalse(m_client["ai_called"])

    def test_project_none_fails_safely(self):
        """project_id=None gagal secara aman (tidak fallback ke DEFAULT)."""
        setup = _setup_project_with_evidence(project_id="VALID-PROJ")
        self.temp_dirs.append(setup["temp_dir"])

        # D7: resolver asli fail-closed untuk project context yang hilang.
        with self.assertRaises(ValueError):
            verify_evidence(None, setup["evidence_id"], None)

    def test_project_not_found_fails_safely(self):
        """Project tidak dikenal gagal secara aman."""
        setup = _setup_project_with_evidence(project_id="VALID-PROJ")
        self.temp_dirs.append(setup["temp_dir"])

        manager, _ = self._manager_with_fake_provider(client_id=None)
        finding = _make_finding(
            finding_id="FND-EVG-20261216-0076",
            project_id="NONEXISTENT-PROJ",
            evidence_ids=(setup["evidence_id"],),
        )
        m = manager.explain_findings(
            [finding], self._evidence_map(setup)
        )["evidence_validation_metadata"][0]
        self.assertEqual(m["evidence_validation_status"], "INVALID")
        self.assertFalse(m["ai_called"])
        self.assertTrue(m["fallback_used"])


if __name__ == "__main__":
    unittest.main()