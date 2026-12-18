"""AI-assisted User Guide generation (optional, non-breaking).

AI helps generate User Guide content based on actual scanner results and
discovered pages. When AI is unavailable, deterministic templates are used.

Key principles:
- AI ONLY generates content based on actual discovered pages and elements
- AI never invents menu names, button labels, or navigation paths
- All technical data (URLs, HTTP status, element labels) is preserved
- Human approval required before final document
- Falls back to deterministic template when AI unavailable
- Output always marked needs_review
"""
import os

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from core.ai_provider import AIConfig, create_provider, AIProviderUnavailable
from core.document_manager import create_document, create_version
from core.evidence_manager import list_evidence, verify_evidence
from core.findings import Finding
from core.project_manager import get_project, get_project_directory, validate_project_id
from core.security import sanitize_text, sanitize_url
from modules.documentation_generator import _make_web_guide_sections

logger = logging.getLogger(__name__)


# -- Configuration --

@dataclass
class AIUserGuideConfig:
    """Configuration for AI User Guide generation."""

    enabled: bool = False
    provider: str = "ollama"
    model: str = "llama3.2:1b"
    endpoint: str = "http://localhost:11434"
    max_pages: int = 10
    max_elements: int = 20
    temperature: float = 0.0
    timeout: int = 30

    @classmethod
    def from_env(cls):
        from core.ai_provider import AIConfig

        cfg = AIConfig.from_env()

        def _int(value, default=0):
            try:
                return int(value)
            except (TypeError, ValueError):
                return default

        def _float(value, default=0.0):
            try:
                return float(value)
            except (TypeError, ValueError):
                return default

        return cls(
            enabled=cfg.enabled,
            provider=cfg.provider,
            model=cfg.model,
            endpoint=cfg.endpoint,
            max_pages=_int(os.environ.get("AI_QA_GUIDE_MAX_PAGES", "10")),
            max_elements=_int(os.environ.get("AI_QA_GUIDE_MAX_ELEMENTS", "20")),
            temperature=_float(os.environ.get("AI_QA_GUIDE_TEMP", "0.0")),
            timeout=_int(os.environ.get("AI_QA_AI_TIMEOUT"), 30),
        )


# -- AI User Guide Generator --

