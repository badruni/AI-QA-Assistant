import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

_TMP = __import__("pathlib").Path(tempfile.mkdtemp(prefix="trm_test_"))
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

from core import project_manager, report_manager
from core.test_case_model import (
    TestCase, TestCaseStore, create_test_case, get_test_case,
    set_test_case_review, approve_test_case,
)
from core.test_run_manager import (
    create_test_run, get_test_run, list_test_runs, execute_test_run,
    get_test_run_summary, TestRun,
)
from core.test_execution_engine import execute_test_case


def _make_project(root, pid):
    pdir = root / pid
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "project_config.json").write_text('{"project_id": "%s"}' % pid, encoding="utf-8")
    (pdir / "evidence" / "screenshots").mkdir(parents=True, exist_ok=True)
    (pdir / "reports").mkdir(parents=True, exist_ok=True)
    return pdir


class TestTestRunManager(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pid = "RUNTEST"
        self.project_dir = self.root / self.pid
        _make_project(self.root, self.pid)
        os.environ["AI_QA_DATA_DIR"] = str(self.root)
        self.pm_patch = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.pm_patch.start()
        self.addCleanup(self.pm_patch.stop)
        self.rm_patch = patch.object(report_manager, "PROJECTS_DIR", self.root)
        self.rm_patch.start()
        self.addCleanup(self.rm_patch.stop)

    def _mk_case(self, title="T", auto="executable"):
        tc = create_test_case(
            project_id=self.pid,
            title=title,
            automation_status=auto,
            projects_dir=self.root,
        )
        if auto == "executable":
            try:
                set_test_case_review(
                    self.pid, tc.test_case_id, "approved",
                    reviewer="test", projects_dir=self.root,
                )
            except Exception:
                pass
        got = get_test_case(self.pid, tc.test_case_id, projects_dir=self.root)
        return got if got is not None else tc

    def _authorize(self, target_url):
        """P5-2: executing a test case requires a project-scoped authorization
        for the exact target URL (engine gate, no bypass)."""
        from datetime import datetime, timedelta, timezone
        from core import authorization_manager
        authorization_manager.create_authorization(
            project_id=self.pid,
            target_url=target_url,
            authorized_by="QA Manager",
            scope=["frontend", "read_only"],
            expires_at=(datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
        )

    def test_create_and_get(self):
        tc = self._mk_case()
        run = create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
        self.assertTrue(run.run_id.startswith("RUN-RUNTEST-"))
        got = get_test_run(self.pid, run.run_id, projects_dir=self.root)
        self.assertEqual(got.run_id, run.run_id)
        self.assertEqual(got.status, "running")

    def test_list_runs(self):
        tc = self._mk_case()
        create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
        create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
        runs = list_test_runs(self.pid, projects_dir=self.root)
        self.assertEqual(len(runs), 2)

    def test_project_isolation(self):
        _make_project(self.root, "OTHER")
        tc = self._mk_case()
        create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
        self.assertEqual(len(list_test_runs("OTHER", projects_dir=self.root)), 0)

    def test_execute_run_summary(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        # simple server
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<title>Home</title><h1>Hi</h1>")
            def log_message(self, *a):
                pass
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        import threading
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}/"
            tc = self._mk_case()
            # make executable with a navigate step
            from core.test_case_model import update_test_case
            tc2 = update_test_case(
                self.pid, tc.test_case_id, projects_dir=self.root,
                steps=[{"step_number": 1, "action": "navigate", "target": "/"}],
            )
            run = create_test_run(self.pid, [tc2.test_case_id], projects_dir=self.root)
            self._authorize(base)
            run = execute_test_run(
                self.pid, run.run_id, base, self.project_dir,
                projects_dir=self.root, timeout_ms=5000, require_authorization=False,
            )
            self.assertEqual(run.status, "passed")
            s = get_test_run_summary(run)
            self.assertEqual(s["passed"], 1)
            self.assertEqual(s["total"], 1)
        finally:
            srv.shutdown()
            srv.server_close()
            th.join(timeout=2)

    def test_needs_review_not_executed(self):
        tc = self._mk_case(auto="needs_review")
        run = create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
        # execute with no server (skipped, no network)
        run = execute_test_run(
            self.pid, run.run_id, "http://127.0.0.1:9999/", self.project_dir,
            projects_dir=self.root, timeout_ms=1000, require_authorization=False,
        )
        s = get_test_run_summary(run)
        self.assertEqual(s["skipped"], 1)
        self.assertEqual(s["passed"], 0)

    def test_one_failure_does_not_lose_others(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/missing":
                    self.send_response(404)
                else:
                    self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<title>P</title>")
            def log_message(self, *a):
                pass
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        import threading
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}/"
            t1 = self._mk_case(title="A")
            t2 = self._mk_case(title="B")
            from core.test_case_model import update_test_case
            ta = update_test_case(self.pid, t1.test_case_id, projects_dir=self.root,
                                  steps=[{"step_number": 1, "action": "navigate", "target": "/"}])
            tb = update_test_case(self.pid, t2.test_case_id, projects_dir=self.root,
                                  steps=[{"step_number": 1, "action": "navigate", "target": "/missing"}])
            run = create_test_run(self.pid, [ta.test_case_id, tb.test_case_id], projects_dir=self.root)
            self._authorize(base)
            run = execute_test_run(self.pid, run.run_id, base, self.project_dir, projects_dir=self.root, timeout_ms=5000, require_authorization=False)
            s = get_test_run_summary(run)
            self.assertEqual(s["total"], 2)
            self.assertEqual(s["passed"], 1)
            self.assertEqual(s["failed"], 1)
        finally:
            srv.shutdown()
            srv.server_close()
            th.join(timeout=2)

    def test_sequence_unique(self):
        tc = self._mk_case()
        r1 = create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
        r2 = create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
        self.assertNotEqual(r1.run_id, r2.run_id)

    def test_corrupted_run_file_handled(self):
        tc = self._mk_case()
        run = create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
        # corrupt
        rpath = self.root / self.pid / "qa_tests" / "runs" / f"{run.run_id}.json"
        rpath.write_text("{bad", encoding="utf-8")
        self.assertIsNone(get_test_run(self.pid, run.run_id, projects_dir=self.root))

    def test_report_integration_schema_v1(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<title>P</title>")
            def log_message(self, *a):
                pass
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        import threading
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}/"
            tc = self._mk_case()
            from core.test_case_model import update_test_case
            tc2 = update_test_case(self.pid, tc.test_case_id, projects_dir=self.root,
                                  steps=[{"step_number": 1, "action": "navigate", "target": "/"}])
            run = create_test_run(self.pid, [tc2.test_case_id], projects_dir=self.root)
            self._authorize(base)
            run = execute_test_run(
                self.pid, run.run_id, base, self.project_dir,
                projects_dir=self.root, timeout_ms=5000, require_authorization=False, save_report=True,
            )
            import json
            rp = Path(run.report_path)
            self.assertTrue(rp.is_file())
            payload = json.loads(rp.read_text(encoding="utf-8"))
            self.assertEqual(payload["schema_version"], 1)
            self.assertEqual(payload["inspection_type"], "test_run")
        finally:
            srv.shutdown()
            srv.server_close()
            th.join(timeout=2)

    def test_no_state_changing(self):
        # execute_test_run uses execute_test_case which skips state-changing steps
        tc = self._mk_case()
        from core.test_case_model import update_test_case
        tc2 = update_test_case(self.pid, tc.test_case_id, projects_dir=self.root,
                              steps=[{"step_number": 1, "action": "click", "target": "button"}])
        run = create_test_run(self.pid, [tc2.test_case_id], projects_dir=self.root)
        self._authorize("http://127.0.0.1:9999/")
        run = execute_test_run(self.pid, run.run_id, "http://127.0.0.1:9999/", self.project_dir, projects_dir=self.root, timeout_ms=1000, require_authorization=False)
        s = get_test_run_summary(run)
        self.assertEqual(s["skipped"], 1)

    def test_approved_but_not_executable_is_not_run(self):
        """T-32: approval alone never makes a case executable."""
        tc = self._mk_case(auto="needs_review")
        from core.test_case_model import update_test_case
        tc2 = update_test_case(
            self.pid, tc.test_case_id, projects_dir=self.root,
            steps=[{"step_number": 1, "action": "navigate", "target": "/"}],
        )
        approved = approve_test_case(
            self.pid, tc2.test_case_id, "qa", projects_dir=self.root,
            make_executable=False,
        )
        self.assertEqual(approved.review_status.value, "approved")
        self.assertEqual(approved.automation_status.value, "needs_review")
        run = create_test_run(self.pid, [tc2.test_case_id], projects_dir=self.root)
        run = execute_test_run(
            self.pid, run.run_id, "http://127.0.0.1:9999/", self.project_dir,
            projects_dir=self.root, timeout_ms=1000, require_authorization=False,
        )
        s = get_test_run_summary(run)
        self.assertEqual(s["skipped"], 1)
        self.assertEqual(s["passed"], 0)

    def test_promoted_case_is_executed(self):
        """T-33: approve & executable puts the case into the run."""
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from core.test_case_model import update_test_case

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<title>Home</title><h1>Hi</h1>")

            def log_message(self, *a):
                pass

        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}/"
            tc = self._mk_case(auto="needs_review")
            tc2 = update_test_case(
                self.pid, tc.test_case_id, projects_dir=self.root,
                steps=[{"step_number": 1, "action": "navigate", "target": "/"}],
            )
            approve_test_case(
                self.pid, tc2.test_case_id, "qa", projects_dir=self.root,
                make_executable=True,
            )
            run = create_test_run(self.pid, [tc2.test_case_id], projects_dir=self.root)
            self._authorize(base)
            run = execute_test_run(
                self.pid, run.run_id, base, self.project_dir,
                projects_dir=self.root, timeout_ms=5000, require_authorization=False,
            )
            s = get_test_run_summary(run)
            self.assertEqual(s["total"], 1)
            self.assertEqual(s["passed"], 1)
        finally:
            srv.shutdown()
            srv.server_close()
            th.join(timeout=2)



if __name__ == "__main__":
    unittest.main()
