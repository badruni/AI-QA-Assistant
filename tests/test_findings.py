import os
import tempfile
import threading
import unittest
from pathlib import Path

# Ensure data root before importing core modules.
_TMP_DATA_ROOT = Path(tempfile.mkdtemp(prefix="ai_qa_findings_test_"))
_TMP_DATA_ROOT.mkdir(parents=True, exist_ok=True)
(_TMP_DATA_ROOT / "projects").mkdir(parents=True, exist_ok=True)
_UNDER_RUNNER = os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") == "1"
_ORIGINAL_AI_QA_DATA_DIR = os.environ.get("AI_QA_DATA_DIR")
if not _UNDER_RUNNER:
    os.environ["AI_QA_DATA_DIR"] = str(_TMP_DATA_ROOT)

import atexit


def _restore_ai_qa_data_dir():
    if _UNDER_RUNNER:
        return
    if _ORIGINAL_AI_QA_DATA_DIR is None:
        os.environ.pop("AI_QA_DATA_DIR", None)
    else:
        os.environ["AI_QA_DATA_DIR"] = _ORIGINAL_AI_QA_DATA_DIR


atexit.register(_restore_ai_qa_data_dir)

from core.findings import (
    Finding,
    FindingCategory,
    FindingConfidence,
    FindingSeverity,
    FindingStatus,
    FindingSource,
    FindingReproducibility,
    FindingStore,
    compute_fingerprint,
    normalize_url_for_fingerprint,
    create_finding,
    deduplicate_finding,
)


class TestFindingModelValidation(unittest.TestCase):
    def _base(self, **overrides):
        data = dict(
            finding_id="FND-P1-20261130-0001",
            project_id="P1",
            category=FindingCategory.BROKEN_IMAGE,
            title="Broken image",
            description="desc",
            severity=FindingSeverity.MEDIUM,
            confidence=FindingConfidence.HIGH,
            status=FindingStatus.CONFIRMED,
            source=FindingSource.FRONTEND_SCANNER,
            url="https://example.com/img.png",
            evidence_ids=("EV-1",),
            reproducibility=FindingReproducibility.DETERMINISTIC,
            first_seen_at="2026-11-30T00:00:00+00:00",
            last_seen_at="2026-11-30T00:00:00+00:00",
            occurrence_count=1,
            fingerprint="a" * 64,
        )
        data.update(overrides)
        return data

    def test_valid_finding(self):
        f = Finding(**self._base())
        self.assertEqual(f.status, FindingStatus.CONFIRMED)

    def test_missing_required_field(self):
        with self.assertRaises(ValueError):
            Finding(**{k: v for k, v in self._base().items() if k != "fingerprint"})

    def test_invalid_severity(self):
        with self.assertRaises(ValueError):
            Finding(**self._base(severity="urgent"))

    def test_invalid_confidence(self):
        with self.assertRaises(ValueError):
            Finding(**self._base(confidence="maybe"))

    def test_invalid_status(self):
        with self.assertRaises(ValueError):
            Finding(**self._base(status="resolved"))

    def test_invalid_category(self):
        with self.assertRaises(ValueError):
            Finding(**self._base(category="foo"))

    def test_invalid_project_id(self):
        with self.assertRaises(ValueError):
            Finding(**self._base(project_id="bad id!"))

    def test_invalid_finding_id_format(self):
        with self.assertRaises(ValueError):
            Finding(**self._base(finding_id="NOT-AN-ID"))

    def test_invalid_occurrence_count(self):
        with self.assertRaises(ValueError):
            Finding(**self._base(occurrence_count=0))

    def test_evidence_ids_validated(self):
        with self.assertRaises(ValueError):
            Finding(**self._base(evidence_ids=(" ",)))

    def test_url_sanitized(self):
        f = Finding(**self._base(url="https://example.com/path?token=secret"))
        self.assertNotIn("secret", f.url)


