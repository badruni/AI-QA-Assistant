"""Application backup and rollback for AI QA Assistant.

Provides portable application backup and rollback for the application source
code (not user data). User data lives in DataRoot and is never touched.

Architecture separation:
- Application code lives in APP_ROOT (the repository): core/, modules/,
  agent.py, config/, requirements.txt, *.ps1 launchers.
- User data lives in DATA_ROOT (external): projects, evidence, reports,
  logs, documents. Never touched by application backup/rollback.

Design principles:
- Backup copies application source files to a timestamped backup directory
  OUTSIDE the repository and OUTSIDE DataRoot. All path and DataRoot safety
  checks run BEFORE any filesystem write.
- Missing, invalid, relative, inaccessible, or unimportable DataRoot
  configuration fails closed; safety checks are never skipped.
- Manifest includes SHA-256 and size per file, git revision (if available),
  timestamp, backup ID, and file count. Manifest schema and relative paths
  are validated before any referenced file is read or hashed.
- Rollback restores application files from backup to a synthetic/external
  target application root. The active APP_ROOT/repository and DataRoot are
  rejected as rollback targets. Restore is atomic PER FILE (temporary file,
  checksum verification, os.replace); whole-operation atomicity is not claimed.
  Dry-run supported. Current target state is backed up before restore.
  Never touches DataRoot.
- All paths are relative to the application root. No hardcoded absolute
  laptop paths.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Dict, List, Optional, Set, Tuple

APP_ROOT = Path(__file__).resolve().parent.parent

# Application files/directories to include in backup (relative to APP_ROOT).
# Kept explicit so the backup contract is auditable and does not silently
# pick up user data, caches, or virtual environments.
INCLUDE_NAMES = {"agent.py", "requirements.txt"}
INCLUDE_DIRS = {"core", "modules", "config"}
INCLUDE_EXTENSIONS = {".ps1"}

# Names that are always excluded, regardless of location.
EXCLUDE_NAMES = {
    ".venv",
    "__pycache__",
    ".git",
    "backups",
    "logs",
}
EXCLUDE_SUFFIXES = {".pyc", ".tmp", ".bak"}

# Strict, safe manifest identifiers. Generated IDs use microsecond precision
# (app-YYYYMMDDTHHMMSSffffff); the 6-digit form remains accepted for readable
# documentation examples. Path separators/traversal are impossible.
_BACKUP_ID_RE = re.compile(r"^app-\d{8}T\d{6}(?:\d{6})?$")
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


class AppBackupError(Exception):
    """Base error for application backup/rollback."""


class AppBackupManifestError(AppBackupError):
    """Backup manifest is invalid or corrupt."""


class AppBackupSafetyError(AppBackupError):
    """Backup/rollback would violate safety rules."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _generate_backup_id() -> str:
    return f"app-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')}"


def _sha256_file(path: Path) -> str:
    """Compute SHA-256 of a file in streaming fashion."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _get_git_revision() -> Optional[str]:
    """Return short git HEAD revision, or None if unavailable."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(APP_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except (FileNotFoundError, OSError, subprocess.SubprocessError):
        pass
    return None


def _is_excluded(path: Path, root: Path) -> bool:
    """Return True if `path` should be excluded from backup."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        return True
    # Exclude by directory/file name at any depth.
    for part in rel.parts:
        if part in EXCLUDE_NAMES:
            return True
    # Exclude by suffix.
    if rel.suffix in EXCLUDE_SUFFIXES:
        return True
    return False


def _is_reparse_or_symlink(path: Path) -> bool:
    """Return True if `path` is a symlink or Windows reparse point.

    On Windows, directory junctions and other reparse points are detected via
    FILE_ATTRIBUTE_REPARSE_POINT in lstat(). The check is fail-closed: an
    unexpected lstat error other than "not found" is treated as unsafe.
    """
    try:
        if path.is_symlink():
            return True
    except OSError:
        return True

    if os.name == "nt":
        try:
            info = os.lstat(path)
        except FileNotFoundError:
            return False
        except OSError:
            return True
        attrs = getattr(info, "st_file_attributes", 0)
        reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        if attrs & reparse_flag:
            return True
    return False


def _path_has_reparse_component(path: Path, root: Path) -> bool:
    """Return True if any existing component from root to path is a reparse point."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        return True
    current = root
    for part in rel.parts:
        current = current / part
        if _is_reparse_or_symlink(current):
            return True
    return False


