"""Project-scoped Test Case model, storage, and CRUD.

Foundation for QA Test Management (Checkpoint U1). Standard library only.
Reuse patterns from core/findings.py and core/evidence_manager.py.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import threading
import time
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Iterable, Optional
from urllib.parse import urlsplit

from core.path_safety import resolve_project_directory
from core.project_manager import validate_project_id, get_client
from core.security import sanitize_text, sanitize_url
from core.data_paths import PROJECTS_DIR, get_projects_dir


def _is_windows():
    return sys.platform == "win32"


_TEST_CASE_ID_PATTERN = None  # set after class? use function


def _validate_project_id(project_id):
    return validate_project_id(project_id)


class TestCaseCategory(str, Enum):
    PAGE_LOAD = "page_load"
    NAVIGATION = "navigation"
    LINK_CHECK = "link_check"
    IMAGE_CHECK = "image_check"
    FORM_STRUCTURE = "form_structure"
    UI_COMPONENT = "ui_component"
    RESPONSIVE = "responsive"
    ACCESSIBILITY = "accessibility"
    AUTHENTICATION = "authentication"
    SECURITY = "security"
    OTHER = "other"


class AutomationStatus(str, Enum):
    EXECUTABLE = "executable"
    NEEDS_REVIEW = "needs_review"
    UNSUPPORTED = "unsupported"


class ReviewStatus(str, Enum):
    """Human review decision, separate from the automation capability."""

    NEEDS_REVIEW = "needs_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class GeneratedBy(str, Enum):
    RULE_BASED = "rule_based"
    AI = "ai"
    MANUAL = "manual"


class Confidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TestStepAction(str, Enum):
    NAVIGATE = "navigate"
    CLICK = "click"
    FILL = "fill"
    ASSERT_VISIBLE = "assert_visible"
    ASSERT_TEXT = "assert_text"
    SCREENSHOT = "screenshot"
    WAIT = "wait"
    INSPECT = "inspect"
    CUSTOM = "custom"


# Actions that a human reviewer may grant executable status to. This mirrors
# core.test_execution_engine._READ_ONLY_ACTIONS; a regression test enforces
# that both sets stay identical so promotion can never whitelist a
# state-changing action.
PROMOTABLE_ACTIONS = frozenset({
    TestStepAction.NAVIGATE.value,
    TestStepAction.ASSERT_VISIBLE.value,
    TestStepAction.ASSERT_TEXT.value,
    TestStepAction.SCREENSHOT.value,
    TestStepAction.WAIT.value,
    TestStepAction.INSPECT.value,
})


def _coerce_enum(enum_cls, value):
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        try:
            return enum_cls(value)
        except ValueError as exc:
            raise ValueError(f"Nilai tidak valid untuk {enum_cls.__name__}: {value!r}") from exc
    raise ValueError(f"Nilai tidak valid untuk {enum_cls.__name__}: {value!r}")


@dataclass(frozen=True)
class TestStep:
    step_number: int
    action: TestStepAction
    target: str = ""
    value: str = ""
    expected: str = ""

    def __post_init__(self):
        object.__setattr__(self, "action", _coerce_enum(TestStepAction, self.action))
        if isinstance(self.step_number, bool) or not isinstance(self.step_number, int) or self.step_number < 1:
            raise ValueError("step_number harus bilangan bulat >= 1.")
        object.__setattr__(self, "target", sanitize_text(self.target or ""))
        object.__setattr__(self, "value", sanitize_text(self.value or ""))
        object.__setattr__(self, "expected", sanitize_text(self.expected or ""))

    def to_dict(self):
        return {
            "step_number": self.step_number,
            "action": self.action.value,
            "target": self.target,
            "value": self.value,
            "expected": self.expected,
        }

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("TestStep data harus berupa dictionary.")
        if "step_number" not in data or "action" not in data:
            raise ValueError("Field wajib TestStep hilang.")
        return cls(
            step_number=data["step_number"],
            action=data["action"],
            target=data.get("target", ""),
            value=data.get("value", ""),
            expected=data.get("expected", ""),
        )


_TEST_CASE_ID_RE = None
import re
_TEST_CASE_ID_PATTERN = re.compile(r"^TC-[A-Za-z0-9_-]+-\d{8}-\d{4,}$")


@dataclass(frozen=True)
class TestCase:
    test_case_id: str
    project_id: str
    title: str
    description: str = ""
    category: TestCaseCategory = TestCaseCategory.OTHER
    source_pages: tuple = ()
    preconditions: tuple = ()
    steps: tuple = ()
    expected_result: str = ""
    automation_status: AutomationStatus = AutomationStatus.NEEDS_REVIEW
    review_status: ReviewStatus = ReviewStatus.NEEDS_REVIEW
    reviewed_by: str = ""
    reviewed_at: str = ""
    review_note: str = ""
    generated_by: GeneratedBy = GeneratedBy.MANUAL
    confidence: Confidence = Confidence.MEDIUM
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self):
        validate_project_id(self.project_id)
        if not isinstance(self.test_case_id, str) or not self.test_case_id.strip():
            raise ValueError("test_case_id wajib berupa teks non-kosong.")
        if not _TEST_CASE_ID_PATTERN.fullmatch(self.test_case_id.strip()):
            raise ValueError("Format test_case_id tidak valid.")
        object.__setattr__(self, "test_case_id", self.test_case_id.strip())

        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("title wajib berupa teks non-kosong.")

        object.__setattr__(self, "category", _coerce_enum(TestCaseCategory, self.category))
        object.__setattr__(self, "automation_status", _coerce_enum(AutomationStatus, self.automation_status))
        object.__setattr__(self, "review_status", _coerce_enum(ReviewStatus, self.review_status))
        object.__setattr__(self, "generated_by", _coerce_enum(GeneratedBy, self.generated_by))
        object.__setattr__(self, "confidence", _coerce_enum(Confidence, self.confidence))

        object.__setattr__(self, "title", sanitize_text(self.title.strip()))
        object.__setattr__(self, "description", sanitize_text(self.description or ""))
        object.__setattr__(self, "expected_result", sanitize_text(self.expected_result or ""))
        object.__setattr__(self, "reviewed_by", sanitize_text(str(self.reviewed_by or ""))[:80])
        object.__setattr__(self, "review_note", sanitize_text(str(self.review_note or ""))[:500])
        if not isinstance(self.reviewed_at, str):
            raise ValueError("reviewed_at harus berupa teks.")

        # source_pages: tuple of sanitized URLs
        if not isinstance(self.source_pages, (tuple, list)):
            raise ValueError("source_pages harus berupa tuple atau list.")
        sp = []
        for u in self.source_pages:
            if not isinstance(u, str):
                raise ValueError("source_pages harus berisi teks.")
            sp.append(sanitize_url(u) if u.strip() else "")
        object.__setattr__(self, "source_pages", tuple(sp))

        # preconditions
        if not isinstance(self.preconditions, (tuple, list)):
            raise ValueError("preconditions harus berupa tuple atau list.")
        object.__setattr__(self, "preconditions", tuple(sanitize_text(str(x)) for x in self.preconditions))

        # steps
        if not isinstance(self.steps, (tuple, list)):
            raise ValueError("steps harus berupa tuple atau list.")
        steps = []
        for s in self.steps:
            if isinstance(s, TestStep):
                steps.append(s)
            elif isinstance(s, dict):
                steps.append(TestStep.from_dict(s))
            else:
                raise ValueError("steps harus berisi TestStep atau dict.")
        object.__setattr__(self, "steps", tuple(steps))

        if not isinstance(self.created_at, str):
            raise ValueError("created_at harus berupa teks.")
        if not isinstance(self.updated_at, str):
            raise ValueError("updated_at harus berupa teks.")

    def to_dict(self):
        return {
            "test_case_id": self.test_case_id,
            "project_id": self.project_id,
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "source_pages": list(self.source_pages),
            "preconditions": list(self.preconditions),
            "steps": [s.to_dict() for s in self.steps],
            "expected_result": self.expected_result,
            "automation_status": self.automation_status.value,
            "review_status": self.review_status.value,
            "reviewed_by": self.reviewed_by,
            "reviewed_at": self.reviewed_at,
            "review_note": self.review_note,
            "generated_by": self.generated_by.value,
            "confidence": self.confidence.value,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("TestCase data harus berupa dictionary.")
        required = ("test_case_id", "project_id", "title")
        for key in required:
            if key not in data:
                raise ValueError(f"Field wajib hilang: {key}")
        return cls(
            test_case_id=data["test_case_id"],
            project_id=data["project_id"],
            title=data["title"],
            description=data.get("description", ""),
            category=data.get("category", "other"),
            source_pages=tuple(data.get("source_pages") or ()),
            preconditions=tuple(data.get("preconditions") or ()),
            steps=tuple(data.get("steps") or ()),
            expected_result=data.get("expected_result", ""),
            automation_status=data.get("automation_status", "needs_review"),
            review_status=data.get("review_status", "needs_review"),
            reviewed_by=data.get("reviewed_by", ""),
            reviewed_at=data.get("reviewed_at", ""),
            review_note=data.get("review_note", ""),
            generated_by=data.get("generated_by", "manual"),
            confidence=data.get("confidence", "medium"),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
        )


# ---------------------------------------------------------------------------
# Storage helpers
# ---------------------------------------------------------------------------

_THREAD_LOCK = threading.Lock()


def _is_windows():
    return sys.platform == "win32"


def _qa_tests_dir(project_dir: Path) -> Path:
    d = Path(project_dir) / "qa_tests"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _sequence_path(project_dir: Path) -> Path:
    return _qa_tests_dir(project_dir) / "sequence.json"


def _test_cases_path(project_dir: Path) -> Path:
    return _qa_tests_dir(project_dir) / "test_cases.json"


def _lock_path(project_dir: Path) -> Path:
    return _qa_tests_dir(project_dir) / ".lock"


class FileLock:
    def __init__(self, project_dir: Path, timeout: float = 10.0):
        self.project_dir = Path(project_dir)
        self.timeout = timeout
        self._fd = None
        self._path = _lock_path(self.project_dir)

    def __enter__(self):
        _qa_tests_dir(self.project_dir)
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
                    raise TimeoutError("Tidak dapat memperoleh lock test case.")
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
        raise ValueError("File sequence test case rusak atau tidak dapat dibaca.") from exc
    if not isinstance(data, dict) or "next" not in data:
        raise ValueError("Struktur sequence test case tidak valid.")
    val = data["next"]
    if isinstance(val, bool) or not isinstance(val, int) or val < 0:
        raise ValueError("Nilai sequence test case tidak valid.")
    return val


def _save_sequence(project_dir: Path, value: int) -> None:
    _atomic_write(_sequence_path(project_dir), {"next": value, "updated_at": datetime.now(timezone.utc).isoformat()})


def _load_test_cases(project_dir: Path) -> list:
    p = _test_cases_path(project_dir)
    if not p.exists():
        return []
    try:
        with p.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("File test cases rusak atau tidak dapat dibaca.") from exc
    if not isinstance(data, list):
        raise ValueError("Struktur test cases tidak valid: harus berupa list.")
    result = []
    for item in data:
        try:
            result.append(TestCase.from_dict(item))
        except (ValueError, TypeError) as exc:
            raise ValueError("Serialized test case tidak valid.") from exc
    return result


def _save_test_cases(project_dir: Path, cases: list) -> None:
    _atomic_write(_test_cases_path(project_dir), [c.to_dict() for c in cases])


class TestCaseStore:
    def __init__(self, project_dir: Any, project_id: str):
        self.project_dir = Path(project_dir)
        self.project_id = validate_project_id(project_id)
        _qa_tests_dir(self.project_dir)

    def next_id(self) -> str:
        with FileLock(self.project_dir):
            current = _load_sequence(self.project_dir)
            nxt = current + 1
            _save_sequence(self.project_dir, nxt)
        date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
        return f"TC-{self.project_id}-{date_part}-{nxt:04d}"

    def list_test_cases(self) -> list:
        with FileLock(self.project_dir):
            return _load_test_cases(self.project_dir)

    def get_test_case(self, test_case_id: str) -> Optional[TestCase]:
        for c in self.list_test_cases():
            if c.test_case_id == test_case_id:
                return c
        return None

    def append(self, case: TestCase) -> None:
        if case.project_id != self.project_id:
            raise ValueError("Test case project_id tidak sesuai store.")
        with FileLock(self.project_dir):
            cases = _load_test_cases(self.project_dir)
            if any(c.test_case_id == case.test_case_id for c in cases):
                raise ValueError("Test case ID duplikat.")
            cases.append(case)
            _save_test_cases(self.project_dir, cases)

    def replace(self, test_case_id: str, updated: TestCase) -> None:
        with FileLock(self.project_dir):
            cases = _load_test_cases(self.project_dir)
            idx = None
            for i, c in enumerate(cases):
                if c.test_case_id == test_case_id:
                    idx = i
                    break
            if idx is None:
                raise KeyError("Test case ID tidak ditemukan.")
            cases[idx] = updated
            _save_test_cases(self.project_dir, cases)

    def delete(self, test_case_id: str) -> bool:
        with FileLock(self.project_dir):
            cases = _load_test_cases(self.project_dir)
            new_cases = [c for c in cases if c.test_case_id != test_case_id]
            if len(new_cases) == len(cases):
                return False
            _save_test_cases(self.project_dir, new_cases)
            return True


def create_test_case(
    project_id: str,
    title: str,
    description: str = "",
    category: Any = TestCaseCategory.OTHER,
    source_pages: Iterable[str] = (),
    preconditions: Iterable[str] = (),
    steps: Iterable[Any] = (),
    expected_result: str = "",
    automation_status: Any = AutomationStatus.NEEDS_REVIEW,
    generated_by: Any = GeneratedBy.MANUAL,
    confidence: Any = Confidence.MEDIUM,
    projects_dir: Optional[Path] = None,
    client_id: Optional[str] = None,
) -> TestCase:
    validate_project_id(project_id)
    if client_id is not None:
        # Fail-closed: klien harus aktif dan project milik klien.
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)

    store = TestCaseStore(project_dir, project_id)
    now = datetime.now(timezone.utc).isoformat()
    cat = _coerce_enum(TestCaseCategory, category)
    auto = _coerce_enum(AutomationStatus, automation_status)
    gen = _coerce_enum(GeneratedBy, generated_by)
    conf = _coerce_enum(Confidence, confidence)

    case = TestCase(
        test_case_id=store.next_id(),
        project_id=project_id,
        title=title,
        description=description,
        category=cat,
        source_pages=tuple(source_pages),
        preconditions=tuple(preconditions),
        steps=tuple(steps),
        expected_result=expected_result,
        automation_status=auto,
        generated_by=gen,
        confidence=conf,
        created_at=now,
        updated_at=now,
    )
    store.append(case)
    return case


def get_test_case(project_id, test_case_id, projects_dir=None, client_id=None):
    if client_id is not None:
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)
    store = TestCaseStore(project_dir, project_id)
    return store.get_test_case(test_case_id)


def list_test_cases(project_id, projects_dir=None, client_id=None):
    if client_id is not None:
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)
    store = TestCaseStore(project_dir, project_id)
    return tuple(store.list_test_cases())


def update_test_case(project_id, test_case_id, projects_dir=None, client_id=None, **updates):
    if client_id is not None:
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)
    store = TestCaseStore(project_dir, project_id)
    existing = store.get_test_case(test_case_id)
    if existing is None:
        raise KeyError("Test case tidak ditemukan.")
    now = datetime.now(timezone.utc).isoformat()
    # apply updates
    data = existing.to_dict()
    for k, v in updates.items():
        if k in ("test_case_id", "project_id", "created_at"):
            continue
        data[k] = v
    data["updated_at"] = now
    updated = TestCase.from_dict(data)
    # preserve id/project
    updated = TestCase(
        test_case_id=existing.test_case_id,
        project_id=existing.project_id,
        title=updated.title,
        description=updated.description,
        category=updated.category,
        source_pages=updated.source_pages,
        preconditions=updated.preconditions,
        steps=updated.steps,
        expected_result=updated.expected_result,
        automation_status=updated.automation_status,
        review_status=updated.review_status,
        reviewed_by=updated.reviewed_by,
        reviewed_at=updated.reviewed_at,
        review_note=updated.review_note,
        generated_by=updated.generated_by,
        confidence=updated.confidence,
        created_at=existing.created_at,
        updated_at=now,
    )
    store.replace(test_case_id, updated)
    return updated


def delete_test_case(project_id, test_case_id, projects_dir=None, client_id=None):
    if client_id is not None:
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)
    store = TestCaseStore(project_dir, project_id)
    return store.delete(test_case_id)


def set_test_case_review(
    project_id,
    test_case_id,
    decision,
    reviewer="",
    note="",
    projects_dir=None,
    client_id=None,
):
    """Record a human review decision for one test case.

    Review state is deliberately independent from automation_status: approving
    a scenario never changes its automation capability, and executing a
    scenario never changes its review state.
    """
    if client_id is not None:
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)
    store = TestCaseStore(project_dir, project_id)
    existing = store.get_test_case(test_case_id)
    if existing is None:
        raise KeyError("Test case tidak ditemukan.")

    decision = _coerce_enum(ReviewStatus, decision)
    reviewer = sanitize_text(str(reviewer or "")).strip()
    note = sanitize_text(str(note or "")).strip()

    if decision in (ReviewStatus.APPROVED, ReviewStatus.REJECTED):
        if not reviewer:
            raise ValueError("Nama reviewer wajib diisi untuk keputusan approved/rejected.")
    if len(reviewer) > 80:
        raise ValueError("Nama reviewer maksimal 80 karakter.")
    if len(note) > 500:
        raise ValueError("Catatan review maksimal 500 karakter.")

    now = datetime.now(timezone.utc).isoformat()
    updated = replace(
        existing,
        review_status=decision,
        reviewed_by=reviewer,
        reviewed_at=now,
        review_note=note,
        updated_at=now,
    )
    store.replace(test_case_id, updated)
    return updated


def can_promote_to_executable(test_case):
    """Return (allowed, reason) for granting executable automation status.

    A test case is promotable only when it has at least one step and every
    step is a read-only action. State-changing actions (click, fill, custom)
    are never allowed to become executable through human approval.
    """
    if not isinstance(test_case, TestCase):
        return False, "Objek bukan TestCase."
    if test_case.automation_status == AutomationStatus.UNSUPPORTED:
        return False, "Test case berstatus unsupported dan tidak dapat dieksekusi."
    steps = tuple(test_case.steps or ())
    if not steps:
        return False, "Test case tidak memiliki langkah."
    invalid = sorted(
        {
            step.action.value
            for step in steps
            if step.action.value not in PROMOTABLE_ACTIONS
        }
    )
    if invalid:
        return False, "Langkah tidak read-only: " + ", ".join(invalid) + "."
    return True, "Layak dijadikan executable."


def approve_test_case(
    project_id,
    test_case_id,
    reviewer,
    note="",
    make_executable=False,
    projects_dir=None,
    client_id=None,
):
    """Approve one test case, optionally granting executable status.

    Review remains mandatory: a reviewer name is required and the decision is
    recorded. Promotion is only allowed for non-empty test cases whose steps
    are all read-only; otherwise ValueError is raised before any write.
    """
    if client_id is not None:
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    if not isinstance(make_executable, bool):
        raise ValueError("make_executable harus berupa boolean.")

    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)
    store = TestCaseStore(project_dir, project_id)
    existing = store.get_test_case(test_case_id)
    if existing is None:
        raise KeyError("Test case tidak ditemukan.")

    reviewer = sanitize_text(str(reviewer or "")).strip()
    note = sanitize_text(str(note or "")).strip()
    if not reviewer:
        raise ValueError("Nama reviewer wajib diisi untuk keputusan approved.")
    if len(reviewer) > 80:
        raise ValueError("Nama reviewer maksimal 80 karakter.")
    if len(note) > 500:
        raise ValueError("Catatan review maksimal 500 karakter.")

    automation = existing.automation_status
    if make_executable:
        allowed, reason = can_promote_to_executable(existing)
        if not allowed:
            raise ValueError(reason)
        automation = AutomationStatus.EXECUTABLE

    now = datetime.now(timezone.utc).isoformat()
    updated = replace(
        existing,
        review_status=ReviewStatus.APPROVED,
        reviewed_by=reviewer,
        reviewed_at=now,
        review_note=note,
        automation_status=automation,
        updated_at=now,
    )
    store.replace(test_case_id, updated)
    return updated