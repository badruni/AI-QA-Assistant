"""AI-assisted QA Report enhancement (optional, non-breaking).

Enhances QA reports with AI-generated narration in professional Indonesian
language. All technical data (counts, statuses, evidence IDs, URLs) is
preserved. AI output always marked needs_review for human validation.

Key principles:
- AI only adds narration based on existing findings and evidence
- AI never invents root causes, dampak, or rekomendasi not in evidence
- Technical metadata (URL, HTTP status, test status, evidence ID) preserved
- Output always marked requires_human_review
- Falls back to deterministic narration when AI unavailable
"""
import os

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from core.ai_provider import AIConfig, create_provider, AIProviderUnavailable
from core.findings import Finding, FindingSeverity, FindingCategory

logger = logging.getLogger(__name__)


@dataclass
class AIQAReportConfig:
    """Configuration for AI QA report enhancement."""

    enabled: bool = False
    provider: str = "ollama"
    model: str = "llama3.2:1b"
    endpoint: str = "http://localhost:11434"
    temperature: float = 0.0
    max_input_chars: int = 8000
    max_output_chars: int = 3000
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
            temperature=_float(os.environ.get("AI_QA_REPORT_TEMP", "0.0")),
            max_input_chars=_int(os.environ.get("AI_QA_REPORT_MAX_INPUT", "8000")),
            max_output_chars=_int(os.environ.get("AI_QA_REPORT_MAX_OUTPUT", "3000")),
            timeout=_int(os.environ.get("AI_QA_AI_TIMEOUT"), 30),
        )