def _is_within(path: Path, root: Path, *, allow_equal: bool = False) -> bool:
    """Return True if resolved `path` is inside resolved `root`."""
    if path == root:
        return allow_equal
    return root in path.parents


def _resolve_app_root() -> Path:
    """Resolve the active application root, failing closed on errors."""
    try:
        return Path(APP_ROOT).resolve()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        raise AppBackupSafetyError(
            f"APP_ROOT tidak dapat diverifikasi: {exc}"
        ) from exc


def _resolve_data_root() -> Path:
    """Resolve and validate DataRoot, failing closed on any configuration error."""
    try:
        from core.data_paths import get_data_root

        configured = get_data_root()
        if not isinstance(configured, (str, Path)):
            raise AppBackupSafetyError("DataRoot harus berupa path.")
        candidate = Path(configured)
        if not candidate.is_absolute():
            raise AppBackupSafetyError("DataRoot harus menggunakan absolute path.")
        resolved = candidate.resolve()
        if not resolved.exists() or not resolved.is_dir():
            raise AppBackupSafetyError(
                "DataRoot tidak ditemukan atau bukan direktori yang dapat diakses."
            )
        if not os.access(resolved, os.R_OK | os.X_OK):
            raise AppBackupSafetyError(
                "DataRoot tidak dapat diakses (izin baca/telusur tidak cukup)."
            )
    except AppBackupSafetyError:
        raise
    except Exception as exc:
        raise AppBackupSafetyError(
            f"Konfigurasi DataRoot tidak valid atau tidak dapat dimuat: {exc}"
        ) from exc

    app_root = _resolve_app_root()
    if resolved == app_root or app_root in resolved.parents:
        raise AppBackupSafetyError(
            "DataRoot tidak boleh sama dengan atau berada di dalam APP_ROOT."
        )
    return resolved


def _validate_backup_root(backup_root: Path) -> Path:
    """Validate backup_root against APP_ROOT and DataRoot before any write."""
    try:
        resolved = Path(backup_root).resolve()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        raise AppBackupSafetyError(
            f"Lokasi backup tidak dapat divalidasi: {exc}"
        ) from exc

    app_root = _resolve_app_root()
    if resolved == app_root or app_root in resolved.parents:
        raise AppBackupSafetyError(
            "Lokasi backup tidak boleh sama dengan atau berada di dalam APP_ROOT."
        )

    data_root = _resolve_data_root()
    if resolved == data_root or data_root in resolved.parents:
        raise AppBackupSafetyError(
            "Lokasi backup tidak boleh sama dengan atau berada di dalam DataRoot."
        )

    if resolved.exists() and not resolved.is_dir():
        raise AppBackupError(f"Lokasi backup bukan direktori: {resolved}")
    return resolved


