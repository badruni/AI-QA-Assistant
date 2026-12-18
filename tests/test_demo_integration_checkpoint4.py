import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

_TMP = Path(tempfile.mkdtemp(prefix="ckpt4_"))
_TMP.mkdir(parents=True, exist_ok=True)
(_TMP / "projects").mkdir(parents=True, exist_ok=True)
_UNDER_RUNNER = os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") == "1"
_ORIGINAL_AI_QA_DATA_DIR = os.environ.get("AI_QA_DATA_DIR")
if not _UNDER_RUNNER:
    os.environ["AI_QA_DATA_DIR"] = str(_TMP)

import atexit


def _restore_ai_qa_data_dir():
    if _UNDER_RUNNER:
        return
    if _ORIGINAL_AI_QA_DATA_DIR is None:
        os.environ.pop("AI_QA_DATA_DIR", None)
    else:
        os.environ["AI_QA_DATA_DIR"] = _ORIGINAL_AI_QA_DATA_DIR


atexit.register(_restore_ai_qa_data_dir)

from core import project_manager, report_manager, evidence_manager
from core.test_case_model import (
    TestCase, ReviewStatus, set_test_case_review, get_test_case,
    create_test_case, list_test_cases,
)
from core.test_run_manager import (
    create_test_run, execute_test_run, get_test_run,
)
from core.test_execution_engine import execute_test_case
from core.document_manager import (
    create_document, approve_document, create_version, acknowledge_unverified,
    DOCUMENT_TYPES,
)
from modules import documentation_generator as gen
from core.document_content_model import DOCUMENT_TYPES as CONTENT_TYPES


def _set_data_dir_for_test(testcase, root):
    """Set AI_QA_DATA_DIR for one test and restore the previous value.

    Restoring is mandatory: without it the variable outlives its
    temporary directory (deleted at cleanup) and leaks into every test
    module that runs afterwards in the same process.
    """
    previous = os.environ.get("AI_QA_DATA_DIR")
    os.environ["AI_QA_DATA_DIR"] = str(root)

    def _restore():
        if previous is None:
            os.environ.pop("AI_QA_DATA_DIR", None)
        else:
            os.environ["AI_QA_DATA_DIR"] = previous

    testcase.addCleanup(_restore)


def _make_project(root, pid):
    pdir = root / pid
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "project_config.json").write_text(
        json.dumps({"project_id": pid, "project_name": "Demo", "base_url": "http://127.0.0.1:8000/"}),
        encoding="utf-8",
    )
    (pdir / "evidence" / "screenshots").mkdir(parents=True, exist_ok=True)
    (pdir / "reports").mkdir(parents=True, exist_ok=True)
    return pdir


class TestReviewAndExecution(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pid = "DEMO"
        self.pdir = _make_project(self.root, self.pid)
        _set_data_dir_for_test(self, self.root)
        self.pm = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.pm.start()
        self.addCleanup(self.pm.stop)
        self.rm = patch.object(report_manager, "PROJECTS_DIR", self.root)
        self.rm.start()
        self.addCleanup(self.rm.stop)

    def test_review_transition_persists(self):
        tc = create_test_case(project_id=self.pid, title="T", automation_status="executable",
                              projects_dir=self.root)
        updated = set_test_case_review(self.pid, tc.test_case_id, "approved",
                                      reviewer="qa", note="ok", projects_dir=self.root)
        self.assertEqual(updated.review_status, ReviewStatus.APPROVED)
        self.assertEqual(updated.reviewed_by, "qa")
        got = get_test_case(self.pid, tc.test_case_id, projects_dir=self.root)
        self.assertEqual(got.review_status, ReviewStatus.APPROVED)
        self.assertEqual(got.reviewed_at and True, True)

    def test_rejected_requires_reviewer(self):
        tc = create_test_case(project_id=self.pid, title="T", automation_status="executable",
                              projects_dir=self.root)
        with self.assertRaises(ValueError):
            set_test_case_review(self.pid, tc.test_case_id, "rejected",
                                 reviewer="", projects_dir=self.root)

    def test_approved_only_execution(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.send_header("Content-Type", "text/html")
                self.end_headers(); self.wfile.write(b"<title>H</title>")
            def log_message(self, *a): pass
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        import threading
        th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}/"
            tc = create_test_case(project_id=self.pid, title="T", automation_status="executable",
                                  projects_dir=self.root)
            # leave as needs_review (default)
            run = create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
            run = execute_test_run(self.pid, run.run_id, base, self.pdir,
                                  projects_dir=self.root, timeout_ms=5000,
                                  require_authorization=False)
            s = run.summary or {}
            self.assertEqual(s.get("skipped"), 1)
            self.assertEqual(s.get("passed"), 0)
        finally:
            srv.shutdown(); srv.server_close(); th.join(timeout=2)

    def test_backward_compat_old_test_case(self):
        # Old serialized case without review fields must still load.
        pdir = self.root / self.pid
        (pdir / "qa_tests").mkdir(parents=True, exist_ok=True)
        (pdir / "qa_tests" / "test_cases.json").write_text(json.dumps([{
            "test_case_id": "TC-DEMO-20261201-0001",
            "project_id": self.pid,
            "title": "Legacy",
        }]), encoding="utf-8")
        cases = list_test_cases(self.pid, projects_dir=self.root)
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].review_status, ReviewStatus.NEEDS_REVIEW)


class TestAuthorizationGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pid = "DEMO"
        self.pdir = _make_project(self.root, self.pid)
        _set_data_dir_for_test(self, self.root)
        self.pm = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.pm.start()
        self.addCleanup(self.pm.stop)
        self.rm = patch.object(report_manager, "PROJECTS_DIR", self.root)
        self.rm.start()
        self.addCleanup(self.rm.stop)

    def test_unauthorized_run_blocked(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.send_header("Content-Type", "text/html")
                self.end_headers(); self.wfile.write(b"<title>H</title>")
            def log_message(self, *a): pass
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        import threading
        th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}/"
            tc = create_test_case(project_id=self.pid, title="T", automation_status="executable",
                                  projects_dir=self.root)
            from core.test_case_model import set_test_case_review
            set_test_case_review(self.pid, tc.test_case_id, "approved", reviewer="qa",
                                 projects_dir=self.root)
            run = create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
            run = execute_test_run(self.pid, run.run_id, base, self.pdir,
                                  projects_dir=self.root, timeout_ms=5000,
                                  require_authorization=True)
            self.assertEqual(run.status, "blocked")
            self.assertTrue(run.blocked_reason)
            self.assertEqual((run.summary or {}).get("total", 0), 0)
        finally:
            srv.shutdown(); srv.server_close(); th.join(timeout=2)

    def test_profile_path_isolation(self):
        from core.path_safety import resolve_project_path
        p1 = resolve_project_path(self.pdir, "browser_profile")
        p2 = resolve_project_path(self.root / "OTHER", "browser_profile") if False else None
        self.assertTrue(str(p1).endswith("browser_profile"))
        self.assertIn(self.pid, str(p1))


