"""Project-scoped evidence registration and integrity helpers."""
from datetime import datetime, timezone
import hashlib
import json
import os
import threading
import sys
import time
from pathlib import Path
import tempfile
from uuid import uuid4

from core.project_manager import PROJECTS_DIR, get_project, validate_project_id
from core.path_safety import resolve_project_directory, resolve_project_path
from core.data_paths import get_projects_dir
from core.security import sanitize_text, sanitize_url


_INDEX_NAME = "evidence_index.json"
_ALLOWED_TYPES = {"screenshot", "attachment"}
_SENSITIVE_PARTS = (
    "password", "passwd", "token", "secret", "cookie",
    "credential", "authorization", "api_key", "apikey",
)


def _safe_url(value):
    return sanitize_url(value)


def _safe_metadata(value, key=None):
    if key is not None:
        normalized = str(key).lower().replace("-", "_")
        if any(part in normalized for part in _SENSITIVE_PARTS):
            return "[REDACTED]"
    if isinstance(value, dict):
        return {
            sanitize_text(item_key): _safe_metadata(item_value, str(item_key))
            for item_key, item_value in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_safe_metadata(item, key) for item in value]
    if isinstance(value, Path):
        return sanitize_text(value.name)
    if isinstance(value, str):
        if key and (key.lower().endswith("_url") or key.lower() == "url"):
            return _safe_url(value)
        return sanitize_text(value)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    raise ValueError("Metadata evidence hanya boleh berisi data JSON sederhana.")


def _resolve_project_dir(project_id, client_id=None):
    """Resolve an existing project directory in the requested namespace.

    For an explicit client_id, get_projects_dir() performs the only client_id
    validation rule used by the application and get_project() confirms the
    project identity inside that client namespace.

    For client_id=None the legacy module-level PROJECTS_DIR is used so that
    existing single-tenant callers (and tests that patch PROJECTS_DIR) keep
    their behaviour. There is no fallback from a client namespace to legacy.
    """
    validate_project_id(project_id)
    if client_id is not None:
        get_project(project_id, client_id=client_id)
        projects_dir = get_projects_dir(client_id)
    else:
        projects_dir = PROJECTS_DIR
    project_dir = resolve_project_directory(
        projects_dir, project_id, require_exists=True
    )
    config_file = resolve_project_path(project_dir, "project_config.json")
    if not config_file.is_file():
        raise FileNotFoundError(f"Proyek tidak ditemukan: {project_id}")
    try:
        config = json.loads(config_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError("Identitas proyek tidak sesuai dengan folder.") from error
    if config.get("project_id") != project_id:
        raise ValueError("Identitas proyek tidak sesuai dengan folder.")
    return project_dir


def _project_evidence_dir(project_id, client_id=None):
    project_dir = _resolve_project_dir(project_id, client_id=client_id)
    evidence_dir = resolve_project_path(project_dir, "evidence")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    return project_dir, resolve_project_path(project_dir, "evidence")


def _load_index(index_path, project_id):
    if not index_path.exists():
        return {
            "schema_version": 1,
            "project_id": project_id,
            "evidence": [],
        }
    try:
        payload = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError("Evidence index tidak dapat dibaca; file tidak diubah.") from error
    if (
        not isinstance(payload, dict)
        or payload.get("schema_version") != 1
        or payload.get("project_id") != project_id
        or not isinstance(payload.get("evidence"), list)
    ):
        raise ValueError("Struktur atau identitas evidence index tidak valid.")
    return payload


def _write_index_atomic(index_path, payload):
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=index_path.parent,
            prefix=".evidence_index_",
            suffix=".tmp",
            delete=False,
        ) as file:
            temporary_path = Path(file.name)
            json.dump(payload, file, indent=2, ensure_ascii=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary_path, index_path)
    except Exception:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise





_EVIDENCE_THREAD_LOCK = threading.Lock()


def _is_windows():
    return sys.platform == "win32"


class EvidenceFileLock:
    def __init__(self, evidence_dir, timeout=10.0):
        self.evidence_dir = Path(evidence_dir)
        self.timeout = timeout
        self._fd = None
        self._path = self.evidence_dir / ".evidence.lock"

    def __enter__(self):
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        _EVIDENCE_THREAD_LOCK.acquire()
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
                    _EVIDENCE_THREAD_LOCK.release()
                    raise TimeoutError("Tidak dapat memperoleh lock evidence.")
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
            _EVIDENCE_THREAD_LOCK.release()
        except RuntimeError:
            pass
        return False


