from core.security import sanitize_text as sanitize_sensitive_text
from core.path_safety import resolve_project_directory, resolve_project_path
from core.data_paths import get_projects_dir, PROJECTS_DIR, SYSTEM_LOG_DIR
from core.project_manager import get_project
from datetime import datetime
from pathlib import Path
import re
import threading
import traceback

MAX_LOG_SIZE = 5 * 1024 * 1024  # 5 MB
_WRITE_LOCK = threading.Lock()

# Informasi yang tidak boleh tersimpan dalam log.
SENSITIVE_KEYS = (
    "password", "passwd", "pwd",
    "token", "access_token", "refresh_token",
    "api_key", "apikey",
    "authorization", "cookie", "set-cookie",
    "secret", "client_secret", "signature", "accesskeyid",
    "privatekey", "authentication",
    "session", "sessionid",
    "username", "user_name"
)

_KEY_PATTERN = "|".join(re.escape(key) for key in SENSITIVE_KEYS)

# Menyaring format: password="rahasia" atau "password": "rahasia"
_QUOTED_SECRET = re.compile(
    rf"""(?i)(["']?(?:{_KEY_PATTERN})["']?\s*[:=]\s*)"""
    r"""(["']).*?\2"""
)

# Menyaring format: password=rahasia
_UNQUOTED_SECRET = re.compile(
    rf"""(?i)\b(?:{_KEY_PATTERN})\b\s*[:=]\s*[^\s,;&}}\]]+"""
)

# Menyaring token autentikasi dan parameter URL sensitif.
_BEARER_PATTERN = re.compile(
    r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+"
)

_URL_SECRET = re.compile(
    rf"(?i)([?&](?:{_KEY_PATTERN})=)[^&#\s]+"
)


def sanitize_text(value):
    """Menyaring data sensitif sebelum ditulis ke file log.

    Delegates to core.security.sanitize_text as the single source of truth.
    """
    return sanitize_sensitive_text(value)


def _validate_client_id(client_id):
    """Validasi client_id menggunakan yang sudah ada di data_paths."""
    from core.data_paths import _validate_client_id as _vid
    return _vid(client_id)


def _get_client_log_dir(client_id=None):
    """Kembalikan direktori proyek (induk log) berdasarkan client_id.

    - client_id=None  (default): legacy mode, PROJECTS_DIR.
    - client_id eksplisit: klien harus terdaftar dan active (fail-closed).
      Klien tidak valid, tidak terdaftar, atau suspended menolak dengan
      ValueError; tidak ada fallback diam ke legacy.
    """
    if client_id is None:
        return PROJECTS_DIR  # legacy mode eksplisit
    from core.client_registry import get_client
    client = get_client(client_id)  # fail-closed jika tidak terdaftar/rusak
    if client.get("status") != "active":
        raise ValueError(f"Klien tidak aktif atau tidak ditemukan: {client_id}")
    return get_projects_dir(client_id)


def _get_log_path(folder, prefix, incoming_size=0):
    """Menentukan file log harian berdasarkan batas ukuran."""
    folder.mkdir(parents=True, exist_ok=True)

    date_label = datetime.now().strftime("%Y-%m-%d")
    base_name = f"{prefix}_{date_label}"
    part = 1

    while True:
        if part == 1:
            filename = f"{base_name}.txt"
        else:
            filename = f"{base_name}_part{part}.txt"

        path = folder / filename

        if not path.exists():
            return path

        current_size = path.stat().st_size

        if current_size + incoming_size <= MAX_LOG_SIZE:
            return path

        part += 1


def _write_record(folder, prefix, content):
    """Menambahkan satu catatan ke file log.

    Content is sanitized as free-form text via sanitize_sensitive_text.
    Structured URL sanitization (core.security.sanitize_url) is intentionally
    not applied here because log content is text, not structured URL fields;
    callers requiring URL-specific redaction should sanitize before logging.
    """
    try:
        safe_content = sanitize_sensitive_text(content)
    except Exception:
        print("[LOG ERROR] Sanitization failed. Log entry not written.")
        return

    record = safe_content.rstrip() + "\n\n"
    encoded_size = len(record.encode("utf-8"))

    try:
        with _WRITE_LOCK:
            path = _get_log_path(folder, prefix, encoded_size)

            # Jika satu catatan sendiri melebihi batas, tulis sebagai
            # satu file tersendiri. Batas ukuran adalah target rotasi.
            if encoded_size > MAX_LOG_SIZE:
                timestamp = datetime.now().strftime("%H%M%S_%f")
                path = folder / (
                    f"{prefix}_{datetime.now():%Y-%m-%d}_"
                    f"oversize_{timestamp}.txt"
                )

            with path.open("a", encoding="utf-8") as file:
                file.write(record)
    except OSError as error:
        print(
            "[LOG ERROR] Tidak dapat menulis log. "
            f"Periksa izin folder dan ruang penyimpanan. ({type(error).__name__})"
        )


