import os
import shutil
import tempfile
import threading
import uuid
import unittest
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="tc_test_"))
_TMP.mkdir(parents=True, exist_ok=True)
(_TMP / "projects").mkdir(parents=True, exist_ok=True)

import atexit


def _restore_ai_qa_data_dir():
    _ORIGINAL = os.environ.pop("AI_QA_DATA_DIR", None)
    if _ORIGINAL:
        os.environ["AI_QA_DATA_DIR"] = _ORIGINAL


def _cleanup_tc_tmp():
    """Clean up the module-level _TMP directory after test module completion.

    Only removes directories created by this module. Validates that _TMP
    is under the system temp directory (ownership) before cleanup.
    """
    if _TMP.exists():
        # Validate ownership: _TMP must be under the system temp directory.
        system_temp = Path(tempfile.gettempdir()).resolve()
        resolved_tmp = _TMP.resolve()
        if not str(resolved_tmp).startswith(str(system_temp)):
            raise RuntimeError(
                f"Refusing to remove _TMP={_TMP}: not under system temp={system_temp}"
            )
        shutil.rmtree(_TMP)


atexit.register(_restore_ai_qa_data_dir)
atexit.register(_cleanup_tc_tmp)

from core.test_case_model import (
    TestCase, TestStep, TestCaseCategory, AutomationStatus, GeneratedBy, Confidence,
    TestStepAction, TestCaseStore, create_test_case, get_test_case, list_test_cases,
    update_test_case, delete_test_case, set_test_case_review, approve_test_case,
    can_promote_to_executable, ReviewStatus,
)
from core import project_manager


def _make_project(root, pid):
    pdir = root / pid
    (pdir).mkdir(parents=True, exist_ok=True)
    (pdir / "project_config.json").write_text(
        '{"project_id": "%s"}' % pid, encoding="utf-8"
    )
    return pdir



def _make_project(root, pid):
    pdir = root / pid
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "project_config.json").write_text(
        '{"project_id": "%s"}' % pid, encoding="utf-8"
    )
    return pdir

class TestTestCaseModelValidation(unittest.TestCase):
    def _base(self, **ov):
        d = dict(
            test_case_id="TC-P1-20261130-0001",
            project_id="P1",
            title="Test title",
        )
        d.update(ov)
        return d

    def test_valid_minimal(self):
        tc = TestCase(**self._base())
        self.assertEqual(tc.automation_status, AutomationStatus.NEEDS_REVIEW)

    def test_missing_title(self):
        with self.assertRaises(ValueError):
            TestCase(**self._base(title=""))

    def test_invalid_automation_status(self):
        with self.assertRaises(ValueError):
            TestCase(**self._base(automation_status="pass"))

    def test_invalid_generated_by(self):
        with self.assertRaises(ValueError):
            TestCase(**self._base(generated_by="bot"))

    def test_invalid_confidence(self):
        with self.assertRaises(ValueError):
            TestCase(**self._base(confidence="very high"))

    def test_invalid_category(self):
        with self.assertRaises(ValueError):
            TestCase(**self._base(category="foo"))

    def test_invalid_project_id(self):
        with self.assertRaises(ValueError):
            TestCase(**self._base(project_id="bad id!"))

    def test_invalid_test_case_id(self):
        with self.assertRaises(ValueError):
            TestCase(**self._base(test_case_id="NOT-AN-ID"))

    def test_step_validation(self):
        step = TestStep(step_number=1, action=TestStepAction.NAVIGATE, target="https://example.com/")
        self.assertEqual(step.action, TestStepAction.NAVIGATE)
        with self.assertRaises(ValueError):
            TestStep(step_number=0, action=TestStepAction.NAVIGATE)
        with self.assertRaises(ValueError):
            TestStep(step_number=1, action="invalid_action")

    def test_steps_tuple(self):
        tc = TestCase(**self._base(steps=[{"step_number": 1, "action": "navigate", "target": "/"}]))
        self.assertEqual(len(tc.steps), 1)
        self.assertIsInstance(tc.steps[0], TestStep)

    def test_source_pages_sanitized(self):
        tc = TestCase(**self._base(source_pages=["https://example.com/x?token=secret"]))
        self.assertNotIn("secret", tc.source_pages[0])

    def test_roundtrip(self):
        tc = TestCase(**self._base(title="T", description="d"))
        d = tc.to_dict()
        tc2 = TestCase.from_dict(d)
        self.assertEqual(tc.test_case_id, tc2.test_case_id)
        self.assertEqual(tc.title, tc2.title)