class TestFingerprint(unittest.TestCase):
    def test_same_input_same_fingerprint(self):
        a = compute_fingerprint(FindingCategory.BROKEN_IMAGE, "https://example.com/a.png", "missing")
        b = compute_fingerprint(FindingCategory.BROKEN_IMAGE, "https://example.com/a.png", "missing")
        self.assertEqual(a, b)

    def test_different_url_different_fingerprint(self):
        a = compute_fingerprint(FindingCategory.BROKEN_IMAGE, "https://example.com/a.png", "missing")
        b = compute_fingerprint(FindingCategory.BROKEN_IMAGE, "https://example.com/b.png", "missing")
        self.assertNotEqual(a, b)

    def test_different_issue_same_url_different_fingerprint(self):
        a = compute_fingerprint(FindingCategory.BROKEN_IMAGE, "https://example.com/a.png", "missing")
        b = compute_fingerprint(FindingCategory.BROKEN_IMAGE, "https://example.com/a.png", "corrupt")
        self.assertNotEqual(a, b)

    def test_url_normalization_consistent(self):
        a = normalize_url_for_fingerprint("https://Example.com:443/a/")
        b = normalize_url_for_fingerprint("https://example.com/a")
        self.assertEqual(a, b)

    def test_query_retained(self):
        a = normalize_url_for_fingerprint("https://example.com/a?x=1")
        b = normalize_url_for_fingerprint("https://example.com/a?x=2")
        self.assertNotEqual(a, b)

    def test_fragment_dropped(self):
        a = normalize_url_for_fingerprint("https://example.com/a#frag")
        b = normalize_url_for_fingerprint("https://example.com/a")
        self.assertEqual(a, b)


