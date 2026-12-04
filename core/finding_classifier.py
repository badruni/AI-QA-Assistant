"""Finding classification engine.

Transforms scanner observations into candidate Findings (core/findings.py).
This module performs no network requests and opens no browser. It does not
modify scanner results. Classification is deterministic given the same input.
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, List, Optional
from urllib.parse import urlsplit

from core.findings import (
    Finding,
    FindingCategory,
    FindingConfidence,
    FindingSeverity,
    FindingStatus,
    FindingSource,
    FindingReproducibility,
    FindingStore,
    compute_fingerprint,
    create_finding,
)
from core.result_status import ResultStatus
from core.access_classification import classify_access_restriction


@dataclass(frozen=True)
class ClassificationContext:
    project_id: str
    source: FindingSource
    url: Optional[str] = None
    evidence_ids: tuple = ()
    issue_key: Optional[str] = None
    store: Optional[FindingStore] = None


def _get_store(context: ClassificationContext) -> FindingStore:
    if context.store is not None:
        return context.store
    tmp = Path(tempfile.mkdtemp(prefix="finding_classifier_"))
    project_dir = tmp / context.project_id
    project_dir.mkdir(parents=True, exist_ok=True)
    return FindingStore(project_dir, context.project_id)


def _is_access_restricted_status(status) -> bool:
    return status == ResultStatus.ACCESS_RESTRICTED


def _safe_str(value) -> str:
    return "" if value is None else str(value)


def classify_image_result(result: Any, context: ClassificationContext) -> Optional[Finding]:
    """Classify an image inspection result into a candidate Finding or None."""
    if result is None:
        return None
    status = getattr(result, "status", None)
    if status is None:
        raise ValueError("Result status tidak tersedia.")
    if status == ResultStatus.PASSED:
        return None
    if status in (ResultStatus.ACCESS_RESTRICTED, ResultStatus.BLOCKED):
        return None

    http_status = getattr(result, "http_status", None)
    image_url = getattr(result, "image_url", None) or context.url
    store = _get_store(context)

    if status == ResultStatus.FAILED:
        if isinstance(http_status, int) and http_status >= 400:
            severity = FindingSeverity.HIGH if http_status >= 500 else FindingSeverity.MEDIUM
            return create_finding(
                project_id=context.project_id,
                category=FindingCategory.BROKEN_IMAGE,
                title=f"Gambar tidak dapat dimuat (HTTP {http_status})",
                description=f"Pemeriksaan gambar mengembalikan HTTP {http_status}.",
                severity=severity,
                confidence=FindingConfidence.HIGH,
                status=FindingStatus.CONFIRMED,
                source=context.source,
                url=image_url,
                evidence_ids=context.evidence_ids,
                reproducibility=FindingReproducibility.DETERMINISTIC,
                issue_key=context.issue_key or f"broken_image:{http_status}",
                projects_dir=store.project_dir.parent,
            )
        # Decode failure or other failure without HTTP status.
        return create_finding(
            project_id=context.project_id,
            category=FindingCategory.BROKEN_IMAGE,
            title="Gambar gagal didekode browser",
            description="Gambar selesai dimuat tetapi gagal didekode browser.",
            severity=FindingSeverity.MEDIUM,
            confidence=FindingConfidence.MEDIUM,
            status=FindingStatus.POTENTIAL,
            source=context.source,
            url=image_url,
            evidence_ids=context.evidence_ids,
            reproducibility=FindingReproducibility.UNKNOWN,
            issue_key=context.issue_key or "broken_image:decode",
            projects_dir=store.project_dir.parent,
        )

    if status == ResultStatus.TIMEOUT:
        return create_finding(
            project_id=context.project_id,
            category=FindingCategory.BROKEN_IMAGE,
            title="Pemeriksaan gambar melewati batas waktu",
            description="Pemeriksaan gambar tidak selesai dalam batas waktu.",
            severity=FindingSeverity.LOW,
            confidence=FindingConfidence.LOW,
            status=FindingStatus.NEEDS_REVIEW,
            source=context.source,
            url=image_url,
            evidence_ids=context.evidence_ids,
            reproducibility=FindingReproducibility.UNKNOWN,
            issue_key=context.issue_key or "broken_image:timeout",
            projects_dir=store.project_dir.parent,
        )

    if status == ResultStatus.INCONCLUSIVE:
        return create_finding(
            project_id=context.project_id,
            category=FindingCategory.BROKEN_IMAGE,
            title="Status gambar tidak dapat dipastikan",
            description="Gambar belum selesai dimuat atau lazy loading belum terpicu.",
            severity=FindingSeverity.INFO,
            confidence=FindingConfidence.LOW,
            status=FindingStatus.NEEDS_REVIEW,
            source=context.source,
            url=image_url,
            evidence_ids=context.evidence_ids,
            reproducibility=FindingReproducibility.UNKNOWN,
            issue_key=context.issue_key or "broken_image:inconclusive",
            projects_dir=store.project_dir.parent,
        )

    return None


def classify_link_result(result: Any, context: ClassificationContext) -> Optional[Finding]:
    if result is None:
        return None
    status = getattr(result, "status", None)
    if status is None:
        raise ValueError("Result status tidak tersedia.")
    if status == ResultStatus.PASSED:
        return None
    if status in (ResultStatus.ACCESS_RESTRICTED, ResultStatus.BLOCKED):
        return None

    link_type = getattr(result, "link_type", None)
    link_url = getattr(result, "link_url", None) or context.url
    http_status = getattr(result, "http_status", None)
    store = _get_store(context)

    # Anchor not found is a deterministic failure.
    if link_type == "anchor" and status == ResultStatus.FAILED:
        return create_finding(
            project_id=context.project_id,
            category=FindingCategory.NAVIGATION,
            title="Target anchor tidak ditemukan",
            description="Tautan anchor mengarah ke target yang tidak ada pada halaman.",
            severity=FindingSeverity.LOW,
            confidence=FindingConfidence.HIGH,
            status=FindingStatus.CONFIRMED,
            source=context.source,
            url=link_url,
            evidence_ids=context.evidence_ids,
            reproducibility=FindingReproducibility.DETERMINISTIC,
            issue_key=context.issue_key or "navigation:anchor_not_found",
            projects_dir=store.project_dir.parent,
        )

    # Only internal links are actually inspected.
    if link_type not in (None, "internal"):
        return None

    if status == ResultStatus.FAILED:
        if isinstance(http_status, int) and http_status >= 400:
            severity = FindingSeverity.HIGH if http_status >= 500 else FindingSeverity.MEDIUM
            return create_finding(
                project_id=context.project_id,
                category=FindingCategory.BROKEN_LINK,
                title=f"Tautan tidak dapat diakses (HTTP {http_status})",
                description=f"Pemeriksaan tautan internal mengembalikan HTTP {http_status}.",
                severity=severity,
                confidence=FindingConfidence.HIGH,
                status=FindingStatus.CONFIRMED,
                source=context.source,
                url=link_url,
                evidence_ids=context.evidence_ids,
                reproducibility=FindingReproducibility.DETERMINISTIC,
                issue_key=context.issue_key or f"broken_link:{http_status}",
                projects_dir=store.project_dir.parent,
            )
        return create_finding(
            project_id=context.project_id,
            category=FindingCategory.BROKEN_LINK,
            title="Tautan gagal diperiksa",
            description="Pemeriksaan tautan tidak menghasilkan respons HTTP yang valid.",
            severity=FindingSeverity.MEDIUM,
            confidence=FindingConfidence.MEDIUM,
            status=FindingStatus.POTENTIAL,
            source=context.source,
            url=link_url,
            evidence_ids=context.evidence_ids,
            reproducibility=FindingReproducibility.UNKNOWN,
            issue_key=context.issue_key or "broken_link:unknown",
            projects_dir=store.project_dir.parent,
        )

    if status == ResultStatus.TIMEOUT:
        return create_finding(
            project_id=context.project_id,
            category=FindingCategory.BROKEN_LINK,
            title="Pemeriksaan tautan melewati batas waktu",
            description="Pemeriksaan tautan tidak selesai dalam batas waktu.",
            severity=FindingSeverity.LOW,
            confidence=FindingConfidence.LOW,
            status=FindingStatus.NEEDS_REVIEW,
            source=context.source,
            url=link_url,
            evidence_ids=context.evidence_ids,
            reproducibility=FindingReproducibility.UNKNOWN,
            issue_key=context.issue_key or "broken_link:timeout",
            projects_dir=store.project_dir.parent,
        )

    if status == ResultStatus.INCONCLUSIVE:
        return create_finding(
            project_id=context.project_id,
            category=FindingCategory.BROKEN_LINK,
            title="Status tautan tidak dapat dipastikan",
            description="Tautan mengembalikan redirect atau hasil yang tidak dapat diklasifikasikan.",
            severity=FindingSeverity.INFO,
            confidence=FindingConfidence.LOW,
            status=FindingStatus.NEEDS_REVIEW,
            source=context.source,
            url=link_url,
            evidence_ids=context.evidence_ids,
            reproducibility=FindingReproducibility.UNKNOWN,
            issue_key=context.issue_key or "broken_link:inconclusive",
            projects_dir=store.project_dir.parent,
        )

    return None


def classify_uat_finding(uat_finding: Any, context: ClassificationContext) -> Optional[Finding]:
    if uat_finding is None:
        return None
    issue = getattr(uat_finding, "issue", None) or ""
    page_url = getattr(uat_finding, "page_url", None) or context.url
    element = getattr(uat_finding, "element", None)
    store = _get_store(context)

    category = FindingCategory.ACCESSIBILITY
    title = _safe_str(issue).strip() or "Indikasi struktur/aksesibilitas"
    if element:
        title = f"{title} ({element})"

    return create_finding(
        project_id=context.project_id,
        category=category,
        title=title,
        description="Indikasi dari pemeriksaan DOM yang memerlukan tinjauan manual.",
        severity=FindingSeverity.LOW,
        confidence=FindingConfidence.MEDIUM,
        status=FindingStatus.NEEDS_REVIEW,
        source=context.source,
        url=page_url,
        evidence_ids=context.evidence_ids,
        reproducibility=FindingReproducibility.UNKNOWN,
        issue_key=context.issue_key or f"uat:{issue}:{element}",
        projects_dir=store.project_dir.parent,
    )


def classify_uat_findings(uat_findings: Iterable[Any], context: ClassificationContext) -> List[Finding]:
    results = []
    for item in uat_findings or ():
        f = classify_uat_finding(item, context)
        if f is not None:
            results.append(f)
    return results


def classify_discovery_page(page: Any, context: ClassificationContext) -> Optional[Finding]:
    if page is None:
        return None
    status = getattr(page, "status", None)
    if status is None:
        raise ValueError("Page status tidak tersedia.")
    if status in (ResultStatus.PASSED, ResultStatus.ACCESS_RESTRICTED, ResultStatus.BLOCKED):
        return None
    page_url = getattr(page, "url", None) or getattr(page, "final_url", None) or context.url
    http_status = getattr(page, "http_status", None)
    store = _get_store(context)

    if status == ResultStatus.FAILED:
        if isinstance(http_status, int) and http_status >= 400:
            # Access restriction already excluded; treat as potential navigation issue.
            return create_finding(
                project_id=context.project_id,
                category=FindingCategory.NAVIGATION,
                title=f"Halaman tidak dapat diakses (HTTP {http_status})",
                description="Pemeriksaan navigasi halaman mengembalikan status HTTP error.",
                severity=FindingSeverity.MEDIUM,
                confidence=FindingConfidence.MEDIUM,
                status=FindingStatus.POTENTIAL,
                source=context.source,
                url=page_url,
                evidence_ids=context.evidence_ids,
                reproducibility=FindingReproducibility.DETERMINISTIC,
                issue_key=context.issue_key or f"navigation:{http_status}",
                projects_dir=store.project_dir.parent,
            )
        return create_finding(
            project_id=context.project_id,
            category=FindingCategory.NAVIGATION,
            title="Navigasi halaman gagal",
            description="Navigasi halaman tidak menghasilkan respons HTTP yang valid.",
            severity=FindingSeverity.MEDIUM,
            confidence=FindingConfidence.MEDIUM,
            status=FindingStatus.POTENTIAL,
            source=context.source,
            url=page_url,
            evidence_ids=context.evidence_ids,
            reproducibility=FindingReproducibility.UNKNOWN,
            issue_key=context.issue_key or "navigation:unknown",
            projects_dir=store.project_dir.parent,
        )

    if status == ResultStatus.TIMEOUT:
        return create_finding(
            project_id=context.project_id,
            category=FindingCategory.NAVIGATION,
            title="Navigasi halaman melewati batas waktu",
            description="Navigasi halaman tidak selesai dalam batas waktu.",
            severity=FindingSeverity.LOW,
            confidence=FindingConfidence.LOW,
            status=FindingStatus.NEEDS_REVIEW,
            source=context.source,
            url=page_url,
            evidence_ids=context.evidence_ids,
            reproducibility=FindingReproducibility.UNKNOWN,
            issue_key=context.issue_key or "navigation:timeout",
            projects_dir=store.project_dir.parent,
        )

    if status == ResultStatus.INCONCLUSIVE:
        return create_finding(
            project_id=context.project_id,
            category=FindingCategory.NAVIGATION,
            title="Status navigasi tidak dapat dipastikan",
            description="Hasil navigasi tidak lengkap atau tidak dapat diklasifikasikan.",
            severity=FindingSeverity.INFO,
            confidence=FindingConfidence.LOW,
            status=FindingStatus.NEEDS_REVIEW,
            source=context.source,
            url=page_url,
            evidence_ids=context.evidence_ids,
            reproducibility=FindingReproducibility.UNKNOWN,
            issue_key=context.issue_key or "navigation:inconclusive",
            projects_dir=store.project_dir.parent,
        )

    return None


def classify_authentication_result(result: Any, context: ClassificationContext) -> List[Finding]:
    """Authentication observations are not bugs; return empty list."""
    return []


def classify_access_restriction_result(result: Any, context: ClassificationContext) -> None:
    """Access restrictions are never classified as functional bugs."""
    return None


def classify_result(result: Any, context: ClassificationContext) -> Any:
    """Dispatch classification based on result shape."""
    if result is None:
        return None
    # Image result
    if hasattr(result, "image_url") and hasattr(result, "status"):
        return classify_image_result(result, context)
    # Link result
    if hasattr(result, "link_url") and hasattr(result, "link_type"):
        return classify_link_result(result, context)
    # UAT finding (has issue + element)
    if hasattr(result, "issue") and hasattr(result, "category") and hasattr(result, "element"):
        return classify_uat_finding(result, context)
    # Discovery page (has page_url/final_url + page_type maybe)
    if hasattr(result, "final_url") and hasattr(result, "page_type"):
        return classify_discovery_page(result, context)
    # Authentication result (has classification/confidence/pages)
    if hasattr(result, "classification") and hasattr(result, "confidence") and hasattr(result, "pages"):
        return classify_authentication_result(result, context)
    return None


def classify_results(results: Iterable[Any], context: ClassificationContext) -> List[Finding]:
    out: List[Finding] = []
    for r in results or ():
        res = classify_result(r, context)
        if isinstance(res, list):
            out.extend(res)
        elif res is not None:
            out.append(res)
    return out