class AIUserGuideGenerator:
    """AI-assisted User Guide Web generation.

    Generates User Guide content based on actual discovered pages from scanner
    results. AI never invents website structure or element labels.

    Target: UAT_Web and User_Guide_Web document types only (per M4 spec).
    CMS guides are excluded unless needed for feature compatibility.
    """

    def __init__(self, config: AIUserGuideConfig | None = None):
        self.config = config or AIUserGuideConfig.from_env()
        self._provider: Optional[AIProvider] = None
        self._initialize_provider()

    def _initialize_provider(self):
        """Initialize the AI provider if enabled."""
        if not self.config.enabled:
            logger.info("AI User Guide generator disabled per config")
            return

        try:
            self._provider = create_provider(AIConfig(
                enabled=True,
                provider=self.config.provider,
                endpoint=self.config.endpoint,
                model=self.config.model,
                timeout=self.config.timeout,
            ))
            logger.info(f"AI User Guide generator initialized with {self.config.provider}/{self.config.model}")
        except (ValueError, Exception) as e:
            logger.warning(f"Failed to initialize AI provider: {e}")
            self._provider = None
            self.config.enabled = False

    def is_available(self) -> bool:
        """Check if AI User Guide generation is available."""
        return (
            self.config.enabled
            and self._provider is not None
            and hasattr(self._provider, 'is_available')
            and self._provider.is_available()
        )

    def generate_guide(
        self,
        discovery_result: Dict[str, Any],
        scanner_results: Optional[Dict[str, Any]] = None,
        document_type: str = "UAT_Web",
    ) -> Dict[str, Any]:
        """Generate AI-enhanced User Guide.

        Args:
            discovery_result: Results from website discovery/scanner
            scanner_results: Additional scanner observation data
            document_type: "UAT_Web" or "User_Guide_Web" (CMS excluded per M4)

        Returns:
            Dict with 'guide_content' key (marked needs_review) and metadata
        """
        # M4: Only UAT_Web and User_Guide_Web are targets
        allowed_types = {"UAT_Web", "User_Guide_Web"}
        if document_type not in allowed_types:
            logger.warning(f"Document type '{document_type}' not in allowed M4 types: {allowed_types}")
            return {
                "guide_content": "",
                "guide_type": document_type,
                "ai_available": False,
                "ai_requires_review": False,
                "error": f"Document type '{document_type}' not supported in M4. Use UAT_Web or User_Guide_Web.",
            }

        if not self.config.enabled or self._provider is None:
            return self._deterministic_guide(document_type, discovery_result, scanner_results)

        if not self._provider.is_available():
            logger.warning("AI provider not available for User Guide generation")
            return self._deterministic_guide(document_type, discovery_result, scanner_results)

        try:
            guide = self._generate_with_ai(document_type, discovery_result, scanner_results)
            return guide
        except Exception as e:
            logger.error(f"AI User Guide generation failed: {e}")
            return self._deterministic_guide(document_type, discovery_result, scanner_results)

    def _generate_with_ai(
        self,
        document_type: str,
        discovery_result: Dict[str, Any],
        scanner_results: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Generate User Guide using AI provider."""

        # Build context from discovery and scanner results
        context = self._build_guide_context(document_type, discovery_result, scanner_results)

        # Build prompt
        prompt = self._build_guide_prompt(document_type, context)

        # Generate AI response
        raw_response = self._provider.generate(prompt)

        # Parse and validate
        return self._parse_guide_response(raw_response, document_type, discovery_result, scanner_results)

    def _build_guide_context(
        self,
        document_type: str,
        discovery_result: Dict[str, Any],
        scanner_results: Optional[Dict[str, Any]],
    ) -> str:
        """Build context from discovery results for AI prompt.

        Every value inserted into the prompt is sanitized with the project's
        security patterns so cookie/token/secret values never leave the
        application as plain text.
        """
        context_parts = []

        # Basic project/discovery info
        context_parts.append(f"Document Type: {sanitize_text(str(document_type))}")
        base_url = discovery_result.get('base_url', 'N/A')
        context_parts.append(f"Project/URL Base: {sanitize_url(base_url)}")

        # Add discovered pages
        pages = discovery_result.get('pages', [])
        context_parts.append(f"Total Discovered Pages: {len(pages)}")

        # List pages with basic info (limit to max_pages)
        for page in pages[: self.config.max_pages]:
            url = page.get('url') or page.get('page_url') or 'N/A'
            title = page.get('title', 'N/A')
            http_status = page.get('http_status', 'N/A')
            context_parts.append(
                "  - %s (title: %s, status: %s)"
                % (sanitize_url(url), sanitize_text(str(title)),
                   sanitize_text(str(http_status)))
            )

        # Add scanner/observation results if available
        if scanner_results:
            component_counts = scanner_results.get('component_counts', {})
            if isinstance(component_counts, dict):
                safe_counts = {
                    str(sanitize_text(str(k))): sanitize_text(str(v))
                    for k, v in component_counts.items()
                }
                context_parts.append(f"Component Counts: {safe_counts}")

            internal_links = scanner_results.get('internal_links', [])
            if internal_links:
                context_parts.append(f"Internal Links Found: {len(internal_links)}")
                # List a few links
                for link in internal_links[:5]:
                    context_parts.append("    Link: %s" % sanitize_url(link))

        # Add navigation/element info
        page = discovery_result.get('pages', [{}])[0] if discovery_result.get('pages') else {}
        elements = page.get('element_counts', {})
        if isinstance(elements, dict):
            safe_elements = {
                str(sanitize_text(str(k))): sanitize_text(str(v))
                for k, v in elements.items()
            }
            if safe_elements:
                context_parts.append(f"Element Types: {safe_elements}")

        return '\n'.join(context_parts)

    def _build_guide_prompt(
        self,
        document_type: str,
        context: str,
    ) -> str:
        """Build the prompt sent to AI for User Guide generation."""

        return f"""
        Anda adalah penulis teknis yang membuat User Guide Web dalam Bahasa Indonesia.
        Tugas Anda: membuat panduan pengguna berdasarkan halaman yang BENAR-BENAR
        ditemukan oleh scanner, TIDAK mengarang nama menu atau fungsi yang dibuat-up.

        KONTEKS DARI SCANNER:
        {context}

        TASK:
        Buat narasi User Guide Web dalam Bahasa Indonesia yang profesional dan
        ringkas. Panduan harus:
        - Merujuk pada halaman yang BENAR ditemukan scanner
        - Gunakan URL, judul, dan jumlah komponen yang SEBENARNYA dari hasil scanner
        - Jangan mengarang nama menu, tombol, field, prosedur, hak akses,
          atau instruksi pengguna yang tidak terlihat pada konteks scanner
        - Jika bagian tidak memiliki bukti, tandai untuk review manusia
        - Jangan menulis langkah penggunaan kecuali didukung data scanner
        - TANDAI: Semua bagian yang tidak memiliki bukti harus diberi tanda [PERLUNYASAN]

        OUTPUT FORMAT (JSON):
        {{
            "guide_content": "isi narasi user guide",
            "pages_referenced": ["daftar halaman yang merujuk"],
            "elements_referenced": ["daftar elemen yang merujuk"],
            "unverified_sections": ["daftar bagian tanpa bukti"],
            "ai_confidence": "high|medium|low",
            "ai_requires_review": true
        }}
        """

    # Limits used to reject unreasonably large AI responses before they can
    # affect stored documents.
    _MAX_REFERENCE_ITEMS = 1000
    _MAX_STRING_LENGTH = 50000

    @staticmethod
    def _extract_json_object(text):
        """Extract the first balanced top-level JSON object from ``text``.

        Unlike a naive ``\\{[^}]*\\}`` regex this handles nested braces and
        braces that appear inside string values, so a response such as
        ``{"pages_referenced": ["a{b}c"]}`` is parsed correctly instead of
        being truncated at the first closing brace.
        """
        if not isinstance(text, str):
            return None
        start = text.find("{")
        if start == -1:
            return None
        depth = 0
        in_string = False
        escape = False
        for index in range(start, len(text)):
            ch = text[index]
            if escape:
                escape = False
                continue
            if in_string:
                if ch == "\\":
                    escape = True
                elif ch == '"':
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[start:index + 1]
        return None

    def _is_valid_string_list(self, value):
        return (
            isinstance(value, list)
            and len(value) <= self._MAX_REFERENCE_ITEMS
            and all(
                isinstance(item, str) and len(item) <= self._MAX_STRING_LENGTH
                for item in value
            )
        )

    def _parse_guide_response(
        self,
        raw_response: str,
        document_type: str,
        discovery_result: Dict[str, Any],
        scanner_results: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Parse and validate AI response for User Guide generation."""

        # Try to extract JSON
        json_match = self._extract_json_object(raw_response)
        if not json_match:
            logger.warning("AI User Guide response contained no JSON, using deterministic fallback")
            return self._deterministic_guide(document_type, discovery_result, scanner_results)

        try:
            parsed = json.loads(json_match)
        except json.JSONDecodeError:
            logger.warning("AI User Guide JSON parse failed, using deterministic fallback")
            return self._deterministic_guide(document_type, discovery_result, scanner_results)

        if not isinstance(parsed, dict):
            logger.warning("AI User Guide response is not a JSON object, using deterministic fallback")
            return self._deterministic_guide(document_type, discovery_result, scanner_results)

        # Extract fields with defaults
        guide_content = parsed.get("guide_content", "")
        pages_referenced = parsed.get("pages_referenced", [])
        elements_referenced = parsed.get("elements_referenced", [])
        unverified_sections = parsed.get("unverified_sections", [])
        confidence = parsed.get("ai_confidence", "low")
        requires_review = parsed.get("ai_requires_review", True)

        # Validate schema/field types. Any invalid field forces a safe
        # deterministic fallback so malformed AI output never reaches a document.
        if not isinstance(guide_content, str) or len(guide_content) > self._MAX_STRING_LENGTH:
            logger.warning("AI User Guide guide_content has invalid type, using deterministic fallback")
            return self._deterministic_guide(document_type, discovery_result, scanner_results)
        if not self._is_valid_string_list(pages_referenced):
            logger.warning("AI User Guide pages_referenced has invalid type, using deterministic fallback")
            return self._deterministic_guide(document_type, discovery_result, scanner_results)
        if not self._is_valid_string_list(elements_referenced):
            logger.warning("AI User Guide elements_referenced has invalid type, using deterministic fallback")
            return self._deterministic_guide(document_type, discovery_result, scanner_results)
        if not self._is_valid_string_list(unverified_sections):
            logger.warning("AI User Guide unverified_sections has invalid type, using deterministic fallback")
            return self._deterministic_guide(document_type, discovery_result, scanner_results)
        if confidence not in ("high", "medium", "low"):
            logger.warning("AI User Guide ai_confidence has invalid value, using deterministic fallback")
            return self._deterministic_guide(document_type, discovery_result, scanner_results)

        # CRITICAL: requires_review MUST be True - never auto-approve
        if requires_review is False:
            logger.warning("AI attempted to set requires_review=False - overriding to True")
            requires_review = True

        # Build result - preserve all data, add AI narration
        result = {
            "guide_content": guide_content,
            "guide_type": document_type,
            "ai_available": True,
            "ai_requires_review": True,  # ALWAYS True
            "ai_confidence": confidence,
            "ai_source": self.config.provider,
            "ai_model": self.config.model,
            "pages_referenced": pages_referenced,
            "elements_referenced": elements_referenced,
            "unverified_sections": unverified_sections,
        }

        return result

    def _deterministic_guide(
        self,
        document_type: str,
        discovery_result: Dict[str, Any],
        scanner_results: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Generate deterministic User Guide fallback (no AI).

        Uses template-based generation from actual scanner data. Always works
        without AI, internet, or API key.
        """
        # Build guide content from actual discovered pages
        pages = discovery_result.get('pages', [])

        if not pages:
            return {
                "guide_content": "",
                "guide_type": document_type,
                "ai_available": False,
                "ai_requires_review": False,
                "fallback_reason": "Tidak ada halaman yang ditemukan scanner",
                "pages_referenced": [],
                "elements_referenced": [],
                "unverified_sections": [],
            }

        guide_parts = []
        referenced_pages = []
        unverified = []

        for i, page in enumerate(pages[:self.config.max_pages]):
            url = page.get('url', '')
            title = page.get('title', 'Halaman tidak memiliki title')
            elements = page.get('element_counts', {})

            referenced_pages.append(url or f"halaman-{i+1}")

            # Describe the observed page from its actual URL/title. A menu
            # name is never asserted because the scanner did not observe one.
            if url:
                # Extract section from URL path (factual reference only)
                path_parts = url.replace('http://', '').replace('https://', '').split('/')
                section = path_parts[1] if len(path_parts) > 1 else 'halaman'

                part = (
                    f"Halaman {section} ({url}) tercatat pada laporan discovery; "
                    "nama menu dan instruksi pengguna pada halaman ini belum diverifikasi."
                )
            else:
                part = f"Halaman {i+1}: {title} - butuh verifikasi lebih lanjut."

            # Check if we have enough evidence for this page
            http_status_val = page.get("http_status")
            has_evidence = bool(elements) or (http_status_val is not None and http_status_val != "")
            if not has_evidence:
                unverified.append(f"halaman-{i+1}")

            guide_parts.append(part)

        # Join parts into coherent guide
        guide_content = " ".join(guide_parts)

        return {
            "guide_content": guide_content,
            "guide_type": document_type,
            "ai_available": False,
            "ai_requires_review": False,  # Deterministic, no AI review needed
            "pages_referenced": referenced_pages,
            "elements_referenced": [],  # Will be populated from scanner
            "unverified_sections": unverified,
        }


# -- Document integration (B7-3B) -------------------------------------------
#
# Engine level integration: discovery report -> generator -> document_manager.
# Everything in this section is read-only towards source reports and evidence.
# Documents are always stored with status NEEDS_REVIEW; no reviewer, review
# timestamp, or approval is ever fabricated here.


def _page_url(page):
    """Return the observed URL of a report page (generic_uat or discovery)."""
    if isinstance(page, dict):
        return page.get("page_url") or page.get("url") or ""
    return ""


def _load_project_reports(project_id, client_id=None):
    """Read project report files read-only.

    Returns ``(usable, rejected)``. A report whose ``project_id`` does not
    match the requested project is rejected and never used as a source.
    """
    validate_project_id(project_id)
    get_project(project_id, client_id=client_id)
    project_root = get_project_directory(project_id, client_id=client_id)
    root = (project_root / "reports").resolve()
    try:
        root.relative_to(project_root)
    except ValueError:
        raise ValueError("Folder laporan berada di luar proyek.") from None
    if not root.exists():
        return [], []
    if root.is_symlink():
        raise ValueError("Folder laporan tidak boleh berupa symbolic link.")

    usable, rejected = [], []
    for path in sorted(
        root.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True
    ):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict) or payload.get("project_id") != project_id:
            rejected.append(path.name)
            continue
        usable.append((path.name, payload))
    return usable, rejected


def _discovery_source(reports):
    """Return ``(report_name, result)`` from Generic UAT/discovery reports."""
    for name, payload in reports:
        if payload.get("inspection_type") != "generic_uat":
            continue
        result = payload.get("result")
        if isinstance(result, dict) and result.get("pages"):
            return name, result
    for name, payload in reports:
        if payload.get("inspection_type") != "unified_qa":
            continue
        result = payload.get("result")
        if not isinstance(result, dict):
            continue
        embedded = result.get("generic_uat")
        if isinstance(embedded, dict) and embedded.get("pages"):
            return name, embedded
        discovery = result.get("website_discovery")
        if isinstance(discovery, dict) and discovery.get("pages"):
            return name, discovery
    return None, None


def _normalize_pages(result):
    """Map report pages onto the generator's page shape without inventing data."""
    pages = []
    for page in result.get("pages") or []:
        if not isinstance(page, dict):
            continue
        counts = page.get("element_counts") or page.get("component_summary") or {}
        pages.append({
            "url": _page_url(page),
            "title": page.get("title") or "",
            "http_status": page.get("http_status"),
            "element_counts": counts if isinstance(counts, dict) else {},
        })
    return pages


def _evidence_state(project_id, pages, client_id=None):
    """Verify registered evidence through the evidence manager.

    Evidence whose file is missing, invalid, or whose SHA-256 no longer
    matches is reported as unverified and is never counted as verified.
    """
    records = list_evidence(project_id, client_id=client_id)
    verified_ids, unverified_ids, verified_urls = [], [], set()
    for record in records:
        evidence_id = record.get("evidence_id")
        try:
            valid = bool(evidence_id) and verify_evidence(
                project_id, evidence_id, client_id=client_id
            )
        except (KeyError, OSError, TypeError, ValueError):
            valid = False
        if valid:
            verified_ids.append(evidence_id)
            if record.get("evidence_type") == "screenshot" and record.get("page_url"):
                verified_urls.add(record["page_url"])
        else:
            unverified_ids.append(evidence_id or "unknown")

    page_notes = []
    for page in pages:
        url = _page_url(page)
        if not url or url not in verified_urls:
            page_notes.append(
                f"Bukti screenshot untuk halaman {url or '(tanpa URL)'} tidak "
                "tersedia atau tidak lolos verifikasi SHA-256."
            )
    return {
        "evidence_total": len(records),
        "evidence_verified": verified_ids,
        "evidence_unverified": unverified_ids,
        "page_notes": page_notes,
    }


def create_user_guide_web_draft(project_id, client_id=None, document_id=None,
                                generator=None, idempotency_key: str | None = None):
    """Create (or version) an actual ``User_Guide_Web`` document.

    Flow:
      1. Validate ``project_id`` and ``client_id`` against the project store.
      2. Read project reports read-only; reject reports of another project.
      3. Use Generic UAT / discovery pages that actually exist, otherwise
         fail with ``BLOCKED`` and create nothing.
      4. Run :class:`AIUserGuideGenerator` (AI OFF by default, deterministic
         fallback, never a provider/network call while disabled).
      5. Verify evidence existence and SHA-256 through the evidence manager;
         anything unverified is recorded in ``unverified_sections``.
      6. Store the document through ``document_manager`` with status
         ``NEEDS_REVIEW`` (never auto-approved, never DRAFT/APPROVED).

    Args:
        project_id: project identifier.
        client_id: optional client namespace.
        document_id: when given, append a new immutable version instead of
            creating a new document (append-only versioning).
        generator: optional pre-configured ``AIUserGuideGenerator`` (tests).
        idempotency_key: optional key to make a retry of the same logical
            operation return the existing document/version instead of creating
            a duplicate.

    Returns:
        The document record from ``document_manager``.
    """
    validate_project_id(project_id)
    project = get_project(project_id, client_id=client_id)

    reports, rejected = _load_project_reports(project_id, client_id=client_id)
    report_name, discovery = _discovery_source(reports)
    if discovery is None:
        raise ValueError(
            "BLOCKED: laporan Generic UAT/discovery belum tersedia. "
            "Jalankan Generic UAT Inspection terlebih dahulu."
        )

    pages = _normalize_pages(discovery)
    if not pages:
        raise ValueError("BLOCKED: laporan discovery tidak berisi halaman.")

    guide_generator = generator or AIUserGuideGenerator()
    guide = guide_generator.generate_guide(
        {
            "base_url": discovery.get("base_url") or discovery.get("url") or "",
            "pages": pages,
        },
        document_type="User_Guide_Web",
    )
    if guide.get("error"):
        raise ValueError(f"BLOCKED: {guide['error']}")

    evidence = _evidence_state(project_id, pages, client_id=client_id)
    evidence_records = list_evidence(project_id, client_id=client_id)

    # G8: reuse the existing engine section builder so the AI-off path shares
    # the same content model (sections / section count) as
    # documentation_generator.generate_document_draft.
    sections, web_guide_unverified = _make_web_guide_sections(
        project, discovery, evidence_records, client_id=client_id
    )

    unverified = []

    def _add(item):
        text = str(item).strip()
        if text and text not in unverified:
            unverified.append(text)

    for item in guide.get("unverified_sections") or []:
        _add(item)
    for note in evidence["page_notes"]:
        _add(note)
    for item in web_guide_unverified or []:
        _add(item)
    if guide.get("ai_available"):
        _add(
            "Narasi user guide dihasilkan AI dan belum diverifikasi reviewer; "
            "hanya fakta dari laporan discovery yang boleh dipertahankan."
        )
    _add(
        "Draft ini belum ditinjau reviewer; instruksi hanya boleh digunakan "
        "setelah konfirmasi manusia."
    )

    # G10: cross-check AI references against actually discovered pages/elements.
    # Fictional or unknown references are removed and recorded, never silently
    # accepted, and never replaced with invented values.
    source_pages = [url for url in (_page_url(page) for page in pages) if url]
    known_elements = set()
    for page in pages:
        counts = page.get("element_counts") or {}
        if isinstance(counts, dict):
            for key in counts:
                known_elements.add(str(key))

    accepted_pages, discarded_pages = [], []
    for item in guide.get("pages_referenced") or []:
        item = str(item).strip()
        if item and item in source_pages:
            accepted_pages.append(item)
        elif item:
            discarded_pages.append(item)

    accepted_elements, discarded_elements = [], []
    for item in guide.get("elements_referenced") or []:
        item = str(item).strip()
        if item and item in known_elements:
            accepted_elements.append(item)
        elif item:
            discarded_elements.append(item)

    for item in discarded_pages:
        _add(
            "Referensi halaman dari respons AI tidak ditemukan dalam data discovery dan dibuang: %s"
            % item
        )
    for item in discarded_elements:
        _add(
            "Referensi elemen dari respons AI tidak ditemukan dalam data discovery dan dibuang: %s"
            % item
        )

    content = {
        "guide_content": guide.get("guide_content") or "",
        "guide_type": "User_Guide_Web",
        "ai_available": bool(guide.get("ai_available")),
        "ai_requires_review": True,
        "ai_confidence": guide.get("ai_confidence") or "low",
        "ai_source": guide.get("ai_source") or "none",
        "ai_model": guide.get("ai_model") or "",
        "pages_referenced": accepted_pages,
        "elements_referenced": accepted_elements,
        "discarded_pages_referenced": discarded_pages,
        "discarded_elements_referenced": discarded_elements,
        "source_pages": source_pages,
        "source_report": report_name,
        "sections": sections,
    }

    source_summary = {
        "generator": "AIUserGuideGenerator",
        "report_files": [report_name],
        "rejected_report_files": list(rejected),
        "discovery_pages": len(pages),
        "evidence_total": evidence["evidence_total"],
        "evidence_verified": evidence["evidence_verified"],
        "evidence_unverified": evidence["evidence_unverified"],
        "ai_available": bool(guide.get("ai_available")),
    }

    project_name = project.get("project_name") or project_id
    if document_id is None:
        return create_document(
            project_id=project_id,
            document_type="User_Guide_Web",
            title=f"User Guide Web - {project_name}",
            content=content,
            status="NEEDS_REVIEW",
            source_summary=source_summary,
            unverified_sections=unverified,
            client_id=client_id,
            idempotency_key=idempotency_key,
        )
    return create_version(
        project_id=project_id,
        document_id=document_id,
        content=content,
        status="NEEDS_REVIEW",
        source_summary=source_summary,
        unverified_sections=unverified,
        client_id=client_id,
        idempotency_key=idempotency_key,
    )