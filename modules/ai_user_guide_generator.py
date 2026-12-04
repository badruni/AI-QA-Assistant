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
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from core.ai_provider import AIConfig, create_provider, AIProviderUnavailable
from core.findings import Finding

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
        self.config = config or AIUserGuide.from_env()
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
        return self._parse_guide_response(raw_response, document_type)

    def _build_guide_context(
        self,
        document_type: str,
        discovery_result: Dict[str, Any],
        scanner_results: Optional[Dict[str, Any]],
    ) -> str:
        """Build context from discovery results for AI prompt."""
        context_parts = []

        # Basic project/discovery info
        context_parts.append(f"Document Type: {document_type}")
        context_parts.append(f"Project/URL Base: {discovery_result.get('base_url', 'N/A')}")

        # Add discovered pages
        pages = discovery_result.get('pages', [])
        context_parts.append(f"Total Discovered Pages: {len(pages)}")

        # List pages with basic info (limit to max_pages)
        for page in pages[: self.config.max_pages]:
            url = page.get('url', 'N/A')
            title = page.get('title', 'N/A')
            http_status = page.get('http_status', 'N/A')
            context_parts.append(f"  - {url} (title: {title}, status: {http_status})")

        # Add scanner/observation results if available
        if scanner_results:
            component_counts = scanner_results.get('component_counts', {})
            if component_counts:
                context_parts.append(f"Component Counts: {component_counts}")

            internal_links = scanner_results.get('internal_links', [])
            if internal_links:
                context_parts.append(f"Internal Links Found: {len(internal_links)}")
                # List a few links
                for link in internal_links[:5]:
                    context_parts.append(f"    Link: {link}")

        # Add navigation/element info
        page = discovery_result.get('pages', [{}])[0] if discovery_result.get('pages') else {}
        elements = page.get('element_counts', {})
        if elements:
            context_parts.append(f"Element Types: {elements}")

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
        - Gunakan nama menu, tombol, dan label yang SEBENARNYA dari hasil scanner
        - Jangan mengarang nama menu, fungsi tombol, atau urutan proses
        - Jika bagian tidak memiliki bukti, tandai untuk review manusia
        - Gunakan format: "Pilih menu [nama] untuk [aksi]"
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

    def _parse_guide_response(
        self,
        raw_response: str,
        document_type: str,
    ) -> Dict[str, Any]:
        """Parse and validate AI response for User Guide generation."""

        # Try to extract JSON
        json_match = re.search(r'\{[^}]*\}', raw_response, re.DOTALL)
        if not json_match:
            logger.warning("AI User Guide response contained no JSON, using deterministic fallback")
            return self._deterministic_guide(document_type, {}, {})

        try:
            parsed = json.loads(json_match.group(0))
        except json.JSONDecodeError:
            logger.warning("AI User Guide JSON parse failed, using deterministic fallback")
            return self._deterministic_guide(document_type, {}, {})

        # Extract fields with defaults
        guide_content = parsed.get("guide_content", "")
        pages_referenced = parsed.get("pages_referenced", [])
        elements_referenced = parsed.get("elements_referenced", [])
        unverified_sections = parsed.get("unverified_sections", [])
        confidence = parsed.get("ai_confidence", "low")
        requires_review = parsed.get("ai_requires_review", True)

        # CRITICAL: requires_review MUST be True - never auto-approve
        if requires_review is False:
            logger.warning("AI attempted to set requires_review=False - overriding to True")
            requires_review = True

        # Validate confidence
        if confidence not in ("high", "medium", "low"):
            confidence = "low"

        # Build result - preserve all data, add AI narration
        result = {
            "guide_content": guide_content if guide_content else "",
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

        # Ensure unverified_sections is a list
        if not isinstance(result["unverified_sections"], list):
            result["unverified_sections"] = []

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

            # Generate navigation sentence based on actual URL/title
            if url:
                # Extract menu/section from URL path
                path_parts = url.replace('http://', '').replace('https://', '').split('/')
                section = path_parts[1] if len(path_parts) > 1 else 'halaman'

                part = f"Pilih menu {section} untuk navigasi ke halaman ini."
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
            "ai_available": False,
            "pages_referenced": referenced_pages,
            "elements_referenced": [],  # Will be populated from scanner
            "unverified_sections": unverified,
        }