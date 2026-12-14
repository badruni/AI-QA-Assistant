"""Test Run Manager (Checkpoint U4).

Manages TestRun lifecycle, persistence, and report integration.
Reuse Test Case Model (U1), Test Execution Engine (U3), Evidence, Report.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from core.path_safety import resolve_project_directory
from core.project_manager import validate_project_id, get_client
from core.test_case_model import TestCase, ReviewStatus, get_test_case, list_test_cases
from core.test_execution_engine import execute_test_case, TestExecutionResult
from core.security import sanitize_text
from core.data_paths import PROJECTS_DIR, get_projects_dir


def _is_windows():
    return sys.platform == "win32"


_THREAD_LOCK = threading.Lock()


def _runs_dir(project_dir: Path) -> Path:
    d = Path(project_dir) / "qa_tests" / "runs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _sequence_path(project_dir: Path) -> Path:
    return Path(project_dir) / "qa_tests" / "run_sequence.json"


def _run_path(project_dir: Path, run_id: str) -> Path:
    return _runs_dir(project_dir) / f"{run_id}.json"


def _lock_path(project_dir: Path) -> Path:
    return Path(project_dir) / "qa_tests" / ".run.lock"


class FileLock:
    def __init__(self, project_dir: Path, timeout: float = 10.0):
        self.project_dir = Path(project_dir)
        self.timeout = timeout
        self._fd = None
        self._path = _lock_path(self.project_dir)

    def __enter__(self):
        (self.project_dir / "qa_tests").mkdir(parents=True, exist_ok=True)
        _THREAD_LOCK.acquire()
        deadline = time.monotonic() + self.timeout
        self._fd = os.open(str(self._path), os.O_RDWR | os.O_CREAT, 0o644)
        try:
            if os.fstat(self._fd).st_size == 0:
                os.write(self._fd, b"\x00")
                os.fsync(self._fd)
        except OSError:
            pass
        os.lseek(self._fd, 0, os.SEEK_SET)
        while True:
            try:
                if _is_windows():
                    import msvcrt
                    msvcrt.locking(self._fd, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self._fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except (OSError, IOError):
                if time.monotonic() >= deadline:
                    try:
                        os.close(self._fd)
                    except OSError:
                        pass
                    self._fd = None
                    _THREAD_LOCK.release()
                    raise TimeoutError("Tidak dapat memperoleh lock test run.")
                time.sleep(0.01)

    def __exit__(self, exc_type, exc, tb):
        if self._fd is not None:
            try:
                if _is_windows():
                    import msvcrt
                    os.lseek(self._fd, 0, os.SEEK_SET)
                    msvcrt.locking(self._fd, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self._fd, fcntl.LOCK_UN)
            except (OSError, IOError):
                pass
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None
        try:
            _THREAD_LOCK.release()
        except RuntimeError:
            pass
        return False


def _atomic_write(path: Path, payload: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp_", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _load_sequence(project_dir: Path) -> int:
    p = _sequence_path(project_dir)
    if not p.exists():
        return 0
    try:
        with p.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("File sequence test run rusak.") from exc
    if not isinstance(data, dict) or "next" not in data:
        raise ValueError("Struktur sequence test run tidak valid.")
    val = data["next"]
    if isinstance(val, bool) or not isinstance(val, int) or val < 0:
        raise ValueError("Nilai sequence test run tidak valid.")
    return val


def _save_sequence(project_dir: Path, value: int) -> None:
    _atomic_write(_sequence_path(project_dir), {"next": value, "updated_at": datetime.now(timezone.utc).isoformat()})


@dataclass
class TestRun:
    run_id: str
    project_id: str
    started_at: str
    finished_at: str
    status: str
    test_case_ids: tuple = field(default_factory=tuple)
    execution_results: tuple = field(default_factory=tuple)
    summary: dict = field(default_factory=dict)
    report_path: str = ""
    blocked_reason: str = ""

    def to_dict(self):
        return {
            "run_id": self.run_id,
            "project_id": self.project_id,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "status": self.status,
            "test_case_ids": list(self.test_case_ids),
            "execution_results": list(self.execution_results),
            "summary": self.summary,
            "report_path": self.report_path,
            "blocked_reason": self.blocked_reason,
        }

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("TestRun data harus berupa dictionary.")
        required = ("run_id", "project_id", "started_at", "finished_at", "status")
        for key in required:
            if key not in data:
                raise ValueError(f"Field wajib hilang: {key}")
        return cls(
            run_id=data["run_id"],
            project_id=data["project_id"],
            started_at=data["started_at"],
            finished_at=data["finished_at"],
            status=data["status"],
            test_case_ids=tuple(data.get("test_case_ids") or ()),
            execution_results=tuple(data.get("execution_results") or ()),
            summary=data.get("summary") or {},
            report_path=data.get("report_path") or "",
            blocked_reason=data.get("blocked_reason") or "",
        )


def _new_run_id(project_dir: Path, project_id: str) -> str:
    with FileLock(project_dir):
        current = _load_sequence(project_dir)
        nxt = current + 1
        _save_sequence(project_dir, nxt)
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"RUN-{project_id}-{date_part}-{nxt:04d}"


def create_test_run(project_id, test_case_ids, projects_dir=None, client_id=None):
    validate_project_id(project_id)
    if client_id is not None:
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)
    run_id = _new_run_id(project_dir, project_id)
    now = datetime.now(timezone.utc).isoformat()
    run = TestRun(
        run_id=run_id,
        project_id=project_id,
        started_at=now,
        finished_at=now,
        status="running",
        test_case_ids=tuple(test_case_ids or ()),
        execution_results=(),
        summary={},
        report_path="",
    )
    _save_run(project_dir, run)
    return run


def _save_run(project_dir: Path, run: TestRun):
    run_path = _run_path(project_dir, run.run_id)
    with FileLock(project_dir):
        _atomic_write(run_path, run.to_dict())


def get_test_run(project_id, run_id, projects_dir=None, client_id=None):
    if client_id is not None:
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)
    run_path = _run_path(project_dir, run_id)
    if not run_path.is_file():
        return None
    try:
        with run_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return None
    return TestRun.from_dict(data)


def list_test_runs(project_id, projects_dir=None, client_id=None):
    if client_id is not None:
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)
    runs_dir = _runs_dir(project_dir)
    runs = []
    for p in sorted(runs_dir.glob("*.json")):
        try:
            with p.open("r", encoding="utf-8") as f:
                data = json.load(f)
            runs.append(TestRun.from_dict(data))
        except (OSError, json.JSONDecodeError, ValueError):
            continue
    return tuple(runs)


def _summarize_results(results):
    summary = {"total": 0, "passed": 0, "failed": 0, "blocked": 0, "skipped": 0, "needs_review": 0}
    for r in results:
        status = r.get("status") if isinstance(r, dict) else getattr(r, "status", None)
        summary["total"] += 1
        if status in summary:
            summary[status] += 1
        else:
            summary["skipped"] += 1
    return summary


def _run_status(summary):
    if summary.get("blocked", 0) > 0:
        return "blocked"
    if summary.get("failed", 0) > 0:
        return "failed"
    if summary.get("needs_review", 0) > 0 or summary.get("skipped", 0) > 0:
        return "completed_with_warnings"
    return "passed"


def execute_test_run(
    project_id,
    run_id,
    base_url,
    project_dir,
    timeout_ms=30000,
    max_steps=100,
    controller=None,
    progress=None,
    projects_dir=None,
    save_report=False,
    require_authorization=True,
    require_approval=True,
    profile_dir=None,
    headless=True,
    client_id=None,
):
    if client_id is not None:
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    base_dir = Path(projects_dir) if projects_dir is not None else (Path(project_dir).parent if project_dir else PROJECTS_DIR)
    project_dir = Path(project_dir)
    run = get_test_run(project_id, run_id, projects_dir=base_dir)
    if run is None:
        raise ValueError("Test run tidak ditemukan.")

    now = datetime.now(timezone.utc).isoformat()

    # Fail closed before any network request. An invalid or missing
    # authorization never produces execution results.
    if require_authorization:
        from core.authorization_manager import validate_authorization
        try:
            allowed, reason = validate_authorization(
                project_id, base_url, required_scope=["frontend", "read_only"],
                client_id=client_id,
            )
        except Exception:
            allowed, reason = False, "authorization_check_failed"
        if not allowed:
            blocked = TestRun(
                run_id=run.run_id,
                project_id=run.project_id,
                started_at=run.started_at,
                finished_at=now,
                status="blocked",
                test_case_ids=run.test_case_ids,
                execution_results=(),
                summary=_summarize_results([]),
                report_path="",
                blocked_reason=sanitize_text(str(reason or "authorization_invalid")),
            )
            _save_run(project_dir, blocked)
            return blocked

    from core.request_safety import RequestSafetyController
    controller = controller or RequestSafetyController(
        max_requests_per_minute=10,
        stop_after_consecutive_403=3,
    )

    test_cases = []
    for tc_id in run.test_case_ids:
        tc = get_test_case(project_id, tc_id, projects_dir=base_dir)
        if tc is not None:
            test_cases.append(tc)

    results = []
    for tc in test_cases:
        if require_approval and tc.review_status != ReviewStatus.APPROVED:
            # A scenario that has not been explicitly approved by a reviewer is
            # never executed, regardless of its automation capability.
            skipped_result = {
                "execution_id": f"SKIPPED-{tc.test_case_id}",
                "test_case_id": tc.test_case_id,
                "project_id": project_id,
                "status": "skipped",
                "started_at": now,
                "finished_at": now,
                "actual_result": (
                    "Test case tidak dieksekusi: belum disetujui reviewer "
                    f"(review_status={tc.review_status.value})."
                ),
                "error_summary": "",
                "evidence_ids": [],
                "executed_steps": [],
                "skipped_steps": [],
            }
            results.append(skipped_result)
            continue
        if tc.automation_status.value not in ("executable",):
            # skip non-executable
            skipped_result = {
                "execution_id": f"SKIPPED-{tc.test_case_id}",
                "test_case_id": tc.test_case_id,
                "project_id": project_id,
                "status": "skipped",
                "started_at": now,
                "finished_at": now,
                "actual_result": "Test case tidak dieksekusi (automation_status bukan executable).",
                "error_summary": "",
                "evidence_ids": [],
                "executed_steps": [],
                "skipped_steps": [],
            }
            results.append(skipped_result)
            continue
        try:
            er = execute_test_case(
                tc, base_url, project_dir,
                timeout_ms=timeout_ms, max_steps=max_steps,
                controller=controller, progress=progress,
                profile_dir=profile_dir, headless=headless,
            )
            results.append(er.to_dict() if hasattr(er, "to_dict") else _exec_to_dict(er))
        except Exception as exc:
            results.append({
                "execution_id": f"ERROR-{tc.test_case_id}",
                "test_case_id": tc.test_case_id,
                "project_id": project_id,
                "status": "failed",
                "started_at": now,
                "finished_at": now,
                "actual_result": "Eksekusi gagal.",
                "error_summary": sanitize_text(str(exc)),
                "evidence_ids": [],
                "executed_steps": [],
                "skipped_steps": [],
            })

    summary = _summarize_results(results)
    status = _run_status(summary)
    now = datetime.now(timezone.utc).isoformat()
    updated = TestRun(
        run_id=run.run_id,
        project_id=run.project_id,
        started_at=run.started_at,
        finished_at=now,
        status=status,
        test_case_ids=run.test_case_ids,
        execution_results=tuple(results),
        summary=summary,
        report_path=run.report_path,
    )

    # persist
    _save_run(project_dir, updated)

    # report integration (optional)
    if save_report:
        try:
            from core.report_manager import save_inspection_report
            report_path = save_inspection_report(
                project_id, "test_run", updated.to_dict(),
                client_id=client_id,
            )
            updated = TestRun(
                run_id=updated.run_id,
                project_id=updated.project_id,
                started_at=updated.started_at,
                finished_at=updated.finished_at,
                status=updated.status,
                test_case_ids=updated.test_case_ids,
                execution_results=updated.execution_results,
                summary=updated.summary,
                report_path=str(report_path),
            )
            _save_run(project_dir, updated)
        except Exception:
            pass

    return updated


def _exec_to_dict(er):
    return {
        "execution_id": er.execution_id,
        "test_case_id": er.test_case_id,
        "project_id": er.project_id,
        "status": er.status,
        "started_at": er.started_at,
        "finished_at": er.finished_at,
        "actual_result": er.actual_result,
        "error_summary": er.error_summary,
        "evidence_ids": list(er.evidence_ids),
        "executed_steps": [s.__dict__ if hasattr(s, "__dict__") else s for s in er.executed_steps],
        "skipped_steps": list(er.skipped_steps),
    }


def get_test_run_summary(run):
    if isinstance(run, TestRun):
        return run.summary
    if isinstance(run, dict):
        return run.get("summary", {})
    return {}