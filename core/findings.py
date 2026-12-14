"""Project-scoped finding model, ID generation, fingerprinting, and deduplication.

This module is the foundation for QA findings. It does not modify scanner,
workflow, report, or evidence behavior. Storage is isolated per project.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import re
import tempfile
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Iterable, Optional
from urllib.parse import urlsplit

from core.path_safety import resolve_project_directory
from core.project_manager import PROJECT_ID_PATTERN, validate_project_id
from core.security import sanitize_text, sanitize_url
from core.data_paths import PROJECTS_DIR, get_projects_dir
from core.client_registry import get_client


FINDING_ID_PATTERN = re.compile(r"^FND-[A-Za-z0-9_-]+-\d{8}-\d{4,}$")


class FindingCategory(str, Enum):
    BROKEN_IMAGE = "broken_image"
    BROKEN_LINK = "broken_link"
    ACCESSIBILITY = "accessibility"
    STRUCTURE = "structure"
    NAVIGATION = "navigation"
    AUTHENTICATION = "authentication"
    OTHER = "other"


class FindingSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class FindingConfidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class FindingStatus(str, Enum):
    CONFIRMED = "confirmed"
    POTENTIAL = "potential"
    NEEDS_REVIEW = "needs_review"


class FindingReproducibility(str, Enum):
    DETERMINISTIC = "deterministic"
    INTERMITTENT = "intermittent"
    UNKNOWN = "unknown"


class FindingSource(str, Enum):
    FRONTEND_SCANNER = "frontend_scanner"
    GENERIC_UAT = "generic_uat"
    AUTHENTICATION_DISCOVERY = "authentication_discovery"
    WEBSITE_DISCOVERY = "website_discovery"
    UNIFIED_QA = "unified_qa"
    MANUAL = "manual"


def _coerce_enum(enum_cls, value):
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        try:
            return enum_cls(value)
        except ValueError as exc:
            raise ValueError(
                f"Nilai tidak valid untuk {enum_cls.__name__}: {value!r}"
            ) from exc
    raise ValueError(f"Nilai tidak valid untuk {enum_cls.__name__}: {value!r}")


def normalize_url_for_fingerprint(url: Optional[str]) -> str:
    """Normalize a URL for stable fingerprinting.

    Differences that are considered irrelevant (scheme/host case, default
    ports, trailing slashes, fragments, query parameter order) are normalized.
    Query parameters are retained and sorted so that distinct query values are
    not collapsed into a single fingerprint.
    """
    if not url or not isinstance(url, str):
        return ""
    try:
        parsed = urlsplit(url.strip())
    except ValueError:
        return url.strip().lower()
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    port = parsed.port
    if port is None:
        port = 443 if scheme == "https" else (80 if scheme == "http" else None)
    # Drop default ports.
    if (scheme == "http" and port == 80) or (scheme == "https" and port == 443):
        port = None
    netloc = host
    if port is not None:
        netloc = f"{host}:{port}"
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    # Sort query parameters for stability.
    query = parsed.query
    if query:
        params = sorted(query.split("&"))
        query = "&".join(params)
    # Fragment is dropped (client-side only).
    return f"{scheme}://{netloc}{path}" + (f"?{query}" if query else "")


def compute_fingerprint(
    category: FindingCategory,
    url: Optional[str],
    issue_key: str,
) -> str:
    """Compute a stable fingerprint for deduplication."""
    category = _coerce_enum(FindingCategory, category)
    normalized = normalize_url_for_fingerprint(url)
    key = (issue_key or "").strip().lower()
    raw = f"{category.value}|{normalized}|{key}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Finding:
    finding_id: str
    project_id: str
    category: FindingCategory
    title: str
    description: str
    severity: FindingSeverity
    confidence: FindingConfidence
    status: FindingStatus
    source: FindingSource
    url: Optional[str]
    evidence_ids: tuple = ()
    reproducibility: FindingReproducibility = FindingReproducibility.UNKNOWN
    first_seen_at: str = ""
    last_seen_at: str = ""
    occurrence_count: int = 1
    fingerprint: str = ""

    def __post_init__(self):
        # Coerce enums.
        object.__setattr__(self, "category", _coerce_enum(FindingCategory, self.category))
        object.__setattr__(self, "severity", _coerce_enum(FindingSeverity, self.severity))
        object.__setattr__(self, "confidence", _coerce_enum(FindingConfidence, self.confidence))
        object.__setattr__(self, "status", _coerce_enum(FindingStatus, self.status))
        object.__setattr__(self, "source", _coerce_enum(FindingSource, self.source))
        object.__setattr__(
            self, "reproducibility", _coerce_enum(FindingReproducibility, self.reproducibility)
        )

        # Validate project_id.
        validate_project_id(self.project_id)

        # Validate finding_id.
        if not isinstance(self.finding_id, str) or not self.finding_id.strip():
            raise ValueError("finding_id wajib berupa teks non-kosong.")
        if not FINDING_ID_PATTERN.fullmatch(self.finding_id.strip()):
            raise ValueError("Format finding_id tidak valid.")
        object.__setattr__(self, "finding_id", self.finding_id.strip())

        # Validate title/description.
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("title wajib berupa teks non-kosong.")
        if not isinstance(self.description, str):
            raise ValueError("description harus berupa teks.")

        # Validate url (optional, sanitized).
        if self.url is not None:
            if not isinstance(self.url, str):
                raise ValueError("url harus berupa teks atau None.")
            object.__setattr__(self, "url", sanitize_url(self.url) if self.url.strip() else None)
            # sanitize_url returns marker for invalid; keep as-is.

        # Validate evidence_ids.
        if not isinstance(self.evidence_ids, (tuple, list)):
            raise ValueError("evidence_ids harus berupa tuple atau list.")
        ids = []
        for eid in self.evidence_ids:
            if not isinstance(eid, str) or not eid.strip():
                raise ValueError("Setiap evidence ID harus berupa teks non-kosong.")
            ids.append(sanitize_text(eid.strip()))
        object.__setattr__(self, "evidence_ids", tuple(ids))

        # Validate timestamps.
        if not isinstance(self.first_seen_at, str) or not self.first_seen_at.strip():
            raise ValueError("first_seen_at wajib berupa teks ISO8601.")
        if not isinstance(self.last_seen_at, str) or not self.last_seen_at.strip():
            raise ValueError("last_seen_at wajib berupa teks ISO8601.")

        # Validate occurrence_count.
        if isinstance(self.occurrence_count, bool) or not isinstance(self.occurrence_count, int):
            raise ValueError("occurrence_count harus berupa bilangan bulat.")
        if self.occurrence_count < 1:
            raise ValueError("occurrence_count minimal 1.")

        # Validate fingerprint.
        if not isinstance(self.fingerprint, str) or not self.fingerprint.strip():
            raise ValueError("fingerprint wajib berupa teks non-kosong.")

        # Sanitize title/description.
        object.__setattr__(self, "title", sanitize_text(self.title.strip()))
        object.__setattr__(self, "description", sanitize_text(self.description))

    def to_dict(self) -> dict:
        data = asdict(self)
        # Convert enums to values.
        for key in ("category", "severity", "confidence", "status", "source", "reproducibility"):
            val = data[key]
            data[key] = val.value if isinstance(val, Enum) else val
        data["evidence_ids"] = list(data["evidence_ids"])
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Finding":
        if not isinstance(data, dict):
            raise ValueError("Finding data harus berupa dictionary.")
        required = (
            "finding_id", "project_id", "category", "title", "description",
            "severity", "confidence", "status", "source",
        )
        for key in required:
            if key not in data:
                raise ValueError(f"Field wajib hilang: {key}")
        return cls(
            finding_id=data["finding_id"],
            project_id=data["project_id"],
            category=data["category"],
            title=data["title"],
            description=data.get("description", ""),
            severity=data["severity"],
            confidence=data["confidence"],
            status=data["status"],
            source=data["source"],
            url=data.get("url"),
            evidence_ids=tuple(data.get("evidence_ids") or ()),
            reproducibility=data.get("reproducibility", "unknown"),
            first_seen_at=data.get("first_seen_at", ""),
            last_seen_at=data.get("last_seen_at", ""),
            occurrence_count=data.get("occurrence_count", 1),
            fingerprint=data.get("fingerprint", ""),
        )


# ---------------------------------------------------------------------------
# Storage helpers
# ---------------------------------------------------------------------------


def _findings_dir(project_dir: Path) -> Path:
    d = Path(project_dir) / "findings"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _sequence_path(project_dir: Path) -> Path:
    return _findings_dir(project_dir) / "sequence.json"


def _findings_path(project_dir: Path) -> Path:
    return _findings_dir(project_dir) / "findings.json"


def _lock_path(project_dir: Path) -> Path:
    return _findings_dir(project_dir) / ".lock"


_THREAD_LOCK = threading.Lock()


def _is_windows():
    return sys.platform == "win32"


class FileLock:
    def __init__(self, project_dir: Path, timeout: float = 10.0):
        self.project_dir = Path(project_dir)
        self.timeout = timeout
        self._fd = None
        self._path = _lock_path(self.project_dir)

    def __enter__(self):
        _findings_dir(self.project_dir)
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
                    raise TimeoutError("Tidak dapat memperoleh lock finding.")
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
        raise ValueError("File sequence finding rusak atau tidak dapat dibaca.") from exc
    if not isinstance(data, dict) or "next" not in data:
        raise ValueError("Struktur sequence finding tidak valid.")
    val = data["next"]
    if isinstance(val, bool) or not isinstance(val, int) or val < 0:
        raise ValueError("Nilai sequence finding tidak valid.")
    return val


def _save_sequence(project_dir: Path, value: int) -> None:
    _atomic_write(_sequence_path(project_dir), {"next": value, "updated_at": datetime.now(timezone.utc).isoformat()})


def _load_findings(project_dir: Path) -> list:
    p = _findings_path(project_dir)
    if not p.exists():
        return []
    try:
        with p.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("File findings rusak atau tidak dapat dibaca.") from exc
    if not isinstance(data, list):
        raise ValueError("Struktur findings tidak valid: harus berupa list.")
    result = []
    for item in data:
        try:
            result.append(Finding.from_dict(item))
        except (ValueError, TypeError) as exc:
            raise ValueError("Serialized finding tidak valid.") from exc
    return result


def _save_findings(project_dir: Path, findings: list) -> None:
    _atomic_write(_findings_path(project_dir), [f.to_dict() for f in findings])


class FindingStore:
    def __init__(self, project_dir: Any, project_id: str):
        self.project_dir = Path(project_dir)
        self.project_id = validate_project_id(project_id)
        _findings_dir(self.project_dir)

    def next_id(self) -> str:
        with FileLock(self.project_dir):
            current = _load_sequence(self.project_dir)
            nxt = current + 1
            _save_sequence(self.project_dir, nxt)
        date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
        return f"FND-{self.project_id}-{date_part}-{nxt:04d}"

    def list_findings(self) -> list:
        with FileLock(self.project_dir):
            return _load_findings(self.project_dir)

    def find_by_fingerprint(self, fingerprint: str) -> Optional[Finding]:
        for f in self.list_findings():
            if f.fingerprint == fingerprint:
                return f
        return None

    def append(self, finding: Finding) -> None:
        if finding.project_id != self.project_id:
            raise ValueError("Finding project_id tidak sesuai store.")
        with FileLock(self.project_dir):
            findings = _load_findings(self.project_dir)
            if any(f.finding_id == finding.finding_id for f in findings):
                raise ValueError("Finding ID duplikat.")
            findings.append(finding)
            _save_findings(self.project_dir, findings)

    def replace(self, finding_id: str, updated: Finding) -> None:
        with FileLock(self.project_dir):
            findings = _load_findings(self.project_dir)
            idx = None
            for i, f in enumerate(findings):
                if f.finding_id == finding_id:
                    idx = i
                    break
            if idx is None:
                raise KeyError("Finding ID tidak ditemukan.")
            findings[idx] = updated
            _save_findings(self.project_dir, findings)


def deduplicate_finding(store: FindingStore, finding: Finding) -> Finding:
    """Deduplicate by fingerprint within the project."""
    existing = store.find_by_fingerprint(finding.fingerprint)
    if existing is None:
        store.append(finding)
        return finding

    merged_evidence = tuple(sorted(set(existing.evidence_ids) | set(finding.evidence_ids)))
    updated = Finding(
        finding_id=existing.finding_id,
        project_id=existing.project_id,
        category=existing.category,
        title=existing.title,
        description=existing.description,
        severity=existing.severity,
        confidence=existing.confidence,
        status=existing.status,
        source=existing.source,
        url=existing.url,
        evidence_ids=merged_evidence,
        reproducibility=existing.reproducibility,
        first_seen_at=existing.first_seen_at,
        last_seen_at=finding.last_seen_at or existing.last_seen_at,
        occurrence_count=existing.occurrence_count + 1,
        fingerprint=existing.fingerprint,
    )
    store.replace(existing.finding_id, updated)
    return updated


def create_finding(
    project_id: str,
    category: Any,
    title: str,
    description: str = "",
    severity: Any = FindingSeverity.MEDIUM,
    confidence: Any = FindingConfidence.MEDIUM,
    status: Any = FindingStatus.NEEDS_REVIEW,
    source: Any = FindingSource.MANUAL,
    url: Optional[str] = None,
    evidence_ids: Iterable[str] = (),
    reproducibility: Any = FindingReproducibility.UNKNOWN,
    issue_key: Optional[str] = None,
    projects_dir: Optional[Path] = None,
    client_id: Optional[str] = None,
) -> Finding:
    """Create (or deduplicate) a finding in the given project."""
    validate_project_id(project_id)
    if client_id is not None:
        get_client(client_id)
        if projects_dir is None:
            projects_dir = get_projects_dir(client_id)
    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)

    store = FindingStore(project_dir, project_id)
    now = datetime.now(timezone.utc).isoformat()
    category_enum = _coerce_enum(FindingCategory, category)
    severity_enum = _coerce_enum(FindingSeverity, severity)
    confidence_enum = _coerce_enum(FindingConfidence, confidence)
    status_enum = _coerce_enum(FindingStatus, status)
    source_enum = _coerce_enum(FindingSource, source)
    reproducibility_enum = _coerce_enum(FindingReproducibility, reproducibility)

    key = issue_key if issue_key is not None else title
    fp = compute_fingerprint(category_enum, url, key)

    existing = store.find_by_fingerprint(fp)
    if existing is not None:
        merged_evidence = tuple(sorted(set(existing.evidence_ids) | set(tuple(evidence_ids))))
        updated = Finding(
            finding_id=existing.finding_id,
            project_id=existing.project_id,
            category=existing.category,
            title=existing.title,
            description=existing.description,
            severity=existing.severity,
            confidence=existing.confidence,
            status=existing.status,
            source=existing.source,
            url=existing.url,
            evidence_ids=merged_evidence,
            reproducibility=existing.reproducibility,
            first_seen_at=existing.first_seen_at,
            last_seen_at=now,
            occurrence_count=existing.occurrence_count + 1,
            fingerprint=existing.fingerprint,
        )
        store.replace(existing.finding_id, updated)
        return updated

    finding = Finding(
        finding_id=store.next_id(),
        project_id=project_id,
        category=category_enum,
        title=title,
        description=description,
        severity=severity_enum,
        confidence=confidence_enum,
        status=status_enum,
        source=source_enum,
        url=url,
        evidence_ids=tuple(evidence_ids),
        reproducibility=reproducibility_enum,
        first_seen_at=now,
        last_seen_at=now,
        occurrence_count=1,
        fingerprint=fp,
    )
    store.append(finding)
    return finding