class TestFindingID(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project_dir = Path(self.tmp.name) / "P1"
        self.project_dir.mkdir()
        self.store = FindingStore(self.project_dir, "P1")

    def tearDown(self):
        self.tmp.cleanup()

    def test_first_sequence(self):
        fid = self.store.next_id()
        self.assertRegex(fid, r"^FND-P1-\d{8}-0001$")

    def test_next_sequence(self):
        self.store.next_id()
        fid2 = self.store.next_id()
        self.assertRegex(fid2, r"^FND-P1-\d{8}-0002$")

    def test_persistence_after_restart(self):
        self.store.next_id()
        store2 = FindingStore(self.project_dir, "P1")
        fid = store2.next_id()
        self.assertRegex(fid, r"^FND-P1-\d{8}-0002$")

    def test_project_isolation(self):
        store2 = FindingStore(Path(self.tmp.name) / "P2", "P2")
        (Path(self.tmp.name) / "P2").mkdir(exist_ok=True)
        store2b = FindingStore(Path(self.tmp.name) / "P2", "P2")
        f1 = self.store.next_id()
        f2 = store2b.next_id()
        self.assertNotEqual(f1, f2)
        self.assertIn("P1", f1)
        self.assertIn("P2", f2)

    def test_concurrent_id_generation(self):
        results = []
        lock = threading.Lock()

        def worker():
            s = FindingStore(self.project_dir, "P1")
            fid = s.next_id()
            with lock:
                results.append(fid)

        threads = [threading.Thread(target=worker) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(results), 10)
        self.assertEqual(len(set(results)), 10)

    def test_corrupted_sequence_raises(self):
        seq_path = self.project_dir / "findings" / "sequence.json"
        seq_path.parent.mkdir(parents=True, exist_ok=True)
        seq_path.write_text("{bad json", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.store.next_id()


class TestDeduplication(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.projects = Path(self.tmp.name)
        self.project_dir = self.projects / "D1"
        self.project_dir.mkdir()
        create_project = None
        self.store = FindingStore(self.project_dir, "D1")

    def tearDown(self):
        self.tmp.cleanup()

    def test_dedup_basic(self):
        # Use store directly with temp project dir by monkeypatching projects root
        import core.findings as cf
        # create a projects root containing D1
        root = Path(self.tmp.name) / "root"
        root.mkdir()
        (root / "D1").mkdir()
        # create project config not required for store; create_finding requires dir exists only
        (root / "D1" / "findings").mkdir(exist_ok=True)
        f1 = create_finding(
            project_id="D1",
            category=FindingCategory.BROKEN_IMAGE,
            title="Broken image",
            description="desc",
            severity=FindingSeverity.MEDIUM,
            confidence=FindingConfidence.HIGH,
            status=FindingStatus.CONFIRMED,
            source=FindingSource.FRONTEND_SCANNER,
            url="https://example.com/x.png",
            evidence_ids=("EV-1",),
            issue_key="missing",
            projects_dir=root,
        )
        f2 = create_finding(
            project_id="D1",
            category=FindingCategory.BROKEN_IMAGE,
            title="Broken image",
            description="desc",
            severity=FindingSeverity.MEDIUM,
            confidence=FindingConfidence.HIGH,
            status=FindingStatus.CONFIRMED,
            source=FindingSource.FRONTEND_SCANNER,
            url="https://example.com/x.png",
            evidence_ids=("EV-2",),
            issue_key="missing",
            projects_dir=root,
        )
        self.assertEqual(f1.finding_id, f2.finding_id)
        self.assertEqual(f2.occurrence_count, 2)
        self.assertEqual(sorted(f2.evidence_ids), ["EV-1", "EV-2"])

    def test_different_finding_not_merged(self):
        root = Path(self.tmp.name) / "root2"
        root.mkdir()
        (root / "D2").mkdir()
        a = create_finding(
            project_id="D2",
            category=FindingCategory.BROKEN_IMAGE,
            title="A",
            description="d",
            severity=FindingSeverity.MEDIUM,
            confidence=FindingConfidence.HIGH,
            status=FindingStatus.CONFIRMED,
            source=FindingSource.FRONTEND_SCANNER,
            url="https://example.com/a.png",
            issue_key="missing",
            projects_dir=root,
        )
        b = create_finding(
            project_id="D2",
            category=FindingCategory.BROKEN_IMAGE,
            title="B",
            description="d",
            severity=FindingSeverity.MEDIUM,
            confidence=FindingConfidence.HIGH,
            status=FindingStatus.CONFIRMED,
            source=FindingSource.FRONTEND_SCANNER,
            url="https://example.com/b.png",
            issue_key="missing",
            projects_dir=root,
        )
        self.assertNotEqual(a.finding_id, b.finding_id)

    def test_project_isolation_dedup(self):
        root = Path(self.tmp.name) / "root3"
        root.mkdir()
        (root / "PA").mkdir()
        (root / "PB").mkdir()
        a = create_finding(
            project_id="PA",
            category=FindingCategory.BROKEN_IMAGE,
            title="A",
            description="d",
            severity=FindingSeverity.MEDIUM,
            confidence=FindingConfidence.HIGH,
            status=FindingStatus.CONFIRMED,
            source=FindingSource.FRONTEND_SCANNER,
            url="https://example.com/x.png",
            issue_key="missing",
            projects_dir=root,
        )
        b = create_finding(
            project_id="PB",
            category=FindingCategory.BROKEN_IMAGE,
            title="A",
            description="d",
            severity=FindingSeverity.MEDIUM,
            confidence=FindingConfidence.HIGH,
            status=FindingStatus.CONFIRMED,
            source=FindingSource.FRONTEND_SCANNER,
            url="https://example.com/x.png",
            issue_key="missing",
            projects_dir=root,
        )
        self.assertNotEqual(a.finding_id, b.finding_id)

    def test_invalid_serialized_finding(self):
        root = Path(self.tmp.name) / "root4"
        root.mkdir()
        (root / "D4").mkdir()
        (root / "D4" / "findings").mkdir()
        (root / "D4" / "findings" / "findings.json").write_text("[{bad]", encoding="utf-8")
        store = FindingStore(root / "D4", "D4")
        with self.assertRaises(ValueError):
            store.list_findings()

    def test_from_dict_roundtrip(self):
        f = Finding(
            finding_id="FND-P1-20261130-0001",
            project_id="P1",
            category=FindingCategory.BROKEN_LINK,
            title="Link",
            description="d",
            severity=FindingSeverity.LOW,
            confidence=FindingConfidence.LOW,
            status=FindingStatus.NEEDS_REVIEW,
            source=FindingSource.GENERIC_UAT,
            url=None,
            evidence_ids=(),
            reproducibility=FindingReproducibility.UNKNOWN,
            first_seen_at="2026-11-30T00:00:00+00:00",
            last_seen_at="2026-11-30T00:00:00+00:00",
            occurrence_count=1,
            fingerprint="b" * 64,
        )
        d = f.to_dict()
        f2 = Finding.from_dict(d)
        self.assertEqual(f.finding_id, f2.finding_id)
        self.assertEqual(f.fingerprint, f2.fingerprint)



if __name__ == "__main__":
    unittest.main()
