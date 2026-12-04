"""Create a safe demo bundle from a project or DataRoot directory.

The bundle contains documentation and evidence that are allowed to be shared.
It explicitly excludes browser profiles, authorization records, session data,
credentials, lock files, virtual environments, and other secret-bearing files.

Usage:
    python tools/package_demo_bundle.py --source <project_or_dataroot_dir> --output <bundle.zip>
"""
from __future__ import annotations

import argparse
import hashlib
import os
import zipfile
from pathlib import Path

EXCLUDED_DIR_NAMES = {
    "browser_profile",
    "authorization",
    "logs",
    "__pycache__",
    ".venv",
    ".venv-scanner",
    ".git",
}

EXCLUDED_FILE_SUFFIXES = {".lock", ".tmp", ".pyc", ".pyo"}

SECRET_NAME_TOKENS = (
    "cookie",
    "token",
    "password",
    "secret",
    "session",
    "credential",
    "authorization",
)

SECRET_CONTENT_PATTERNS = (
    "password=",
    "api_key=",
    "apikey=",
    "set-cookie",
    "cookie:",
)


def _is_excluded(path: Path, root: Path) -> bool:
    relative = path.relative_to(root)
    for part in relative.parts:
        if part in EXCLUDED_DIR_NAMES:
            return True
        lowered = part.lower()
        if any(token in lowered for token in SECRET_NAME_TOKENS):
            return True
    if path.suffix.lower() in EXCLUDED_FILE_SUFFIXES:
        return True
    if path.name.startswith("."):
        return True
    return False


def _contains_secret_content(path: Path) -> bool:
    try:
        data = path.read_bytes()
    except OSError:
        return False
    if b"\x00" in data[:1024]:
        return False  # binary; skip text scan
    lowered = data.lower()
    return any(pattern.encode("ascii", "ignore") in lowered for pattern in SECRET_CONTENT_PATTERNS)


def build_bundle(source: Path, output: Path) -> dict:
    source = source.resolve()
    if not source.is_dir():
        raise ValueError(f"Source directory not found: {source}")

    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    entries = []
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(source.rglob("*")):
            if not path.is_file():
                continue
            if _is_excluded(path, source):
                continue
            if _contains_secret_content(path):
                continue
            arcname = path.relative_to(source).as_posix()
            archive.write(path, arcname)
            entries.append(arcname)

    # Verify the bundle contains no forbidden entries.
    forbidden = []
    with zipfile.ZipFile(output, "r") as archive:
        for info in archive.infolist():
            name = info.filename
            parts = name.split("/")
            for part in parts:
                lowered = part.lower()
                if part in EXCLUDED_DIR_NAMES:
                    forbidden.append((name, f"excluded dir: {part}"))
                if any(token in lowered for token in SECRET_NAME_TOKENS):
                    forbidden.append((name, f"secret token in name: {part}"))
                if part.endswith(tuple(EXCLUDED_FILE_SUFFIXES)):
                    forbidden.append((name, f"excluded suffix: {part}"))
    if forbidden:
        output.unlink(missing_ok=True)
        raise RuntimeError("Bundle verification failed: " + "; ".join(f"{n} ({r})" for n, r in forbidden))

    digest = hashlib.sha256()
    with output.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)

    return {
        "source": str(source),
        "output": str(output),
        "file_count": len(entries),
        "sha256": digest.hexdigest(),
        "entries": entries,
    }


def main():
    parser = argparse.ArgumentParser(description="Package a safe demo bundle.")
    parser.add_argument("--source", required=True, help="Project or DataRoot directory to package.")
    parser.add_argument("--output", required=True, help="Output ZIP path.")
    args = parser.parse_args()

    result = build_bundle(Path(args.source), Path(args.output))
    print(f"Bundle created: {result['output']}")
    print(f"Files: {result['file_count']}")
    print(f"SHA-256: {result['sha256']}")
    print("Verification: PASS (no forbidden entries)")


if __name__ == "__main__":
    main()
