"""Central configuration for external application data.

AI_QA_DATA_DIR is mandatory. Application data must never silently fall
back to the source repository.
"""

import os
import re
from pathlib import Path


APP_ROOT = Path(__file__).resolve().parent.parent


def _validate_client_id(client_id):
    """Validate client_id for path safety.

    - None: legacy mode (single-tenant)
    - Empty string or invalid: raise ValueError
    - Valid alphanumeric/underscore/hyphen strings: allowed as client_id
    """
    if client_id is None:
        return None  # legacy mode
    if not isinstance(client_id, str):
        raise ValueError("client_id harus berupa string atau None.")
    # Tolak separator dan traversal
    if "\\" in client_id or "/" in client_id or ".." in client_id:
        raise ValueError("client_id tidak boleh mengandung separator atau traversal.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", client_id):
        raise ValueError(
            "client_id hanya boleh berisi huruf, angka, underscore, dan "
            "tanda hubung, maksimal 64 karakter."
        )
    return client_id


def get_projects_dir(client_id=None):
    """Kembalikan direktori proyek berdasarkan client_id.

    - client_id=None  (default): path legacy DataRoot/projects
      (kompatibel dengan single-tenant lama).
    - client_id eksplisit: DataRoot/clients/<client_id>/projects
      (untuk multi-klien).

    Validasi client_id dilakukan oleh _validate_client_id.
    Jika client_id=None, perilaku lama tetap berjalan tanpa
    memodifikasi DATA_ROOT atau struktur folder.
    """
    validated = _validate_client_id(client_id)
    if validated is None:
        # Legacy mode: tetap gunakan DATA_ROOT / "projects"
        return DATA_ROOT / "projects"
    # Multi-client mode: clients/<client_id>/projects
    return DATA_ROOT / "clients" / validated / "projects"


def get_clients_dir():
    """Kembalikan direktori induk semua klien (<DATA_ROOT>/clients)."""
    return DATA_ROOT / "clients"


def get_client_dir(client_id):
    """Kembalikan direktori klien (<DATA_ROOT>/clients/<client_id>).

    client_id wajib diisi dan valid; tidak ada fallback ke legacy.
    """
    validated = _validate_client_id(client_id)
    if validated is None:
        raise ValueError("client_id wajib diisi dan tidak boleh None.")
    return get_clients_dir() / validated


def get_data_root():
    """Return a validated external data root or fail closed."""
    configured_root = os.environ.get("AI_QA_DATA_DIR", "").strip()

    if not configured_root:
        raise RuntimeError(
            "AI_QA_DATA_DIR belum dikonfigurasi. "
            "Jalankan aplikasi melalui launcher yang mengatur DataRoot."
        )

    candidate = Path(configured_root).expanduser()

    if not candidate.is_absolute():
        raise ValueError(
            "AI_QA_DATA_DIR harus menggunakan absolute path."
        )

    resolved = candidate.resolve()

    try:
        resolved.relative_to(APP_ROOT.resolve())
    except ValueError:
        return resolved

    raise ValueError(
        "DataRoot tidak boleh berada di dalam direktori repository aplikasi."
    )


DATA_ROOT = get_data_root()
PROJECTS_DIR = get_projects_dir()  # default: legacy mode, None
SYSTEM_LOG_DIR = DATA_ROOT / "logs"