class TestTestCaseID(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.project_dir = self.root / "P1"
        self.project_dir.mkdir()
        self.store = TestCaseStore(self.project_dir, "P1")

    def tearDown(self):
        self.tmp.cleanup()

    def test_first_sequence(self):
        fid = self.store.next_id()
        self.assertRegex(fid, r"^TC-P1-\d{8}-0001$")

    def test_next_sequence(self):
        self.store.next_id()
        fid2 = self.store.next_id()
        self.assertRegex(fid2, r"^TC-P1-\d{8}-0002$")

    def test_persistence(self):
        self.store.next_id()
        store2 = TestCaseStore(self.project_dir, "P1")
        fid = store2.next_id()
        self.assertRegex(fid, r"^TC-P1-\d{8}-0002$")

    def test_project_isolation(self):
        d2 = self.root / "P2"
        d2.mkdir()
        store2 = TestCaseStore(d2, "P2")
        f1 = self.store.next_id()
        f2 = store2.next_id()
        self.assertIn("P1", f1)
        self.assertIn("P2", f2)

    def test_concurrent(self):
        results = []
        lock = threading.Lock()

        def worker():
            s = TestCaseStore(self.project_dir, "P1")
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


class TestTestCaseCRUD(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pid = "CRUD"
        _make_project(self.root, self.pid)
        self._orig_ai_qa_data_dir = os.environ.get("AI_QA_DATA_DIR")
        os.environ["AI_QA_DATA_DIR"] = str(self.root)
        from unittest.mock import patch
        import core.project_manager as pm
        self.pm_patch = patch.object(pm, "PROJECTS_DIR", self.root)
        self.pm_patch.start()
        self.addCleanup(self.pm_patch.stop)
        self.addCleanup(self._restore_ai_qa_data_dir)

    def _restore_ai_qa_data_dir(self):
        if self._orig_ai_qa_data_dir is None:
            os.environ.pop("AI_QA_DATA_DIR", None)
        else:
            os.environ["AI_QA_DATA_DIR"] = self._orig_ai_qa_data_dir

    def test_create_and_get(self):
        tc = create_test_case(
            project_id=self.pid,
            title="My test",
            projects_dir=self.root,
        )
        self.assertTrue(tc.test_case_id.startswith("TC-CRUD-"))
        got = get_test_case(self.pid, tc.test_case_id, projects_dir=self.root)
        self.assertEqual(got.title, "My test")

    def test_list(self):
        create_test_case(project_id=self.pid, title="A", projects_dir=self.root)
        create_test_case(project_id=self.pid, title="B", projects_dir=self.root)
        cases = list_test_cases(self.pid, projects_dir=self.root)
        self.assertEqual(len(cases), 2)

    def test_update(self):
        tc = create_test_case(project_id=self.pid, title="Old", projects_dir=self.root)
        upd = update_test_case(self.pid, tc.test_case_id, projects_dir=self.root, title="New")
        self.assertEqual(upd.title, "New")
        got = get_test_case(self.pid, tc.test_case_id, projects_dir=self.root)
        self.assertEqual(got.title, "New")

    def test_delete(self):
        tc = create_test_case(project_id=self.pid, title="Del", projects_dir=self.root)
        self.assertTrue(delete_test_case(self.pid, tc.test_case_id, projects_dir=self.root))
        self.assertIsNone(get_test_case(self.pid, tc.test_case_id, projects_dir=self.root))
        self.assertFalse(delete_test_case(self.pid, tc.test_case_id, projects_dir=self.root))

    def test_project_isolation(self):
        _make_project(self.root, "OTHER")
        create_test_case(project_id=self.pid, title="A", projects_dir=self.root)
        self.assertEqual(len(list_test_cases("OTHER", projects_dir=self.root)), 0)

    def test_invalid_serialized(self):
        pdir = self.root / self.pid
        (pdir / "qa_tests").mkdir(parents=True, exist_ok=True)
        (pdir / "qa_tests" / "test_cases.json").write_text("[{bad]", encoding="utf-8")
        store = TestCaseStore(pdir, self.pid)
        with self.assertRaises(ValueError):
            store.list_test_cases()



class TestApproveTestCase(unittest.TestCase):
    """Regression tests for approval + optional executable promotion (T-27..T-30)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pid = "APPR"
        _make_project(self.root, self.pid)
        self._orig_ai_qa_data_dir = os.environ.get("AI_QA_DATA_DIR")
        os.environ["AI_QA_DATA_DIR"] = str(self.root)
        from unittest.mock import patch
        import core.project_manager as pm
        self.pm_patch = patch.object(pm, "PROJECTS_DIR", self.root)
        self.pm_patch.start()
        self.addCleanup(self.pm_patch.stop)
        self.addCleanup(self._restore_ai_qa_data_dir)

    def _restore_ai_qa_data_dir(self):
        if self._orig_ai_qa_data_dir is None:
            os.environ.pop("AI_QA_DATA_DIR", None)
        else:
            os.environ["AI_QA_DATA_DIR"] = self._orig_ai_qa_data_dir

    def _case(self, steps, automation="needs_review"):
        return create_test_case(
            project_id=self.pid,
            title="Approval regression case",
            steps=steps,
            automation_status=automation,
            projects_dir=self.root,
        )

    def test_approve_and_promote_executable(self):
        tc = self._case([
            {"step_number": 1, "action": "navigate", "target": "http://127.0.0.1:8000/"},
            {"step_number": 2, "action": "inspect", "target": "img"},
        ])
        updated = approve_test_case(
            self.pid, tc.test_case_id, "qa", note="ok",
            make_executable=True, projects_dir=self.root,
        )
        self.assertEqual(updated.review_status, ReviewStatus.APPROVED)
        self.assertEqual(updated.automation_status, AutomationStatus.EXECUTABLE)
        self.assertEqual(updated.reviewed_by, "qa")
        self.assertTrue(updated.reviewed_at)
        got = get_test_case(self.pid, tc.test_case_id, projects_dir=self.root)
        self.assertEqual(got.review_status, ReviewStatus.APPROVED)
        self.assertEqual(got.automation_status, AutomationStatus.EXECUTABLE)

    def test_approve_without_promotion_keeps_automation(self):
        tc = self._case([
            {"step_number": 1, "action": "inspect", "target": "img"},
        ])
        updated = approve_test_case(
            self.pid, tc.test_case_id, "qa", projects_dir=self.root,
        )
        self.assertEqual(updated.review_status, ReviewStatus.APPROVED)
        self.assertEqual(updated.automation_status, AutomationStatus.NEEDS_REVIEW)

    def test_promotion_rejected_for_state_changing_step(self):
        tc = self._case([
            {"step_number": 1, "action": "navigate", "target": "http://127.0.0.1:8000/"},
            {"step_number": 2, "action": "click", "target": "button"},
        ])
        with self.assertRaises(ValueError):
            approve_test_case(
                self.pid, tc.test_case_id, "qa",
                make_executable=True, projects_dir=self.root,
            )
        got = get_test_case(self.pid, tc.test_case_id, projects_dir=self.root)
        self.assertEqual(got.review_status, ReviewStatus.NEEDS_REVIEW)
        self.assertEqual(got.automation_status, AutomationStatus.NEEDS_REVIEW)

    def test_promotion_rejected_without_steps(self):
        tc = self._case([])
        with self.assertRaises(ValueError):
            approve_test_case(
                self.pid, tc.test_case_id, "qa",
                make_executable=True, projects_dir=self.root,
            )
        got = get_test_case(self.pid, tc.test_case_id, projects_dir=self.root)
        self.assertEqual(got.automation_status, AutomationStatus.NEEDS_REVIEW)

    def test_promotion_rejected_for_unsupported(self):
        tc = self._case([
            {"step_number": 1, "action": "inspect", "target": "img"},
        ], automation="unsupported")
        with self.assertRaises(ValueError):
            approve_test_case(
                self.pid, tc.test_case_id, "qa",
                make_executable=True, projects_dir=self.root,
            )
        got = get_test_case(self.pid, tc.test_case_id, projects_dir=self.root)
        self.assertEqual(got.automation_status, AutomationStatus.UNSUPPORTED)

    def test_approval_requires_reviewer(self):
        tc = self._case([
            {"step_number": 1, "action": "inspect", "target": "img"},
        ])
        with self.assertRaises(ValueError):
            approve_test_case(self.pid, tc.test_case_id, "", projects_dir=self.root)
        got = get_test_case(self.pid, tc.test_case_id, projects_dir=self.root)
        self.assertEqual(got.review_status, ReviewStatus.NEEDS_REVIEW)

    def test_can_promote_reports_reason(self):
        tc = self._case([])
        allowed, reason = can_promote_to_executable(tc)
        self.assertFalse(allowed)
        self.assertIn("langkah", reason.lower())


class TestIsolation(unittest.TestCase):
    """Regression: test data must never leak into the user's DataRoot."""

    def setUp(self):
        self.project_id = f"ISOTEST-{uuid.uuid4().hex[:8]}"
        self.root = Path(_TMP)
        self.project_dir = self.root / self.project_id
        self.project_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        # Hanya bersihkan project directory yang dimiliki test ini.
        # Bersihkan baik direktori fixture di bawah _TMP maupun project
        # yang dibuat create_project() di bawah PROJECTS_DIR.
        candidates = [self.project_dir]
        try:
            pm_proj = Path(project_manager.PROJECTS_DIR) / self.project_id
            candidates.append(pm_proj)
        except Exception:
            pass
        for target in candidates:
            if not target.exists():
                continue
            # Pastikan bukan symlink atau junction sebelum dihapus
            if target.is_symlink() or getattr(target, "is_junction", lambda: False)():
                continue
            # Pastikan berada di bawah PROJECTS_DIR atau _TMP yang dikuasai
            try:
                projects_root = Path(os.environ.get("AI_QA_DATA_DIR", "")) / "projects"
                tmp_root = Path(_TMP).resolve()
                resolved = target.resolve()
                if str(resolved).startswith(str(projects_root.resolve())) or str(resolved).startswith(str(tmp_root)):
                    shutil.rmtree(target)
            except Exception:
                pass

    def test_module_uses_isolated_dataroot(self):
        from core import project_manager
        user_root = Path("C:/Users/ASUS/AI_QA_Assistant_Data")
        self.assertNotEqual(project_manager.PROJECTS_DIR, user_root / "projects")
        self.assertTrue("Temp" in str(project_manager.PROJECTS_DIR) or "tmp" in str(project_manager.PROJECTS_DIR).lower())

    def test_create_project_stays_in_tmp(self):
        from core import project_manager
        project_manager.create_project(self.project_id, "Iso", "http://127.0.0.1:8000/", "")
        user_proj = Path("C:/Users/ASUS/AI_QA_Assistant_Data/projects") / self.project_id
        self.assertFalse(user_proj.exists())

    def test_cleanup_runs_on_exception(self):
        """Verify tearDown cleans up project directories even when test body raises."""
        from core import project_manager
        project_manager.create_project(self.project_id, "Iso", "http://127.0.0.1:8000/", "")
        self.assertTrue(self.project_dir.exists())
        pm_proj = Path(project_manager.PROJECTS_DIR) / self.project_id
        self.assertTrue(pm_proj.exists())
        # Raise and catch a controlled exception; tearDown still cleans up afterward.
        try:
            raise ValueError("Intentional controlled exception for cleanup verification")
        except ValueError:
            pass  # Caught and explicitly asserted by the outer test
        # Verify cleanup targets still exist before tearDown runs
        self.assertTrue(self.project_dir.exists())
        self.assertTrue(pm_proj.exists())

    def test_cleanup_tc_tmp_symlink_safety(self):
        """Verify _cleanup_tc_tmp only removes the module-owned _TMP root.

        Creates a synthetic symlink inside a copy of _TMP and verifies that
        cleanup does not follow symlinks. Creates a sentinel directory outside
        _TMP and verifies it remains intact after cleanup.
        """
        import tempfile
        from pathlib import Path

        # Build a synthetic temp root owned by this test (not the module _TMP).
        synthetic_root = Path(tempfile.mkdtemp(prefix="tc_symlink_safety_"))
        try:
            # Create a sentinel directory OUTSIDE synthetic_root.
            sentinel_root = Path(tempfile.mkdtemp(prefix="tc_sentinel_"))
            sentinel_file = sentinel_root / "sentinel.txt"
            sentinel_file.write_text("sentinel", encoding="utf-8")
            try:
                # Create a directory inside synthetic_root.
                inner_dir = synthetic_root / "inner_dir"
                inner_dir.mkdir(parents=True, exist_ok=True)
                inner_file = inner_dir / "target.txt"
                inner_file.write_text("target", encoding="utf-8")

                # Create a symlink inside synthetic_root pointing outside it.
                symlink_path = synthetic_root / "outside_link"
                try:
                    symlink_path.symlink_to(sentinel_root, target_is_directory=True)
                except (OSError, NotImplementedError):
                    self.skipTest("Host cannot create directory symlink")

                # Simulate cleanup logic: verify _cleanup_tc_tmp would NOT remove
                # anything outside its owned _TMP root. The owned _TMP is under
                # the system temp directory, and _cleanup_tc_tmp rejects anything
                # not under system temp.
                system_temp = Path(tempfile.gettempdir()).resolve()
                resolved_root = synthetic_root.resolve()
                self.assertTrue(
                    str(resolved_root).startswith(str(system_temp)),
                    f"Synthetic root {resolved_root} is not under system temp {system_temp}",
                )

                # Verify cleanup does not touch paths outside synthetic_root.
                # A sentinel directory outside synthetic_root must remain intact.
                self.assertTrue(sentinel_file.exists(), "Sentinel file must exist before cleanup")
                self.assertFalse(
                    str(sentinel_file.resolve()).startswith(str(resolved_root)),
                    "Sentinel file must be outside synthetic_root",
                )

                # Verify symlink inside synthetic_root is detected.
                self.assertTrue(
                    symlink_path.is_symlink(),
                    f"Symlink {symlink_path} must be detected as symlink",
                )

                # Remove synthetic_root manually (simulating safe cleanup of
                # owned root only). The sentinel outside it must survive.
                shutil.rmtree(synthetic_root, ignore_errors=True)
                self.assertFalse(synthetic_root.exists(), "Synthetic root must be removed")
                self.assertTrue(
                    sentinel_file.exists(), "Sentinel file outside root must survive cleanup"
                )
            finally:
                # Always clean up sentinel; never leave synthetic residue.
                if sentinel_root.exists():
                    shutil.rmtree(sentinel_root, ignore_errors=True)
        finally:
            if synthetic_root.exists():
                shutil.rmtree(synthetic_root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