def _collect_app_files(root: Path) -> List[Path]:
    """Collect application files to back up, respecting include/exclude rules.

    Only regular files under root are considered. Symlinks and Windows
    reparse points/junctions are skipped BEFORE descent so no external path
    is traversed. Resolved paths escaping root are rejected fail-closed.
    """
    files: List[Path] = []
    root = Path(root)
    try:
        if not root.is_dir():
            return files
        resolved_root = root.resolve()
        top_entries = sorted(root.iterdir())
    except OSError as exc:
        raise AppBackupError(
            f"Gagal membaca direktori aplikasi {root}: {exc}"
        ) from exc

    def _add_file(entry: Path) -> None:
        if _is_reparse_or_symlink(entry):
            return
        try:
            if not entry.is_file():
                return
            resolved_entry = entry.resolve()
        except OSError as exc:
            raise AppBackupError(
                f"Gagal memvalidasi file aplikasi {entry}: {exc}"
            ) from exc
        if not _is_within(resolved_entry, resolved_root):
            raise AppBackupSafetyError(
                f"File aplikasi keluar dari root yang diizinkan: {entry}"
            )
        files.append(entry)

    def _walk_included_dir(directory: Path) -> None:
        try:
            entries = sorted(directory.iterdir())
        except OSError as exc:
            raise AppBackupError(
                f"Gagal membaca direktori aplikasi {directory}: {exc}"
            ) from exc
        for entry in entries:
            if _is_reparse_or_symlink(entry):
                continue
            if _is_excluded(entry, root):
                continue
            try:
                if entry.is_dir():
                    _walk_included_dir(entry)
                elif entry.is_file():
                    _add_file(entry)
            except OSError as exc:
                raise AppBackupError(
                    f"Gagal memeriksa path aplikasi {entry}: {exc}"
                ) from exc

    for entry in top_entries:
        if _is_reparse_or_symlink(entry):
            continue
        if _is_excluded(entry, root):
            continue
        try:
            if entry.is_file():
                name = entry.name
                if name in INCLUDE_NAMES or entry.suffix in INCLUDE_EXTENSIONS:
                    _add_file(entry)
            elif entry.is_dir():
                if entry.name in INCLUDE_DIRS:
                    _walk_included_dir(entry)
        except OSError as exc:
            raise AppBackupError(
                f"Gagal memeriksa path aplikasi {entry}: {exc}"
            ) from exc

    return files


