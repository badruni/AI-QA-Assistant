"""Client registry for multi-client isolation (Fase B2.2).

Menyimpan metadata klien pada file
``<DATA_ROOT>/clients/<client_id>/clients.json``.

Semua operasi gagal tertutup (fail-closed):

* Klien yang tidak terdaftar, tidak valid, atau suspended ditolak.
* Tidak ada pembuatan klien otomatis hanya karena folder project diminta.
* Kegagalan membaca atau menulis metadata dianggap kegagalan keras.

ID klien mematuhi aturan yang sama dengan ``data_paths._validate_client_id``:
hanya huruf, angka, underscore, dan strip, maksimal 64 karakter, tanpa
separator atau traversal.
"""

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from core import data_paths
from core.data_paths import _validate_client_id

_CLIENTS_DIR_NAME = "clients"
_CLIENT_FILE_NAME = "clients.json"
_VALID_STATUSES = ("active", "suspended")


def _now():
    return datetime.now(timezone.utc).isoformat()


def _clients_root():
    """Direktori induk semua klien (merujuk data_paths.DATA_ROOT secara dinamis
    agar dapat di-temporary-kan dalam pengujian)."""
    return data_paths.DATA_ROOT / _CLIENTS_DIR_NAME


def _client_dir(client_id):
    return _clients_root() / client_id


def _client_file(client_id):
    return _client_dir(client_id) / _CLIENT_FILE_NAME


def _load_client_metadata(client_id):
    """Baca metadata klien. Gagal tertutup jika klien tidak ada atau rusak."""
    path = _client_file(client_id)
    if not path.is_file():
        raise FileNotFoundError(f"Klien tidak terdaftar: {client_id}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Metadata klien tidak dapat dibaca: {client_id}") from error
    if not isinstance(payload, dict):
        raise ValueError(f"Format metadata klien tidak valid: {client_id}")
    if payload.get("client_id") != client_id:
        raise ValueError(f"Identitas klien tidak sesuai: {client_id}")
    if payload.get("status") not in _VALID_STATUSES:
        raise ValueError(f"Status klien tidak valid: {client_id}")
    return payload


def _atomic_write_json(path, payload):
    temporary_path = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(path.parent),
            prefix=".client_",
            suffix=".tmp",
            delete=False,
        ) as file:
            temporary_path = Path(file.name)
            json.dump(payload, file, indent=2, ensure_ascii=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass


def _is_client_registered(client_id):
    return _client_file(client_id).is_file()


def create_client(client_id, client_name):
    """Daftarkan klien baru dengan status ``active``.

    Raises:
        ValueError: client_id tidak valid, kosong, atau sudah terdaftar.
        FileExistsError: klien dengan ID yang sama sudah terdaftar.
    """
    validated = _validate_client_id(client_id)
    if validated is None:
        raise ValueError("client_id wajib diisi dan tidak boleh None.")
    if _is_client_registered(validated):
        raise FileExistsError(f"Klien sudah terdaftar: {validated}")
    if not isinstance(client_name, str) or not client_name.strip():
        raise ValueError("Nama klien wajib diisi.")
    client_name = client_name.strip()

    payload = {
        "client_id": validated,
        "client_name": client_name,
        "status": "active",
        "created_at": _now(),
    }
    _atomic_write_json(_client_file(validated), payload)
    return dict(payload)


def get_client(client_id):
    """Kembalikan salinan metadata klien. Gagal tertutup jika tidak ditemukan."""
    validated = _validate_client_id(client_id)
    if validated is None:
        raise ValueError("client_id wajib diisi dan tidak boleh None.")
    payload = _load_client_metadata(validated)
    return dict(payload)


def list_clients():
    """Kembalikan daftar metadata semua klien yang terbaca dengan baik."""
    root = _clients_root()
    clients = []
    if not root.is_dir():
        return clients
    for entry in sorted(root.iterdir(), key=lambda item: item.name):
        if not entry.is_dir():
            continue
        client_id = entry.name
        try:
            clients.append(get_client(client_id))
        except (FileNotFoundError, ValueError):
            # Melewati klien yang metadata-nya rusak; integritas
            # per-klien tetap dijaga oleh get_client pada saat akses.
            continue
    return clients


def update_client_status(client_id, status):
    """Ubah status klien ke ``active`` atau ``suspended``.

    Klien yang suspended tidak dapat membuat atau mengakses project melalui
    alur multi-client. Gagal tertutup jika klien tidak terdaftar.
    """
    if status not in _VALID_STATUSES:
        raise ValueError(
            f"Status klien harus salah satu dari: {', '.join(_VALID_STATUSES)}"
        )
    validated = _validate_client_id(client_id)
    if validated is None:
        raise ValueError("client_id wajib diisi dan tidak boleh None.")
    payload = _load_client_metadata(validated)  # fail-closed jika tidak ada
    payload["status"] = status
    _atomic_write_json(_client_file(validated), payload)
    return dict(payload)
