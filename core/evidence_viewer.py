"""Read-only helpers for browsing project evidence."""
from core.data_paths import get_projects_dir
from core.evidence_manager import list_evidence
from core.path_safety import resolve_project_directory, resolve_project_path
from core.project_manager import PROJECTS_DIR


def _projects_root(client_id=None):
    """Return the project root for the requested client namespace.

    client_id=None keeps the legacy module-level PROJECTS_DIR. An explicit
    client_id is resolved through core.data_paths.get_projects_dir so that
    validation stays in one place and never falls back to the legacy root.
    """
    if client_id is None:
        return PROJECTS_DIR
    return get_projects_dir(client_id)


def list_project_evidence(project_id, client_id=None):
    """Return registered evidence for one validated project."""
    return tuple(list_evidence(project_id, client_id=client_id))


def get_evidence_details(project_id, evidence_id, client_id=None):
    """Return one evidence record or raise KeyError."""
    for record in list_project_evidence(project_id, client_id=client_id):
        if record.get("evidence_id") == evidence_id:
            return record
    raise KeyError("Evidence ID tidak ditemukan.")


def resolve_evidence_path(project_id, evidence_id, client_id=None):
    """Resolve an indexed file path and enforce project evidence containment."""
    record = get_evidence_details(project_id, evidence_id, client_id=client_id)
    project_dir = resolve_project_directory(
        _projects_root(client_id), project_id, require_exists=True
    )
    evidence_dir = resolve_project_path(project_dir, "evidence")
    candidate = resolve_project_path(evidence_dir, record.get("file_path", ""))
    if not candidate.is_file():
        raise FileNotFoundError("File evidence tidak ditemukan.")
    return candidate
