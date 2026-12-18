import json
import os
import shutil
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

_TMP = Path(tempfile.mkdtemp(prefix="dq_"))
_TMP.mkdir(parents=True, exist_ok=True)
(_TMP / "projects").mkdir(parents=True, exist_ok=True)
# Force an isolated DataRoot regardless of any inherited AI_QA_DATA_DIR.
# Using setdefault() here previously leaked test data into the user's
# DataRoot when the variable was already set (e.g. in a developer shell).
_UNDER_RUNNER = os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") == "1"
_ORIGINAL_AI_QA_DATA_DIR = os.environ.get("AI_QA_DATA_DIR")
if not _UNDER_RUNNER:
    os.environ["AI_QA_DATA_DIR"] = str(_TMP)


def _cleanup_dq_tmp():
    """Clean up the module-level _TMP directory after test module completion."""
    if _TMP.exists():
        shutil.rmtree(_TMP)


import atexit


def _restore_ai_qa_data_dir():
    if _UNDER_RUNNER:
        return
    if _ORIGINAL_AI_QA_DATA_DIR is None:
        os.environ.pop("AI_QA_DATA_DIR", None)
    else:
        os.environ["AI_QA_DATA_DIR"] = _ORIGINAL_AI_QA_DATA_DIR


atexit.register(_restore_ai_qa_data_dir)
atexit.register(_cleanup_dq_tmp)

from core import project_manager, report_manager, evidence_manager
from core.test_case_model import create_test_case, set_test_case_review, get_test_case
from core.test_run_manager import create_test_run, execute_test_run
from core.document_manager import create_document, approve_document, acknowledge_unverified
from core.docx_renderer import render_approved_docx
from core.evidence_manager import list_evidence, verify_evidence, register_evidence
from modules import documentation_generator as gen
from tools.package_demo_bundle import build_bundle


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


def _set_data_dir_for_test(testcase, root):
    """Set AI_QA_DATA_DIR for one test and restore the previous value.

    Restoring is mandatory: without it the variable keeps pointing at a
    temporary directory that is deleted at cleanup time and leaks into
    every test module that runs afterwards in the same process (observed
    to break tests.test_isolated_runner when modules run in one batch).
    """
    previous = os.environ.get("AI_QA_DATA_DIR")
    os.environ["AI_QA_DATA_DIR"] = str(root)

    def _restore():
        if previous is None:
            os.environ.pop("AI_QA_DATA_DIR", None)
        else:
            os.environ["AI_QA_DATA_DIR"] = previous

    testcase.addCleanup(_restore)


