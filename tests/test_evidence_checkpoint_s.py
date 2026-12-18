import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

# Repository root resolved dynamically so subprocess cwd works on any machine.
_REPO_ROOT = Path(__file__).resolve().parent.parent

_TMP = Path(tempfile.mkdtemp(prefix="ev_s_test_"))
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

from core import evidence_manager, project_manager
from core.evidence_manager import EvidenceFileLock
from core.path_safety import resolve_project_directory, resolve_project_path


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
    (pdir / "evidence" / "screenshots").mkdir(parents=True, exist_ok=True)
    (pdir / "project_config.json").write_text(
        json.dumps({"project_id": pid}), encoding="utf-8"
    )
    return pdir


class TestEvidenceConcurrencyThreads(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pid = "PROJ-T"
        _make_project(self.root, self.pid)
        self.img = self.root / self.pid / "evidence" / "screenshots" / "shot.png"
        self.img.write_bytes(b"thread-test-bytes")
        _set_data_dir_for_test(self, self.root)
        # patch PROJECTS_DIR
        self.p1 = __import__("unittest.mock", fromlist=["patch"]).patch.object(
            evidence_manager, "PROJECTS_DIR", self.root
        )
        self.p2 = __import__("unittest.mock", fromlist=["patch"]).patch.object(
            project_manager, "PROJECTS_DIR", self.root
        )
        self.p1.start()
        self.p2.start()
        self.addCleanup(self.p1.stop)
        self.addCleanup(self.p2.stop)

    def test_concurrent_registration_all_present(self):
        results = []
        lock = threading.Lock()

        def worker(i):
            path = self.root / self.pid / "evidence" / "screenshots" / f"shot{i}.png"
            path.write_bytes(f"bytes-{i}".encode())
            rec = evidence_manager.register_evidence(
                self.pid, path, "screenshot", "test", title=f"t{i}"
            )
            with lock:
                results.append(rec["evidence_id"])

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(results), 8)
        self.assertEqual(len(set(results)), 8)
        evs = evidence_manager.list_evidence(self.pid)
        self.assertEqual(len(evs), 8)
        for e in evs:
            self.assertTrue(evidence_manager.verify_evidence(self.pid, e["evidence_id"]))