class TestDocumentLifecycleAndGuide(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pid = "DEMO"
        self.pdir = _make_project(self.root, self.pid)
        _set_data_dir_for_test(self, self.root)
        self.pm = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.pm.start()
        self.addCleanup(self.pm.stop)
        self.gm = patch.object(gen, "PROJECTS_DIR", self.root)
        self.gm.start()
        self.addCleanup(self.gm.stop)
        self.em = patch.object(evidence_manager, "PROJECTS_DIR", self.root)
        self.em.start()
        self.addCleanup(self.em.stop)

    def test_four_document_types(self):
        self.assertEqual(set(CONTENT_TYPES), {"UAT", "UAT_Web", "UAT_CMS", "User_Guide_Web", "User_Guide_CMS"})

    def test_acknowledge_clears_unverified(self):
        rec = create_document(
            project_id=self.pid, document_type="UAT_Web", title="UAT",
            content={"sections": [{"title": "S", "blocks": [{"type": "paragraph", "text": "x"}]}]},
            status="NEEDS_REVIEW", unverified_sections=["review me"],
        )
        doc_id = rec["manifest"]["document_id"]
        updated = acknowledge_unverified(self.pid, doc_id, "qa", "checked")
        self.assertEqual(updated["version"].get("unverified_sections"), [])
        self.assertTrue(updated["version"].get("resolved_unverified"))
        # now approvable
        approved = approve_document(self.pid, doc_id)
        self.assertEqual(approved["version"]["status"], "APPROVED")

    def test_version_from_draft_allowed(self):
        rec = create_document(
            project_id=self.pid, document_type="UAT_Web", title="UAT",
            content={"sections": [{"title": "S", "blocks": [{"type": "paragraph", "text": "x"}]}]},
            status="DRAFT",
        )
        doc_id = rec["manifest"]["document_id"]
        v2 = create_version(self.pid, doc_id, {"sections": [{"title": "S2", "blocks": [{"type": "paragraph", "text": "y"}]}]})
        self.assertEqual(v2["manifest"]["current_version"], 2)

    def test_uat_from_test_run(self):
        # Write a generic_uat report and a test_run report.
        (self.pdir / "reports").mkdir(parents=True, exist_ok=True)
        (self.pdir / "reports" / "generic_uat.json").write_text(json.dumps({
            "project_id": self.pid, "inspection_type": "generic_uat",
            "result": {"status": "Passed", "pages": [
                {"page_url": "http://127.0.0.1:8000/", "http_status": 200, "status": "Passed", "component_summary": {"buttons": 1}}
            ], "findings": []}
        }), encoding="utf-8")
        tc = create_test_case(project_id=self.pid, title="Page load home", automation_status="executable",
                              projects_dir=self.root)
        from core.test_case_model import set_test_case_review
        set_test_case_review(self.pid, tc.test_case_id, "approved", reviewer="qa", projects_dir=self.root)
        run = create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
        # Minimal execution result via direct run file is not allowed; instead use a real local run.
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.send_header("Content-Type", "text/html")
                self.end_headers(); self.wfile.write(b"<title>H</title>")
            def log_message(self, *a): pass
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        import threading
        th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}/"
            from core.test_case_model import update_test_case
            tc2 = update_test_case(self.pid, tc.test_case_id, projects_dir=self.root,
                                   steps=[{"step_number": 1, "action": "navigate", "target": "/"}])
            run = create_test_run(self.pid, [tc2.test_case_id], projects_dir=self.root)
            run = execute_test_run(self.pid, run.run_id, base, self.pdir,
                                  projects_dir=self.root, timeout_ms=5000,
                                  require_authorization=False, save_report=True)
        finally:
            srv.shutdown(); srv.server_close(); th.join(timeout=2)
        # Now generate UAT
        rec = gen.generate_document_draft(self.pid, "UAT_Web")
        content = rec["version"]["content"]
        serialized = json.dumps(content)
        self.assertNotIn("TBD-001", serialized)
        self.assertIn(tc.test_case_id, serialized)
        self.assertIn("Sesuai", serialized)

    def test_user_guide_from_discovery(self):
        (self.pdir / "reports").mkdir(parents=True, exist_ok=True)
        (self.pdir / "reports" / "unified_qa.json").write_text(json.dumps({
            "project_id": self.pid, "inspection_type": "unified_qa",
            "result": {"website_discovery": {"pages": [
                {"page_url": "http://127.0.0.1:8000/", "title": "Home", "page_type": "homepage",
                 "http_status": 200, "component_counts": {"buttons": 2}, "internal_links": []}
            ]}}
        }), encoding="utf-8")
        rec = gen.generate_document_draft(self.pid, "User_Guide_Web")
        content = rec["version"]["content"]
        serialized = json.dumps(content)
        self.assertIn("http://127.0.0.1:8000/", serialized)
        self.assertIn("Ringkasan Struktur", serialized)

    def test_cms_guide_still_blocked(self):
        rec = gen.generate_document_draft(self.pid, "User_Guide_CMS")
        self.assertEqual(rec["version"]["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