def write_log(
    level,
    activity,
    explanation,
    causes=None,
    actions=None,
    exception=None
):
    """Menulis System Log."""
    now = datetime.now()

    lines = [
        "=" * 60,
        "AI QA ASSISTANT - SYSTEM LOG",
        "=" * 60,
        f"Tanggal       : {now:%Y-%m-%d}",
        f"Waktu         : {now:%H:%M:%S}",
        f"Status        : {level.upper()}",
        f"Aktivitas     : {activity}",
        "",
        "PENJELASAN:",
        explanation,
    ]

    if causes:
        lines.extend(["", "KEMUNGKINAN PENYEBAB:"])
        lines.extend(f"- {item}" for item in causes)

    if actions:
        lines.extend(["", "SARAN PENANGANAN:"])
        lines.extend(
            f"{index}. {item}"
            for index, item in enumerate(actions, start=1)
        )

    if exception:
        lines.extend(["", "DETAIL TEKNIS:", str(exception)])

    lines.extend(["=" * 60, ""])

    _write_record(SYSTEM_LOG_DIR, "system_log", "\n".join(lines))


def write_project_log(
    project_id,
    level,
    activity,
    explanation,
    causes=None,
    actions=None,
    exception=None,
    client_id=None
):
    """Menulis Project Log ke folder website yang sesuai.

    Args:
        client_id: Optional client identifier. If provided, the log will be
            written to the client's namespace. If None (default), the log
            will be written to the legacy project directory.
    """
    # Mencegah nama project digunakan untuk keluar dari folder projects.
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", str(project_id)):
        log_error(
            "Menulis Project Log",
            "Project ID tidak valid. Project Log tidak ditulis."
        )
        return

    projects_dir = _get_client_log_dir(client_id)

    # Fail-closed: verifikasi kepemilikan project oleh client.
    # Klien lain tidak dapat menulis log ke project milik client pertama.
    if client_id is not None:
        get_project(project_id, client_id=client_id)

    project_folder = resolve_project_directory(
        projects_dir, project_id, require_exists=False
    )

    log_folder = project_folder / "logs"

    now = datetime.now()

    lines = [
        "=" * 60,
        "AI QA ASSISTANT - PROJECT LOG",
        "=" * 60,
        f"Tanggal       : {now:%Y-%m-%d}",
        f"Waktu         : {now:%H:%M:%S}",
        f"Project ID    : {project_id}",
        f"Status        : {level.upper()}",
        f"Aktivitas     : {activity}",
        "",
        "PENJELASAN:",
        explanation,
    ]

    if causes:
        lines.extend(["", "KEMUNGKINAN PENYEBAB:"])
        lines.extend(f"- {item}" for item in causes)

    if actions:
        lines.extend(["", "SARAN PENANGANAN:"])
        lines.extend(
            f"{index}. {item}"
            for index, item in enumerate(actions, start=1)
        )

    if exception:
        lines.extend(["", "DETAIL TEKNIS:", str(exception)])

    lines.extend(["=" * 60, ""])

    _write_record(log_folder, "project_log", "\n".join(lines))


def log_info(activity, explanation):
    write_log("INFO", activity, explanation)


def log_warning(activity, explanation, actions=None):
    write_log(
        "WARNING", activity, explanation, actions=actions
    )


def log_error(
    activity, explanation, causes=None, actions=None, exception=None
):
    write_log(
        "ERROR", activity, explanation,
        causes=causes, actions=actions, exception=exception
    )


def log_exception(activity, exception, explanation, actions=None):
    technical_details = "".join(
        traceback.format_exception(
            type(exception),
            exception,
            exception.__traceback__
        )
    )

    log_error(
        activity=activity,
        explanation=explanation,
        exception=technical_details,
        causes=[
            "Terjadi kesalahan saat aplikasi menjalankan proses.",
            "Lihat DETAIL TEKNIS untuk informasi error."
        ],
        actions=actions or [
            "Baca System Log terbaru.",
            "Periksa file dan konfigurasi yang terkait.",
            "Jika belum terselesaikan, kirim log kepada developer."
        ]
    )


def project_log_info(project_id, activity, explanation):
    write_project_log(project_id, "INFO", activity, explanation)


def project_log_warning(
    project_id, activity, explanation, actions=None
):
    write_project_log(
        project_id, "WARNING", activity, explanation, actions=actions
    )


def project_log_error(
    project_id, activity, explanation,
    causes=None, actions=None, exception=None
):
    write_project_log(
        project_id, "ERROR", activity, explanation,
        causes=causes, actions=actions, exception=exception
    )


def project_log_exception(
    project_id, activity, exception, explanation, actions=None
):
    technical_details = "".join(
        traceback.format_exception(
            type(exception),
            exception,
            exception.__traceback__
        )
    )

    project_log_error(
        project_id=project_id,
        activity=activity,
        explanation=explanation,
        exception=technical_details,
        causes=[
            "Terjadi kesalahan saat pemeriksaan website.",
            "Lihat DETAIL TEKNIS untuk informasi error."
        ],
        actions=actions or [
            "Baca Project Log terbaru.",
            "Periksa kembali konfigurasi project.",
            "Jika belum terselesaikan, kirim log kepada developer."
        ]
    )