def create_backup(backup_root: Path) -> Dict[str, Any]:
    """Create a timestamped application backup.

    Args:
        backup_root: Directory where the timestamped backup folder will be
            created. Resolved/normalized and validated BEFORE any mkdir or
            copy. Must be outside APP_ROOT/repository and outside DataRoot.
            DataRoot configuration must be valid and accessible.

    Returns:
        A dict with backup metadata: backup_id, timestamp, app_root,
        git_revision, file_count, files.

    Raises:
        AppBackupSafetyError: If backup_root is equal to or inside APP_ROOT or
            DataRoot, or if DataRoot configuration is missing/invalid/
            inaccessible/unimportable.
        AppBackupError: If the generated backup folder already exists or an
            I/O/collection error occurs.
    """
    backup_root = _validate_backup_root(backup_root)

    # All safety checks above completed before this first filesystem write.
    try:
        backup_root.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise AppBackupError(
            f"Gagal membuat lokasi backup {backup_root}: {exc}"
        ) from exc

    backup_id = _generate_backup_id()
    if not _BACKUP_ID_RE.fullmatch(backup_id):
        raise AppBackupError(f"Format backup_id tidak valid: {backup_id}")
    backup_dir = backup_root / backup_id
    if backup_dir.exists() or _is_reparse_or_symlink(backup_dir):
        raise AppBackupError(f"Backup sudah tersedia: {backup_dir}")

    try:
        backup_dir.mkdir(parents=False, exist_ok=False)
    except FileExistsError as exc:
        raise AppBackupError(f"Backup sudah tersedia: {backup_dir}") from exc

    try:
        files = _collect_app_files(APP_ROOT)
        file_entries: Dict[str, Any] = {}
        app_root = Path(APP_ROOT)

        for f in files:
            rel = f.relative_to(app_root).as_posix()
            dest = backup_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
            file_entries[rel] = {
                "sha256": _sha256_file(f),
                "size": f.stat().st_size,
            }

        manifest = {
            "backup_id": backup_id,
            "timestamp": _now_iso(),
            "app_root": str(app_root),
            "git_revision": _get_git_revision(),
            "file_count": len(files),
            "files": file_entries,
        }

        manifest_path = backup_dir / "manifest.json"
        with manifest_path.open("w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
            f.write("\n")
    except Exception:
        shutil.rmtree(backup_dir, ignore_errors=True)
        raise

    return manifest


def _reject_duplicate_json_keys(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Key duplikat dalam manifest: {key}")
        result[key] = value
    return result


def _validate_manifest_relative_path(rel: Any) -> Optional[str]:
    """Return an error message if `rel` is not a safe relative POSIX path."""
    if not isinstance(rel, str):
        return f"Path manifest harus berupa string: {rel!r}"
    if not rel or rel != rel.strip():
        return f"Path manifest tidak valid: {rel!r}"
    if any(ord(ch) < 32 for ch in rel):
        return f"Path manifest mengandung karakter kontrol: {rel!r}"
    if "\\" in rel or ":" in rel:
        return f"Path manifest mengandung separator terlarang/drive: {rel!r}"
    try:
        posix_path = PurePosixPath(rel)
        win_path = PureWindowsPath(rel)
    except (TypeError, ValueError):
        return f"Path manifest tidak valid: {rel!r}"
    if rel.startswith("/") or posix_path.is_absolute():
        return f"Path manifest tidak boleh absolute: {rel!r}"
    if win_path.is_absolute() or win_path.drive or win_path.root:
        return f"Path manifest tidak boleh drive-qualified/UNC: {rel!r}"
    parts = rel.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return f"Path manifest mengandung traversal atau segmen tidak valid: {rel!r}"
    if any(part.endswith(" ") or part.endswith(".") for part in parts):
        return f"Path manifest mengandung segmen tidak aman: {rel!r}"
    if posix_path.as_posix() != rel:
        return f"Path manifest tidak ternormalisasi: {rel!r}"
    return None


def _validate_manifest_structure(manifest: Any) -> List[str]:
    """Validate manifest schema without accessing any referenced file."""
    if not isinstance(manifest, dict):
        return ["Struktur manifest tidak valid: root harus dictionary."]

    errors: List[str] = []
    backup_id = manifest.get("backup_id")
    if not isinstance(backup_id, str) or not _BACKUP_ID_RE.fullmatch(backup_id):
        errors.append("backup_id tidak ada atau format tidak valid.")

    files = manifest.get("files")
    if not isinstance(files, dict):
        errors.append("Struktur manifest tidak valid: 'files' harus dictionary.")
        return errors

    seen_paths: Dict[str, str] = {}
    for rel, entry in files.items():
        path_error = _validate_manifest_relative_path(rel)
        if path_error:
            errors.append(path_error)
            continue
        if not isinstance(entry, dict):
            errors.append(
                f"Entry manifest tidak valid untuk {rel}: harus dictionary."
            )
            continue
        expected_sha = entry.get("sha256")
        if not isinstance(expected_sha, str) or not _SHA256_RE.fullmatch(expected_sha):
            errors.append(f"SHA-256 tidak valid untuk {rel}.")
        if "size" in entry:
            size = entry["size"]
            if not isinstance(size, int) or isinstance(size, bool) or size < 0:
                errors.append(f"Ukuran file tidak valid untuk {rel}.")
        normalized = rel.casefold()
        if normalized in seen_paths:
            errors.append(
                f"Path duplikat/ambigu dalam manifest: {rel} "
                f"(bentrok dengan {seen_paths[normalized]})."
            )
        else:
            seen_paths[normalized] = rel
    return errors


def _validate_manifest_containment(
    files: Dict[str, Any], backup_dir: Path
) -> List[str]:
    """Validate resolved containment for already syntax-checked manifest paths."""
    errors: List[str] = []
    resolved_backup = backup_dir.resolve()
    for rel in files:
        candidate = backup_dir / rel
        try:
            resolved = candidate.resolve(strict=False)
        except (OSError, RuntimeError, ValueError) as exc:
            errors.append(f"Path backup tidak dapat diresolusi: {rel}: {exc}")
            continue
        if not _is_within(resolved, resolved_backup):
            errors.append(f"File dalam backup melanggar batas direktori: {rel}")
    return errors


def verify_backup(backup_dir: Path) -> Dict[str, Any]:
    """Verify a backup's integrity without restoring.

    Manifest schema and every relative path are validated BEFORE any
    referenced file is checked or hashed. Symlinks and reparse points that
    resolve outside the backup are rejected during validation.

    Returns a dict with keys:
        valid (bool), errors (list[str]), file_count (int),
        verified_files (int), manifest (dict|None).
    """
    try:
        backup_dir = Path(backup_dir).resolve()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        return {
            "valid": False,
            "errors": [f"Direktori backup tidak valid: {exc}"],
            "file_count": 0,
            "verified_files": 0,
            "manifest": None,
        }
    manifest_path = backup_dir / "manifest.json"

    if _is_reparse_or_symlink(manifest_path):
        return {
            "valid": False,
            "errors": ["manifest.json adalah symlink/reparse point (ditolak)."],
            "file_count": 0,
            "verified_files": 0,
            "manifest": None,
        }

    if not manifest_path.is_file():
        return {
            "valid": False,
            "errors": ["manifest.json tidak ditemukan."],
            "file_count": 0,
            "verified_files": 0,
            "manifest": None,
        }

    try:
        with manifest_path.open("r", encoding="utf-8") as f:
            manifest = json.load(f, object_pairs_hook=_reject_duplicate_json_keys)
    except (json.JSONDecodeError, OSError, ValueError) as exc:
        return {
            "valid": False,
            "errors": [f"manifest.json rusak atau tidak dapat dibaca: {exc}"],
            "file_count": 0,
            "verified_files": 0,
            "manifest": None,
        }

    structure_errors = _validate_manifest_structure(manifest)
    if structure_errors:
        file_count = 0
        if isinstance(manifest, dict) and isinstance(manifest.get("files"), dict):
            file_count = len(manifest["files"])
        return {
            "valid": False,
            "errors": structure_errors,
            "file_count": file_count,
            "verified_files": 0,
            "manifest": manifest,
        }

    files = manifest["files"]
    containment_errors = _validate_manifest_containment(files, backup_dir)
    if containment_errors:
        return {
            "valid": False,
            "errors": containment_errors,
            "file_count": len(files),
            "verified_files": 0,
            "manifest": manifest,
        }

    errors: List[str] = []
    verified_files = 0

    for rel, entry in files.items():
        fpath = backup_dir / rel
        if _path_has_reparse_component(fpath, backup_dir):
            errors.append(
                f"File atau direktori adalah symlink/reparse point (ditolak): {rel}"
            )
            continue
        try:
            resolved_fpath = fpath.resolve()
        except (OSError, RuntimeError, ValueError) as exc:
            errors.append(f"Path backup tidak dapat diresolusi: {rel}: {exc}")
            continue
        if not _is_within(resolved_fpath, backup_dir):
            errors.append(f"File dalam backup melanggar batas direktori: {rel}")
            continue
        if not fpath.is_file():
            errors.append(f"File hilang dalam backup: {rel}")
            continue
        if "size" in entry:
            try:
                actual_size = fpath.stat().st_size
            except OSError as exc:
                errors.append(f"File tidak dapat dibaca: {rel}: {exc}")
                continue
            if actual_size != entry["size"]:
                errors.append(f"Ukuran file tidak cocok: {rel}")
                continue
        try:
            actual_sha = _sha256_file(fpath)
        except OSError as exc:
            errors.append(f"File tidak dapat dibaca: {rel}: {exc}")
            continue
        if actual_sha.lower() != entry["sha256"].lower():
            errors.append(f"Checksum tidak cocok: {rel}")
            continue
        verified_files += 1

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "file_count": len(files),
        "verified_files": verified_files,
        "manifest": manifest,
    }


def _rollback_result(
    ok: bool,
    errors: List[str],
    restored_files: List[str],
    dry_run: bool,
    pre_backup_dir: Optional[Path],
    manifest_backup_id: Optional[str],
    stage: str,
) -> Dict[str, Any]:
    return {
        "ok": ok,
        "errors": errors,
        "restored_files": restored_files,
        "dry_run": dry_run,
        "pre_backup_dir": str(pre_backup_dir) if pre_backup_dir else None,
        "manifest_backup_id": manifest_backup_id,
        "stage": stage,
    }


def _copy_file_contents(src: Path, temp_path: Path) -> None:
    """Copy file contents into a temporary file, flush, and fsync."""
    with src.open("rb") as source, temp_path.open("wb") as target:
        shutil.copyfileobj(source, target, length=1024 * 1024)
        target.flush()
        os.fsync(target.fileno())


def _validate_restore_path(
    rel: str, backup_dir: Path, target_root: Path
) -> Optional[str]:
    """Validate one backup source and restore destination path containingly."""
    src = backup_dir / rel
    dest = target_root / rel

    if _path_has_reparse_component(src, backup_dir):
        return f"Sumber backup adalah symlink/reparse point (ditolak): {rel}"
    try:
        resolved_src = src.resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        return f"Sumber backup tidak dapat diresolusi: {rel}: {exc}"
    if not _is_within(resolved_src, backup_dir):
        return f"Sumber backup melanggar batas direktori: {rel}"
    if not src.is_file():
        return f"File tidak ada dalam backup: {rel}"

    if _path_has_reparse_component(dest, target_root):
        return f"Tujuan restore adalah symlink/reparse point (ditolak): {rel}"
    try:
        resolved_dest = dest.resolve(strict=False)
    except (OSError, RuntimeError, ValueError) as exc:
        return f"Tujuan restore tidak dapat divalidasi: {rel}: {exc}"
    if not _is_within(resolved_dest, target_root):
        return f"Tujuan restore melanggar batas direktori: {rel}"
    try:
        if dest.exists() and dest.is_dir():
            return f"Tujuan restore adalah direktori, bukan file: {rel}"
    except OSError as exc:
        return f"Tujuan restore tidak dapat diperiksa: {rel}: {exc}"
    return None


def _validate_restore_paths(
    files: Dict[str, Any], backup_dir: Path, target_root: Path
) -> List[str]:
    """Validate EVERY source/destination path before any rollback write."""
    errors: List[str] = []
    for rel in files:
        error = _validate_restore_path(rel, backup_dir, target_root)
        if error:
            errors.append(error)
    return errors


def _restore_file_atomic(src: Path, dest: Path, expected_sha256: str) -> None:
    """Atomically restore one file via temp copy, checksum verify, os.replace."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd: Optional[int] = None
    temp_path: Optional[Path] = None
    try:
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{dest.name}.",
            suffix=".tmp",
            dir=str(dest.parent),
        )
        temp_path = Path(temp_name)
        os.close(fd)
        fd = None
        _copy_file_contents(src, temp_path)
        actual = _sha256_file(temp_path)
        if actual.lower() != expected_sha256.lower():
            raise AppBackupManifestError(
                f"Checksum tidak cocok untuk {dest.name} setelah penyalinan sementara."
            )
        os.replace(temp_path, dest)
        temp_path = None
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass


def rollback(
    backup_dir: Path,
    target_root: Path,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Rollback application files from backup to a target root.

    Safety checks performed BEFORE any file is modified:
    1. Target root must not equal or be inside active APP_ROOT/repository.
    2. Target root must not equal or be inside DataRoot; DataRoot config must
       be valid and accessible (fail-closed, never skipped).
    3. Backup manifest must verify (schema, safe paths, containment, checksums).

    Safety during restore:
    4. Current application state is backed up to
       target_root/.pre-rollback-<backup_id> before any restore (unless
       dry_run). backup_id is validated by manifest verification and the
       pre-rollback path must resolve directly under target_root.
    5. Each restored file is copied to a unique temporary file in the
       destination directory, flushed/closed, verified against the manifest
       SHA-256, and atomically replaced with os.replace().
    6. Restore uses a FAIL-FAST policy: on the first per-file failure the
       failed file's original content is preserved, temporary files are
       cleaned, remaining files are not attempted, and a structured
       stage="restore" result is returned. Atomicity is per file only; the
       whole operation is not atomic.
    7. Files outside the backup file list are never touched or deleted.

    Args:
        backup_dir: Path to an existing backup folder (contains manifest.json).
        target_root: Application root to restore files into. Must not be
            equal to or inside active APP_ROOT/repository or DataRoot.
        dry_run: If True, only report what would be restored without
            modifying any file.

    Returns:
        A dict with keys: ok (bool), errors (list[str]),
        restored_files (list[str]), dry_run (bool),
        pre_backup_dir (str|None), manifest_backup_id (str|None),
        stage (str: safety_check|verify_backup|pre_backup|restore|complete).
    """
    restored_files: List[str] = []

    def fail(
        stage: str,
        errors: List[str],
        *,
        pre_backup_dir: Optional[Path] = None,
        manifest_backup_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        return _rollback_result(
            False,
            errors,
            restored_files,
            dry_run,
            pre_backup_dir,
            manifest_backup_id,
            stage,
        )

    try:
        backup_dir = Path(backup_dir).resolve()
        target_root = Path(target_root).resolve()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        return fail("safety_check", [f"Path rollback tidak valid: {exc}"])

    # 1-2. Target/DataRoot/APP_ROOT safety checks (all fail-closed, no writes).
    try:
        app_root = _resolve_app_root()
    except AppBackupSafetyError as exc:
        return fail("safety_check", [str(exc)])
    if target_root == app_root or app_root in target_root.parents:
        return fail(
            "safety_check",
            [
                "Target rollback tidak boleh sama dengan atau berada di dalam "
                "APP_ROOT (repository aplikasi aktif)."
            ],
        )

    try:
        data_root = _resolve_data_root()
    except AppBackupSafetyError as exc:
        return fail("safety_check", [str(exc)])
    if target_root == data_root or data_root in target_root.parents:
        return fail(
            "safety_check",
            ["Target rollback tidak boleh berada di dalam DataRoot."],
        )

    if target_root.exists() and not target_root.is_dir():
        return fail(
            "safety_check",
            [f"Target rollback bukan direktori: {target_root}"],
        )

    # 3. Verify backup before touching anything (manifest paths validated first).
    verification = verify_backup(backup_dir)
    if not verification["valid"]:
        return fail("verify_backup", verification["errors"])

    manifest = verification["manifest"]
    manifest_backup_id = manifest.get("backup_id")
    files = manifest["files"]
    backup_id = manifest["backup_id"]

    # 3b. Validate every restore source/destination path BEFORE any target
    # write, including pre-rollback directory creation.
    restore_path_errors = _validate_restore_paths(files, backup_dir, target_root)
    if restore_path_errors:
        return fail(
            "restore",
            restore_path_errors,
            manifest_backup_id=manifest_backup_id,
        )

    # 4. Pre-rollback: back up current target state before any restore.
    pre_backup_dir: Optional[Path] = None
    if not dry_run:
        pre_name = f".pre-rollback-{backup_id}"
        pre_backup_dir = target_root / pre_name
        try:
            resolved_pre = pre_backup_dir.resolve(strict=False)
        except (OSError, RuntimeError, ValueError) as exc:
            return fail(
                "pre_backup",
                [f"Lokasi pre-rollback tidak dapat divalidasi: {exc}"],
                manifest_backup_id=manifest_backup_id,
            )
        if resolved_pre.parent != target_root or resolved_pre.name != pre_name:
            return fail(
                "pre_backup",
                ["Lokasi pre-rollback tidak berada langsung di bawah target_root."],
                manifest_backup_id=manifest_backup_id,
            )
        if (
            pre_backup_dir.exists()
            or _is_reparse_or_symlink(pre_backup_dir)
            or _path_has_reparse_component(pre_backup_dir, target_root)
        ):
            return fail(
                "pre_backup",
                [
                    f"Cadangan sebelum rollback sudah tersedia: {pre_backup_dir}"
                ],
                manifest_backup_id=manifest_backup_id,
            )

        try:
            pre_backup_dir.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            return fail(
                "pre_backup",
                [
                    f"Cadangan sebelum rollback sudah tersedia: {pre_backup_dir}"
                ],
                manifest_backup_id=manifest_backup_id,
            )
        except Exception as exc:
            return fail(
                "pre_backup",
                [f"Gagal membuat pre-rollback backup: {exc}"],
                manifest_backup_id=manifest_backup_id,
            )

        try:
            if target_root.is_dir():
                current_files = _collect_app_files(target_root)
                for f in current_files:
                    rel = f.relative_to(target_root)
                    dest = pre_backup_dir / rel
                    resolved_dest = dest.resolve(strict=False)
                    if not _is_within(
                        resolved_dest, pre_backup_dir.resolve()
                    ):
                        raise AppBackupSafetyError(
                            f"Tujuan pre-rollback keluar dari folder cadangan: {rel}"
                        )
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, dest)
        except Exception as exc:
            cleanup_error: Optional[str] = None
            try:
                shutil.rmtree(pre_backup_dir)
            except Exception as cleanup_exc:
                cleanup_error = (
                    f"Gagal membersihkan pre-rollback parsial: "
                    f"{pre_backup_dir}: {cleanup_exc}"
                )
            errors = [f"Pre-rollback backup gagal: {exc}"]
            if cleanup_error and pre_backup_dir.exists():
                errors.append(cleanup_error)
                return fail(
                    "pre_backup",
                    errors,
                    pre_backup_dir=pre_backup_dir,
                    manifest_backup_id=manifest_backup_id,
                )
            return fail(
                "pre_backup",
                errors,
                manifest_backup_id=manifest_backup_id,
            )

    # 5. Apply restore (or dry-run report).
    errors: List[str] = []
    stage = "complete"

    for rel, entry in files.items():
        # Defense-in-depth recheck in case the filesystem changed after
        # preflight (for example, a path became a reparse point).
        path_error = _validate_restore_path(rel, backup_dir, target_root)
        if path_error:
            errors.append(path_error)
            stage = "restore"
            break

        if dry_run:
            restored_files.append(rel)
            continue

        src = backup_dir / rel
        dest = target_root / rel
        try:
            _restore_file_atomic(src, dest, entry["sha256"])
        except Exception as exc:
            errors.append(f"Restore gagal untuk {rel}: {exc}")
            stage = "restore"
            break
        restored_files.append(rel)

    if stage == "restore":
        return fail(
            "restore",
            errors,
            pre_backup_dir=pre_backup_dir,
            manifest_backup_id=manifest_backup_id,
        )
    return _rollback_result(
        True,
        errors,
        restored_files,
        dry_run,
        pre_backup_dir,
        manifest_backup_id,
        "complete",
    )


def list_backups(backup_root: Path) -> List[Dict[str, Any]]:
    """List all valid backups under backup_root.

    Returns a list of dicts with backup_id, timestamp, git_revision,
    file_count, and path (as string). Invalid backups are skipped.
    """
    backup_root = Path(backup_root).resolve()
    if not backup_root.is_dir():
        return []

    results: List[Dict[str, Any]] = []
    for child in sorted(backup_root.iterdir()):
        if _is_reparse_or_symlink(child):
            continue
        if not child.is_dir():
            continue
        verification = verify_backup(child)
        if verification["valid"] and verification["manifest"]:
            m = verification["manifest"]
            results.append(
                {
                    "backup_id": m.get("backup_id", child.name),
                    "timestamp": m.get("timestamp", ""),
                    "git_revision": m.get("git_revision"),
                    "file_count": m.get("file_count", 0),
                    "path": str(child),
                }
            )
    return results