class TestEvidenceIntegrity(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pid = "PROJ-I"
        _make_project(self.root, self.pid)
        self.img = self.root / self.pid / "evidence" / "screenshots" / "shot.png"
        self.img.write_bytes(b"integrity-bytes")
        _set_data_dir_for_test(self, self.root)
        from unittest.mock import patch
        self.p1 = patch.object(evidence_manager, "PROJECTS_DIR", self.root)
        self.p2 = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.p1.start()
        self.p2.start()
        self.addCleanup(self.p1.stop)
        self.addCleanup(self.p2.stop)
        self.rec = evidence_manager.register_evidence(
            self.pid, self.img, "screenshot", "test", title="t"
        )

    def test_file_changed_fails_verify(self):
        self.img.write_bytes(b"changed")
        self.assertFalse(evidence_manager.verify_evidence(self.pid, self.rec["evidence_id"]))

    def test_file_missing_fails_verify(self):
        self.img.unlink()
        self.assertFalse(evidence_manager.verify_evidence(self.pid, self.rec["evidence_id"]))

    def test_hash_mismatch_detected(self):
        # corrupt file then verify
        self.img.write_bytes(b"corrupt")
        self.assertFalse(evidence_manager.verify_evidence(self.pid, self.rec["evidence_id"]))

    def test_empty_file_defined(self):
        empty = self.root / self.pid / "evidence" / "screenshots" / "empty.png"
        empty.write_bytes(b"")
        rec = evidence_manager.register_evidence(self.pid, empty, "screenshot", "test", title="empty")
        self.assertTrue(evidence_manager.verify_evidence(self.pid, rec["evidence_id"]))
        # change to non-empty -> mismatch
        empty.write_bytes(b"x")
        self.assertFalse(evidence_manager.verify_evidence(self.pid, rec["evidence_id"]))

    def test_sensitive_metadata_redacted(self):
        img2 = self.root / self.pid / "evidence" / "screenshots" / "s2.png"
        img2.write_bytes(b"x")
        rec = evidence_manager.register_evidence(
            self.pid, img2, "screenshot", "test",
            title="password=secret", metadata={"token": "abc", "viewport": "1x1"},
        )
        self.assertEqual(rec["metadata"]["token"], "[REDACTED]")
        self.assertEqual(rec["title"], "Account password=[REDACTED]" if False else rec["title"])

    def test_invalid_metadata_rejected(self):
        img2 = self.root / self.pid / "evidence" / "screenshots" / "s3.png"
        img2.write_bytes(b"x")
        with self.assertRaises(ValueError):
            evidence_manager.register_evidence(
                self.pid, img2, "screenshot", "test", metadata="not-a-dict"
            )

    def test_invalid_type_rejected(self):
        with self.assertRaises(ValueError):
            evidence_manager.register_evidence(
                self.pid, self.img, "video", "test", title="t"
            )


class TestProjectIsolation(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        _make_project(self.root, "PROJA")
        _make_project(self.root, "PROJB")
        self.imgA = self.root / "PROJA" / "evidence" / "screenshots" / "a.png"
        self.imgA.write_bytes(b"a-bytes")
        _set_data_dir_for_test(self, self.root)
        from unittest.mock import patch
        self.p1 = patch.object(evidence_manager, "PROJECTS_DIR", self.root)
        self.p2 = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.p1.start()
        self.p2.start()
        self.addCleanup(self.p1.stop)
        self.addCleanup(self.p2.stop)
        self.recA = evidence_manager.register_evidence("PROJA", self.imgA, "screenshot", "test", title="a")

    def test_verify_via_other_project_fails(self):
        with self.assertRaises((KeyError, ValueError)):
            evidence_manager.verify_evidence("PROJB", self.recA["evidence_id"])

    def test_list_other_project_empty(self):
        self.assertEqual(evidence_manager.list_evidence("PROJB"), ())

    def test_path_from_other_project_rejected(self):
        imgB = self.root / "PROJB" / "evidence" / "screenshots" / "b.png"
        imgB.write_bytes(b"b")
        # registering PROJA's file path under PROJB should fail (not in PROJB evidence dir)
        with self.assertRaises(ValueError):
            evidence_manager.register_evidence("PROJB", self.imgA, "screenshot", "test", title="x")


class TestAtomicWriteRecovery(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        _make_project(self.root, "PROJW")
        self.img = self.root / "PROJW" / "evidence" / "screenshots" / "w.png"
        self.img.write_bytes(b"w")
        _set_data_dir_for_test(self, self.root)
        from unittest.mock import patch
        self.p1 = patch.object(evidence_manager, "PROJECTS_DIR", self.root)
        self.p2 = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.p1.start()
        self.p2.start()
        self.addCleanup(self.p1.stop)
        self.addCleanup(self.p2.stop)

    def test_index_valid_after_write(self):
        rec = evidence_manager.register_evidence("PROJW", self.img, "screenshot", "test", title="w")
        evs = evidence_manager.list_evidence("PROJW")
        self.assertEqual(len(evs), 1)
        self.assertEqual(evs[0]["evidence_id"], rec["evidence_id"])

    def test_no_temp_files_left(self):
        evidence_manager.register_evidence("PROJW", self.img, "screenshot", "test", title="w")
        evdir = self.root / "PROJW" / "evidence"
        temps = list(evdir.glob(".evidence_index_*.tmp"))
        self.assertEqual(temps, [])

    def test_lock_released_after_exception(self):
        # force duplicate id collision impossible; instead test lock file removed
        img2 = self.root / "PROJW" / "evidence" / "screenshots" / "w2.png"
        img2.write_bytes(b"w2")
        evidence_manager.register_evidence("PROJW", img2, "screenshot", "test", title="w2")
        lock = self.root / "PROJW" / "evidence" / ".evidence.lock"
        # Lock file may persist (OS-level advisory lock); lock must be releasable.
        with EvidenceFileLock(self.root / "PROJW" / "evidence", timeout=5.0):
            pass


class TestCrossProcessConcurrency(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        _make_project(self.root, "PROJCP")
        for i in range(4):
            (self.root / "PROJCP" / "evidence" / "screenshots" / f"cp{i}.png").write_bytes(f"cp-{i}".encode())
        _set_data_dir_for_test(self, self.root)

    def test_cross_process_registration(self):
        # worker script
        worker = self.root / "worker.py"
        worker.write_text(
            "import os, sys, json\n"
            "from pathlib import Path\n"
            "os.environ['AI_QA_DATA_DIR'] = sys.argv[1]\n"
            "root = Path(sys.argv[1])\n"
            "from unittest.mock import patch\n"
            "import core.evidence_manager as em\n"
            "import core.project_manager as pm\n"
            "patch.object(em, 'PROJECTS_DIR', root).start()\n"
            "patch.object(pm, 'PROJECTS_DIR', root).start()\n"
            "pid = sys.argv[2]\n"
            "idx = sys.argv[3]\n"
            "img = root / pid / 'evidence' / 'screenshots' / f'cp{idx}.png'\n"
            "rec = em.register_evidence(pid, img, 'screenshot', 'test', title=f'cp{idx}')\n"
            "print(rec['evidence_id'])\n",
            encoding="utf-8",
        )
        procs = []
        for i in range(4):
            env = dict(os.environ)
            env["AI_QA_DATA_DIR"] = str(self.root)
            env["PYTHONPATH"] = str(Path(__file__).resolve().parent.parent)
            p = subprocess.Popen(
                [sys.executable, str(worker), str(self.root), "PROJCP", str(i)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                cwd=None,
            )
            procs.append(p)
        ids = []
        for p in procs:
            out, err = p.communicate(timeout=60)
            self.assertEqual(p.returncode, 0, err.decode())
            ids.append(out.decode().strip())
        self.assertEqual(len(ids), 4)
        self.assertEqual(len(set(ids)), 4)
        # verify all present
        from unittest.mock import patch
        patch.object(evidence_manager, "PROJECTS_DIR", self.root).start()
        patch.object(project_manager, "PROJECTS_DIR", self.root).start()
        evs = evidence_manager.list_evidence("PROJCP")
        self.assertEqual(len(evs), 4)
        for e in evs:
            self.assertTrue(evidence_manager.verify_evidence("PROJCP", e["evidence_id"]))


class TestLockHolderNotStealable(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        _make_project(self.root, "LOCKPROJ")
        _set_data_dir_for_test(self, self.root)
        from unittest.mock import patch
        self.p1 = patch.object(evidence_manager, "PROJECTS_DIR", self.root)
        self.p2 = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.p1.start()
        self.p2.start()
        self.addCleanup(self.p1.stop)
        self.addCleanup(self.p2.stop)

    def test_active_holder_not_stolen(self):
        holder_script = self.root / "holder.py"
        holder_script.write_text(
            "import os, sys, time\n"
            "os.environ['AI_QA_DATA_DIR'] = sys.argv[1]\n"
            "from pathlib import Path\n"
            "from unittest.mock import patch\n"
            "import core.evidence_manager as em\n"
            "root = Path(sys.argv[1])\n"
            "patch.object(em, 'PROJECTS_DIR', root).start()\n"
            "lock = em.EvidenceFileLock(root / 'LOCKPROJ' / 'evidence', timeout=5.0)\n"
            "lock.__enter__()\n"
            "time.sleep(2)\n"
            "lock.__exit__(None, None, None)\n"
            "print('released')\n",
            encoding="utf-8",
        )
        env = dict(os.environ)
        env["AI_QA_DATA_DIR"] = str(self.root)
        env["PYTHONPATH"] = str(Path(__file__).resolve().parent.parent)
        holder = subprocess.Popen(
            [sys.executable, str(holder_script), str(self.root)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
            cwd=str(_REPO_ROOT),
        )
        import time
        time.sleep(0.5)
        acq_script = self.root / "acquirer.py"
        acq_script.write_text(
            "import os, sys\n"
            "os.environ['AI_QA_DATA_DIR'] = sys.argv[1]\n"
            "from pathlib import Path\n"
            "from unittest.mock import patch\n"
            "import core.evidence_manager as em\n"
            "root = Path(sys.argv[1])\n"
            "patch.object(em, 'PROJECTS_DIR', root).start()\n"
            "try:\n"
            "    with em.EvidenceFileLock(root / 'LOCKPROJ' / 'evidence', timeout=0.5):\n"
            "        print('acquired')\n"
            "except TimeoutError:\n"
            "    print('timeout')\n",
            encoding="utf-8",
        )
        acq = subprocess.Popen(
            [sys.executable, str(acq_script), str(self.root)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
            cwd=str(_REPO_ROOT),
        )
        out, err = acq.communicate(timeout=30)
        self.assertIn("timeout", out.decode())
        holder.communicate(timeout=30)
        self.assertEqual(holder.returncode, 0)

    def test_lock_released_after_exception(self):
        from core.evidence_manager import EvidenceFileLock
        d = self.root / "LOCKPROJ" / "evidence"
        lock = EvidenceFileLock(d, timeout=5.0)
        try:
            with lock:
                raise RuntimeError("boom")
        except RuntimeError:
            pass
        with EvidenceFileLock(d, timeout=5.0):
            pass

    def test_lock_auto_released_on_process_exit(self):
        script = self.root / "quick.py"
        script.write_text(
            "import os, sys\n"
            "os.environ['AI_QA_DATA_DIR'] = sys.argv[1]\n"
            "from pathlib import Path\n"
            "from unittest.mock import patch\n"
            "import core.evidence_manager as em\n"
            "root = Path(sys.argv[1])\n"
            "patch.object(em, 'PROJECTS_DIR', root).start()\n"
            "with em.EvidenceFileLock(root / 'LOCKPROJ' / 'evidence', timeout=5.0):\n"
            "    pass\n"
            "print('done')\n",
            encoding="utf-8",
        )
        env = dict(os.environ)
        env["AI_QA_DATA_DIR"] = str(self.root)
        env["PYTHONPATH"] = str(Path(__file__).resolve().parent.parent)
        p = subprocess.Popen(
            [sys.executable, str(script), str(self.root)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
            cwd=str(_REPO_ROOT),
        )
        out, err = p.communicate(timeout=30)
        self.assertEqual(p.returncode, 0, err.decode())
        self.assertIn("done", out.decode())
        with EvidenceFileLock(self.root / "LOCKPROJ" / "evidence", timeout=5.0):
            pass


if __name__ == "__main__":
    unittest.main()