class AIQAReportEnhancer:
    """AI-assisted QA report enhancement."""

    def __init__(self, config: AIQAReportConfig | None = None):
        self.config = config or AIQAReportConfig.from_env()
        self._provider: Optional[Any] = None
        self._initialize_provider()

    def _initialize_provider(self):
        if not self.config.enabled:
            return
        try:
            self._provider = create_provider(AIConfig(
                enabled=True,
                provider=self.config.provider,
                endpoint=self.config.endpoint,
                model=self.config.model,
                timeout=self.config.timeout,
            ))
            logger.info(f"AI QA report enhancer initialized with {self.config.provider}/{self.config.model}")
        except (ValueError, Exception) as e:
            logger.warning(f"Failed to initialize AI provider: {e}")
            self._provider = None
            self.config.enabled = False

    def is_available(self) -> bool:
        return (
            self.config.enabled
            and self._provider is not None
            and hasattr(self._provider, 'is_available')
            and self._provider.is_available()
        )

    def enhance_report(
        self,
        report_data: Dict[str, Any],
        findings: Optional[List[Any]] = None,
        evidence_map: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Enhance report with AI-assisted narration.

        All technical data preserved. AI narration added and marked needs_review.
        """
        if not self.config.enabled or self._provider is None:
            report_data["ai_narration_available"] = False
            return report_data

        if not self._provider.is_available():
            logger.warning("AI provider not available for QA report enhancement")
            report_data["ai_narration_available"] = False
            return report_data

        if not findings:
            # Still try to generate general narration from report metadata
            try:
                narration = self._generate_general_narration(report_data)
                report_data["ai_narration"] = narration
                report_data["ai_narration_available"] = True
                report_data["ai_narration_requires_review"] = True
                report_data["ai_narration_source"] = self.config.provider
                report_data["ai_narration_model"] = self.config.model
            except Exception as e:
                logger.error(f"AI general narration failed: {e}")
                report_data["ai_narration_available"] = False
            return report_data

        try:
            # Generate AI-assisted narration for each finding
            narrations = self._generate_finding_narrations(findings)

            # Build enhanced report
            report_data["ai_narration"] = "; ".join(narrations)
            report_data["ai_narration_available"] = True
            report_data["ai_narration_requires_review"] = True  # ALWAYS
            report_data["ai_narration_source"] = self.config.provider
            report_data["ai_narration_model"] = self.config.model
            report_data["ai_finding_count"] = len(narrations)

        except Exception as e:
            logger.error(f"AI QA report enhancement failed: {e}")
            report_data["ai_narration_available"] = False

        return report_data

    def _generate_finding_narrations(self, findings: List[Any]) -> List[str]:
        """Generate AI-assisted narrations for each finding."""
        if not self._provider:
            return []

        narrations = []
        for finding in findings:
            try:
                narration = self._generate_single_finding_narration(finding)
                narrations.append(narration)
            except Exception as e:
                logger.warning(f"Failed to generate narration for finding: {e}")
                # Fallback to deterministic
                narrations.append(self._deterministic_finding_narration(finding))
        return narrations

    def _generate_single_finding_narration(self, finding: Any) -> str:
        """Generate narration for a single finding using AI."""

        # Build context from finding
        context_parts = []

        if hasattr(finding, 'url') and finding.url:
            context_parts.append(f"URL: {finding.url}")
        if hasattr(finding, 'http_status') and finding.http_status is not None:
            context_parts.append(f"HTTP Status: {finding.http_status}")
        if hasattr(finding, 'description') and finding.description:
            context_parts.append(f"Deskripsi: {finding.description}")
        if hasattr(finding, 'category') and finding.category:
            context_parts.append(f"Kategori: {finding.category}")
        if hasattr(finding, 'severity') and finding.severity:
            context_parts.append(f"Severitas: {finding.severity}")

        context = '\n'.join(context_parts)

        # Build prompt
        prompt = f"""
        Anda adalah ahli QA menulis narasi laporan dalam Bahasa Indonesia.

        DATA FINDING:
        {context}

        TASK: Tulis satu kalimat pendek dalam Bahasa Indonesia yang menjeliskan
        finding ini berdasarkan bukti teknis di atas.

        DILARANG:
        - Memblokir atau membuat root cause yang tidak didukung evidence
- Memblak dampak yang tidak didukung evidence
- Menambah informasi teknis yang tidak ada di evidence
- Menetapkan status APPROVED

        OUTPUT: HANYA SATU KALIMAT, akhiri dengan titik.
        """

        try:
            raw = self._provider.generate(prompt)
        except Exception:
            raise

        # Parse - extract the sentence
        # Look for content in quotes or first sentence
        import re
        match = re.search(r'[\"]([^"]+)[\"]', raw)
        if match:
            sentence = match.group(1).strip()
        else:
            # Take first sentence
            sentences = raw.split('.')
            sentence = sentences[0].strip() if sentences else raw.strip()

        # Ensure it ends with period
        if not sentence.endswith('.'):
            sentence = sentence + '.'

        # Minimum length check
        if len(sentence) < 10:
            raise ValueError("AI narration too short")

        return sentence

    def _generate_general_narration(self, report_data: Dict[str, Any]) -> str:
        """Generate general AI narration from report metadata."""
        # Build summary from report data
        total = report_data.get('total', 0)
        passed = report_data.get('passed', 0)
        failed = report_data.get('failed', 0)
        skipped = report_data.get('skipped', 0)

        parts = []
        if total > 0:
            parts.append(f"Total kasus pengujian: {total}")
        if passed >= 0:
            parts.append(f"Kasus lulus: {passed}")
        if failed >= 0:
            parts.append(f"Kasus gagal: {failed}")
        if skipped >= 0:
            parts.append(f"Kasus dikecualikan: {skipped}")

        # Join into single sentence
        narration = ". ".join(parts)
        if not narration.endswith('.'):
            narration = narration + '.'

        return narration

    def _deterministic_finding_narration(self, finding: Any) -> str:
        """Deterministic fallback for finding narration."""
        parts = []

        if hasattr(finding, 'url') and finding.url:
            parts.append(f"Terdapat issue pada {finding.url}")

        if hasattr(finding, 'http_status') and finding.http_status is not None:
            parts.append(f"server memberikan respons HTTP {finding.http_status}")

        if hasattr(finding, 'description') and finding.description:
            desc = finding.description[:150]
            if not desc.endswith('.'):
                desc = desc + '.'
            parts.append(desc)

        if not parts:
            return "Terdapat issue yang membutuhkan investigasi lebih lanjut."

        # Combine first two parts
        if len(parts) == 1:
            return parts[0]
        else:
            combined = f"{parts[0]}, {parts[1]}"
            if not combined.endswith('.'):
                combined = combined + '.'
            return combined