class TestUATPageMapping(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pid = "UATP"
        self.pdir = _make_project(self.root, self.pid)
        _set_data_dir_for_test(self, self.root)
        self.pm = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.pm.start(); self.addCleanup(self.pm.stop)
        self.gm = patch.object(gen, "PROJECTS_DIR", self.root)
        self.gm.start(); self.addCleanup(self.gm.stop)
        self.em = patch.object(evidence_manager, "PROJECTS_DIR", self.root)
        self.em.start(); self.addCleanup(self.em.stop)

    def test_uat_page_from_unified_qa(self):
        (self.pdir / "reports" / "unified_qa.json").write_text(json.dumps({
            "project_id": self.pid, "inspection_type": "unified_qa",
            "result": {"website_discovery": {"pages": [
                {"url": "http://127.0.0.1:8000/", "title": "Home", "page_type": "homepage",
                 "http_status": 200, "status": "Passed", "component_counts": {"buttons": 2}}
            ]}, "generic_uat": {"pages": [], "findings": []}}
        }), encoding="utf-8")
        rec = gen.generate_document_draft(self.pid, "UAT_Web")
        ser = json.dumps(rec["version"]["content"])
        self.assertIn("http://127.0.0.1:8000/", ser)
        self.assertNotIn("Belum ada halaman pada laporan", ser)

    def test_uat_fallback_honest_when_no_pages(self):
        (self.pdir / "reports" / "generic_uat.json").write_text(json.dumps({
            "project_id": self.pid, "inspection_type": "generic_uat",
            "result": {"status": "Passed", "pages": [], "findings": []}
        }), encoding="utf-8")
        rec = gen.generate_document_draft(self.pid, "UAT_Web")
        ser = json.dumps(rec["version"]["content"])
        self.assertIn("Belum ada halaman pada laporan", ser)


class TestEvidenceTraceability(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pid = "EVP"
        self.pdir = _make_project(self.root, self.pid)
        _set_data_dir_for_test(self, self.root)
        self.pm = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.pm.start(); self.addCleanup(self.pm.stop)
        self.gm = patch.object(gen, "PROJECTS_DIR", self.root)
        self.gm.start(); self.addCleanup(self.gm.stop)
        self.em = patch.object(evidence_manager, "PROJECTS_DIR", self.root)
        self.em.start(); self.addCleanup(self.em.stop)

    def _authorize(self, target_url):
        """P5-2: execution requires a project-scoped authorization for target."""
        from datetime import datetime, timedelta, timezone
        from core import authorization_manager
        authorization_manager.create_authorization(
            project_id=self.pid, target_url=target_url,
            authorized_by="QA Manager", scope=["frontend", "read_only"],
            expires_at=(datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
        )

    def test_evidence_registration_and_hash(self):
        ss = self.pdir / "evidence" / "screenshots" / "x.png"
        ss.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 10)
        rec = register_evidence(
            project_id=self.pid, file_path=ss, evidence_type="screenshot",
            source="test_execution_engine", page_url="http://127.0.0.1:8000/",
            title="exec", metadata={"test_case_id": "TC-1", "execution_id": "EX-1"},
        )
        self.assertTrue(verify_evidence(self.pid, rec["evidence_id"]))
        evs = list_evidence(self.pid)
        self.assertEqual(len(evs), 1)
        self.assertEqual(evs[0]["metadata"]["test_case_id"], "TC-1")

    def test_evidence_project_isolation(self):
        other = _make_project(self.root, "OTHER")
        ss = self.pdir / "evidence" / "screenshots" / "x.png"
        ss.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 10)
        register_evidence(project_id=self.pid, file_path=ss, evidence_type="screenshot",
                          source="test_execution_engine", title="t")
        self.assertEqual(len(list_evidence("OTHER")), 0)

    def test_missing_evidence_file(self):
        ss = self.pdir / "evidence" / "screenshots" / "missing.png"
        ss.write_bytes(b"\x89PNG\r\n\x1a\n")
        rec = register_evidence(project_id=self.pid, file_path=ss, evidence_type="screenshot",
                                source="test_execution_engine", title="t")
        ss.unlink()
        self.assertFalse(verify_evidence(self.pid, rec["evidence_id"]))

    def test_execution_evidence_linkage_e2e(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import threading
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.send_header("Content-Type", "text/html")
                self.end_headers(); self.wfile.write(b"<title>H</title>")
            def log_message(self, *a): pass
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}/"
            self._authorize(base)
            tc = create_test_case(project_id=self.pid, title="P", automation_status="executable",
                                  projects_dir=self.root)
            # add a screenshot step
            from core.test_case_model import update_test_case
            tc2 = update_test_case(self.pid, tc.test_case_id, projects_dir=self.root,
                                   steps=[{"step_number": 1, "action": "navigate", "target": "/"},
                                          {"step_number": 2, "action": "screenshot", "target": ""}])
            set_test_case_review(self.pid, tc.test_case_id, "approved", reviewer="qa",
                                 projects_dir=self.root)
            run = create_test_run(self.pid, [tc.test_case_id], projects_dir=self.root)
            from core.path_safety import resolve_project_path
            profile_dir = resolve_project_path(self.pdir, "browser_profile")
            run = execute_test_run(self.pid, run.run_id, base, self.pdir,
                                   projects_dir=self.root, timeout_ms=5000,
                                   require_authorization=False, profile_dir=profile_dir)
            er = run.execution_results[0]
            self.assertTrue(er.get("evidence_ids"), "evidence_ids should not be empty")
            eid = er["evidence_ids"][0]
            self.assertTrue(verify_evidence(self.pid, eid))
            # UAT should reference it
            (self.pdir / "reports").mkdir(parents=True, exist_ok=True)
            (self.pdir / "reports" / "generic_uat.json").write_text(json.dumps({
                "project_id": self.pid, "inspection_type": "generic_uat",
                "result": {"status": "Passed", "pages": [
                    {"page_url": base, "http_status": 200, "status": "Passed", "component_summary": {}}
                ], "findings": []}
            }), encoding="utf-8")
            # also a test_run report is already saved? no; generate UAT from run via _latest_test_run
            # _latest_test_run reads reports of type test_run; save one
            from core.report_manager import save_inspection_report
            save_inspection_report(self.pid, "test_run", run.to_dict() if hasattr(run, "to_dict") else run.__dict__)
            rec = gen.generate_document_draft(self.pid, "UAT_Web")
            ser = json.dumps(rec["version"]["content"])
            self.assertIn(eid, ser)
        finally:
            srv.shutdown(); srv.server_close(); th.join(timeout=2)


class TestGuideDOCXExport(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pid = "GUIDE"
        self.pdir = _make_project(self.root, self.pid)
        _set_data_dir_for_test(self, self.root)
        self.pm = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.pm.start(); self.addCleanup(self.pm.stop)
        self.gm = patch.object(gen, "PROJECTS_DIR", self.root)
        self.gm.start(); self.addCleanup(self.gm.stop)
        self.em = patch.object(evidence_manager, "PROJECTS_DIR", self.root)
        self.em.start(); self.addCleanup(self.em.stop)
        (self.pdir / "reports" / "unified_qa.json").write_text(json.dumps({
            "project_id": self.pid, "inspection_type": "unified_qa",
            "result": {"website_discovery": {"pages": [
                {"url": "http://127.0.0.1:8000/", "title": "Home", "page_type": "homepage",
                 "http_status": 200, "status": "Passed", "component_counts": {"buttons": 2},
                 "internal_links": []}
            ]}}}), encoding="utf-8")

    def test_guide_generates_and_exports_docx(self):
        rec = gen.generate_document_draft(self.pid, "User_Guide_Web")
        self.assertEqual(rec["version"]["status"], "NEEDS_REVIEW")
        doc_id = rec["manifest"]["document_id"]
        ack = acknowledge_unverified(self.pid, doc_id, "qa", "checked")
        self.assertEqual(ack["version"].get("unverified_sections"), [])
        approved = approve_document(self.pid, doc_id)
        self.assertEqual(approved["version"]["status"], "APPROVED")
        docx = render_approved_docx(self.pid, doc_id)
        self.assertTrue(Path(docx).is_file())
        from docx import Document
        d = Document(docx)
        headings = [p.text for p in d.paragraphs if p.style.name.startswith("Heading")]
        self.assertTrue(any("Ringkasan Struktur" in h for h in headings))
        # content consistency: page url present
        full = "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(
            c.text for t in d.tables for r in t.rows for c in r.cells
        )
        self.assertIn("http://127.0.0.1:8000/", full)


class TestSafeBundle(unittest.TestCase):
    def test_bundle_excludes_forbidden(self):
        import tempfile
        root = Path(tempfile.mkdtemp())
        proj = root / "proj"
        (proj / "browser_profile" / "Default").mkdir(parents=True)
        (proj / "browser_profile" / "Default" / "Cookies").write_text("x")
        (proj / "authorization").mkdir(parents=True)
        (proj / "authorization" / "authorization.json").write_text('{"token":"abc"}')
        (proj / "evidence" / "screenshots").mkdir(parents=True)
        (proj / "evidence" / "screenshots" / "s.png").write_bytes(b"\x89PNG")
        (proj / "documentation").mkdir(parents=True)
        (proj / "documentation" / "doc.json").write_text('{"title":"Guide"}')
        out = root / "bundle.zip"
        result = build_bundle(proj, out)
        self.assertEqual(result["file_count"], 2)
        names = result["entries"]
        self.assertTrue(all("browser_profile" not in n for n in names))
        self.assertTrue(all("authorization" not in n for n in names))
        # verify no forbidden entries in zip
        import zipfile
        with zipfile.ZipFile(out) as z:
            for info in z.infolist():
                self.assertNotIn("browser_profile", info.filename)
                self.assertNotIn("authorization", info.filename)

    def test_bundle_detects_secret_content(self):
        import tempfile
        root = Path(tempfile.mkdtemp())
        proj = root / "proj"
        proj.mkdir()
        (proj / "notes.txt").write_text("password=hunter2")
        out = root / "bundle.zip"
        result = build_bundle(proj, out)
        self.assertEqual(result["file_count"], 0)


class TestIsolation(unittest.TestCase):
    """Regression: test data must never leak into the user's DataRoot."""

    def setUp(self):
        self.project_id = f"ISOTEST-{uuid.uuid4().hex[:8]}"

    def tearDown(self):
        # Hanya bersihkan project yang dibuat oleh test ini sendiri,
        # berada di bawah DataRoot sementara (PROJECTS_DIR).
        # Validasi containment sebelum cleanup; tolak symlink/junction dan root.
        project_dir = Path(project_manager.PROJECTS_DIR) / self.project_id
        if project_dir.exists():
            # Pastikan bukan symlink atau junction sebelum dihapus
            if project_dir.is_symlink() or getattr(project_dir, "is_junction", lambda: False)():
                return
            # Pastikan berada di bawah PROJECTS_DIR dan bukan root itself
            try:
                projects_root = Path(project_manager.PROJECTS_DIR).resolve()
                if str(project_dir.resolve()).startswith(str(projects_root)):
                    shutil.rmtree(project_dir)
            except Exception:
                pass

    def test_module_uses_isolated_dataroot(self):
        user_root = Path("C:/Users/ASUS/AI_QA_Assistant_Data")
        self.assertNotEqual(project_manager.PROJECTS_DIR, user_root / "projects")
        self.assertTrue("Temp" in str(project_manager.PROJECTS_DIR) or "tmp" in str(project_manager.PROJECTS_DIR).lower())

    def test_create_project_stays_in_tmp(self):
        project_manager.create_project(
            self.project_id, "Iso", "http://127.0.0.1:8000/", ""
        )
        user_proj = Path("C:/Users/ASUS/AI_QA_Assistant_Data/projects") / self.project_id
        self.assertFalse(user_proj.exists())


if __name__ == "__main__":
    unittest.main()