def register_evidence(
    project_id,
    file_path,
    evidence_type,
    source,
    page_url=None,
    title="",
    related_finding_ids=(),
    metadata=None,
    client_id=None,
):
    """Register an existing file located inside this project's evidence folder.

    When client_id is provided, the project and its evidence index are resolved
    inside that client's namespace (DataRoot/clients/<client_id>/projects).
    When client_id is None, the legacy single-tenant location is used.
    """
    if evidence_type not in _ALLOWED_TYPES:
        raise ValueError("evidence_type harus 'screenshot' atau 'attachment'.")
    if not isinstance(source, str) or not source.strip() or len(source) > 64:
        raise ValueError("source wajib berupa teks 1-64 karakter.")
    if not isinstance(title, str):
        raise ValueError("title harus berupa teks.")
    if page_url is not None and not isinstance(page_url, str):
        raise ValueError("page_url harus berupa teks atau None.")
    if not isinstance(related_finding_ids, (list, tuple)):
        raise ValueError("related_finding_ids harus berupa list atau tuple.")
    if metadata is not None and not isinstance(metadata, dict):
        raise ValueError("metadata harus berupa dictionary.")

    project_dir, evidence_dir = _project_evidence_dir(
        project_id, client_id=client_id
    )
    original_path = Path(file_path)
    if original_path.is_symlink() or getattr(original_path, "is_junction", lambda: False)():
        raise ValueError("Symlink tidak diizinkan sebagai evidence.")
    candidate = original_path.resolve()
    try:
        relative_path = candidate.relative_to(evidence_dir)
    except ValueError:
        raise ValueError("File evidence harus berada di folder evidence proyek.") from None
    if not candidate.is_file():
        raise FileNotFoundError("File evidence tidak ditemukan.")

    digest = hashlib.sha256()
    with candidate.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    finding_ids = []
    for finding_id in related_finding_ids:
        if not isinstance(finding_id, str) or not finding_id.strip():
            raise ValueError("Setiap finding ID harus berupa teks non-kosong.")
        finding_ids.append(sanitize_text(finding_id.strip()))

    timestamp = datetime.now(timezone.utc)
    record = {
        "evidence_id": f"EV-{timestamp.strftime('%Y%m%dT%H%M%S%fZ')}-{uuid4().hex[:8]}",
        "project_id": project_id,
        "evidence_type": evidence_type,
        "source": sanitize_text(source.strip()),
        "title": sanitize_text(title.strip()),
        "page_url": _safe_url(page_url) if page_url else None,
        "file_path": relative_path.as_posix(),
        "file_size": candidate.stat().st_size,
        "sha256": digest.hexdigest(),
        "created_at": timestamp.isoformat(),
        "related_finding_ids": finding_ids,
        "metadata": _safe_metadata(metadata or {}),
    }

    index_path = evidence_dir / _INDEX_NAME
    with EvidenceFileLock(evidence_dir):
        payload = _load_index(index_path, project_id)
        if any(item.get("evidence_id") == record["evidence_id"] for item in payload["evidence"]):
            raise RuntimeError("Evidence ID duplikat; silakan ulangi registrasi.")
        payload["evidence"].append(record)
        _write_index_atomic(index_path, payload)
    return record


def list_evidence(project_id, client_id=None):
    """Return registered evidence metadata without modifying stored files."""
    _, evidence_dir = _project_evidence_dir(project_id, client_id=client_id)
    payload = _load_index(evidence_dir / _INDEX_NAME, project_id)
    return tuple(payload["evidence"])


def verify_evidence(project_id, evidence_id, client_id=None):
    """Verify that the indexed file still exists and matches its SHA-256."""
    _, evidence_dir = _project_evidence_dir(project_id, client_id=client_id)
    payload = _load_index(evidence_dir / _INDEX_NAME, project_id)
    record = next(
        (item for item in payload["evidence"] if item.get("evidence_id") == evidence_id),
        None,
    )
    if record is None:
        raise KeyError("Evidence ID tidak ditemukan.")
    try:
        candidate = resolve_project_path(
            evidence_dir, record["file_path"]
        )
    except (ValueError, OSError):
        return False
    try:
        candidate.relative_to(evidence_dir)
    except ValueError:
        return False
    if not candidate.is_file() or candidate.is_symlink():
        return False
    digest = hashlib.sha256()
    with candidate.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest() == record.get("sha256")
