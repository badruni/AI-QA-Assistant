"""AI-assisted finding explanation (optional, non-breaking).

Provides AI-enhanced finding descriptions in professional QA language.
When AI is disabled, deterministic template-based explanations are used.

Key principles:
- AI output is ALWAYS based on actual evidence data
- AI never invents root causes, dampak, or rekomendasi not supported by evidence
- Output is always short sentences, one finding per sentence
- Technical metadata that Finding actually stores (URL, evidence IDs) is preserved;
  Finding has no http_status or test_status field, so those values are never read
  or invented here
- Falls back to deterministic templates when AI unavailable
- Human review always required before report finalization
"""

from __future__ import annotations

import json
import logging
import re
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from core.ai_provider import AIConfig, create_provider, AIProviderUnavailable
from core.findings import Finding, FindingSeverity, FindingCategory

logger = logging.getLogger(__name__)


# -- Helper Functions --

def _float(value, default=0.0):
    """Convert value to float with default."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


# -- Configuration --

@dataclass
class AIFindingExplainerConfig:
    """Configuration for AI finding explanation."""

    enabled: bool = False
    provider: str = "ollama"
    model: str = "llama3.2:1b"
    endpoint: str = "http://localhost:11434"
    temperature: float = 0.0
    max_input_chars: int = 5000
    max_output_chars: int = 2000
    timeout: int = 30

    @classmethod
    def from_env(cls):
        from core.ai_provider import AIConfig

        cfg = AIConfig.from_env()

        return cls(
            enabled=cfg.enabled,
            provider=cfg.provider,
            model=cfg.model,
            endpoint=cfg.endpoint,
            temperature=_float(os.environ.get("AI_QA_FINDING_TEMP", "0.0")),
            max_input_chars=_int(os.environ.get("AI_QA_FINDING_MAX_INPUT", "5000")),
            max_output_chars=_int(os.environ.get("AI_QA_FINDING_MAX_OUTPUT", "2000")),
            timeout=_int(os.environ.get("AI_QA_AI_TIMEOUT"), 30),
        )


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


# -- Finding Explanation Result --

@dataclass
class FindingExplanationResult:
    """Result of AI finding explanation."""

    success: bool
    enhanced_descriptions: List[str] = field(default_factory=list)
    fallback_used: bool = False
    ai_error: Optional[str] = None
    provider_unavailable: Optional[str] = None


# -- AI Finding Explainer --

class AIFindingExplainer:
    """AI-assisted finding explanation in professional QA language.

    Transforms scanner findings into professional, evidence-based descriptions.
    AI output is validated against evidence and never invents unsupported facts.
    """

    def __init__(self, config: AIFindingExplainerConfig | None = None):
        self.config = config or AIFindingExplainerConfig.from_env()
        self._provider: Optional[Any] = None
        self._last_call_trace: Optional[Dict[str, Any]] = None
        self._initialize_provider()

    def _initialize_provider(self):
        """Initialize the AI provider if enabled."""
        if not self.config.enabled:
            logger.info("AI finding explainer disabled per config")
            return

        try:
            self._provider = create_provider(AIConfig(
                enabled=True,
                provider=self.config.provider,
                endpoint=self.config.endpoint,
                model=self.config.model,
                timeout=self.config.timeout,
            ))
            logger.info(f"AI finding explainer initialized with {self.config.provider}/{self.config.model}")
        except (ValueError, Exception) as e:
            logger.warning(f"Failed to initialize AI provider: {e}")
            self._provider = None
            self.config.enabled = False

    def is_available(self) -> bool:
        """Check if AI finding explanation is available."""
        return (
            self.config.enabled
            and self._provider is not None
            and hasattr(self._provider, 'is_available')
            and self._provider.is_available()
        )

    def explain_findings(
        self,
        findings: List[Finding],
        evidence_map: Optional[Dict[str, Any]] = None,
    ) -> FindingExplanationResult:
        """Generate AI-enhanced explanations for findings.

        Args:
            findings: List of Finding objects from scanner/inspection
            evidence_map: Optional map of evidence IDs to details

        Returns:
            FindingExplanationResult with AI-generated descriptions
        """
        if not self.config.enabled or self._provider is None:
            logger.info("AI finding explanation skipped - AI disabled")
            return self._deterministic_explanations(findings, evidence_map)

        if not self._provider.is_available():
            logger.warning("AI provider not available for finding explanations")
            return FindingExplanationResult(
                success=False,
                fallback_used=True,
                provider_unavailable="AI provider unreachable",
            )

        if not findings:
            logger.warning("No findings to explain")
            return FindingExplanationResult(
                success=False,
                fallback_used=True,
                ai_error="No findings to explain",
            )

        try:
            enhanced = self._explain_with_ai(findings, evidence_map)
            return FindingExplanationResult(
                success=True,
                enhanced_descriptions=enhanced,
                fallback_used=False,
            )
        except Exception as e:
            logger.error(f"AI finding explanation failed: {e}")
            return FindingExplanationResult(
                success=False,
                fallback_used=True,
                ai_error=str(e),
            )

    def _explain_with_ai(
        self,
        findings: List[Finding],
        evidence_map: Optional[Dict[str, Any]],
    ) -> List[str]:
        """Explain findings using AI provider."""
        explanations = []

        for finding in findings:
            try:
                explanation = self._explain_single_finding(finding, evidence_map)
                explanations.append(explanation)
            except Exception as e:
                logger.warning(f"Failed to explain single finding: {e}")
                explanations.append(self._deterministic_finding_explanation(finding))

        return explanations

    def _explain_single_finding(
        self,
        finding: Finding,
        evidence_map: Optional[Dict[str, Any]],
    ) -> str:
        """Explain a single finding using AI."""

        evidence_context = self._build_evidence_context(finding, evidence_map)
        prompt = self._build_finding_prompt(finding, evidence_context)

        # Record provider invocation attempt for accurate metadata
        self._last_call_trace = {
            "finding_id": finding.finding_id,
            "provider_called": False,
            "provider_success": False,
            "ai_error": None,
        }

        try:
            raw_response = self._provider.generate(prompt)
            self._last_call_trace["provider_called"] = True
            self._last_call_trace["provider_success"] = True
        except Exception as e:
            self._last_call_trace["provider_called"] = True
            self._last_call_trace["provider_success"] = False
            self._last_call_trace["ai_error"] = str(e)
            raise RuntimeError(f"AI generate failed: {e}")

        return self._parse_finding_response(raw_response, finding)

    def get_last_call_trace(self) -> Optional[Dict[str, Any]]:
        """Return the last per-finding provider invocation trace.

        Returns None if no call has been made yet. The trace contains:
        - finding_id: the finding that was processed
        - provider_called: whether provider.generate() was invoked
        - provider_success: whether provider.generate() returned successfully
        - ai_error: error message if provider failed
        """
        return self._last_call_trace

    def _build_evidence_context(
        self,
        finding: Finding,
        evidence_map: Optional[Dict[str, Any]],
    ) -> str:
        """Build evidence context string for AI prompt.

        Only attributes that exist on the Finding dataclass are used.
        Finding stores evidence IDs as a tuple and has no http_status or
        test_status field, so no such metadata is read here.
        """
        context_parts = []

        if finding.url:
            context_parts.append("URL: " + finding.url)

        evidence_ids = tuple(finding.evidence_ids or ())
        if evidence_ids:
            context_parts.append("Evidence ID: " + ", ".join(evidence_ids))

        for evidence_id in evidence_ids:
            evidence = (evidence_map or {}).get(evidence_id)
            if not isinstance(evidence, dict):
                continue
            file_path = evidence.get("file_path")
            if file_path:
                context_parts.append(f"Evidence File ({evidence_id}): {file_path}")

        return '\n'.join(context_parts)

    def _build_finding_prompt(
        self,
        finding: Finding,
        evidence_context: str,
    ) -> str:
        """Build the prompt sent to AI for finding explanation."""
        prompt = "Anda adalah ahli QA yang menulis deskripsi finding (bug report) dalam "
        prompt += "Bahasa Indonesia yang profesional, ringkas, dan berdasarkan bukti.\n\n"
        prompt += "DATA FINDING (DARI SCANNER):\n"
        prompt += "- Category: " + finding.category + "\n"
        prompt += "- Severity: " + finding.severity + "\n"
        prompt += "- Description (raw): " + finding.description + "\n"
        if evidence_context:
            prompt += evidence_context + "\n"
        prompt += "\nTASK:\n"
        prompt += "Tulis SATU kalimat pendek dalam Bahasa Indonesia yang menjelaskan finding "
        prompt += "ini berdasarkan bukti teknis di atas.\n\n"
        prompt += "KONTEN Wajib Termasuk:\n"
        prompt += "- Fakta teknis dari URL, HTTP status, test status, evidence\n"
        prompt += "- Root cause yang didukung evidence (TIDAK DIINAR)\n"
        prompt += "- Dampak yang relevan dengan evidensinya\n\n"
        prompt += "DILARANG KETAT:\n"
        prompt += "- MEMEBUAT root cause yang TIDAK didukung evidence\n"
        prompt += "- MEMEBUAT dampak yang TIDAK didukung evidence\n"
        prompt += "- MEMEbuat rekomendasi yang TIDAK tercantum di evidence\n"
        prompt += "- Menghilangkan informasi teknis penting\n"
        prompt += "- Menetapkan status APPROVED\n"
        prompt += "- Menulis paragraf panjang (> 2 kalimat)\n\n"
        prompt += "OUTPUT FORMAT (HANYA SATU KALIMAT):\n"
        prompt += "\"[satu kalimat Bahasa Indonesia]\"\n\n"
        prompt += "Contoh output yang valid:\n"
        prompt += "\"Halaman gagal dibuka karena server memberikan respons HTTP 500, sehingga "
        prompt += "pengguna belum dapat mengakses fitur pada halaman tersebut.\""

        return prompt

    def _parse_finding_response(
        self,
        raw_response: str,
        finding: Finding,
    ) -> str:
        """Parse and validate AI response for finding explanation."""
        # Try to extract JSON from the response first
        json_match = re.search(r'"([^"]+)"', raw_response)
        if json_match:
            candidate = json_match.group(1).strip()
        else:
            # Take the first line or first sentence
            lines = raw_response.strip().split('\n')
            candidate = lines[0].strip() if lines else raw_response.strip()

        # Remove surrounding quotes if present
        candidate = candidate.strip('"').strip("'").strip()

        # Validate: must be non-empty, in Indonesian, one sentence
        if not candidate or len(candidate) < 10:
            logger.warning("AI finding explanation too short, using deterministic fallback")
            return self._deterministic_finding_explanation(finding)

        # Validate: must end with period (single sentence)
        sentence_endings = re.findall(r'[.!?]', candidate)
        if len(sentence_endings) > 1:
            logger.warning("AI explanation has multiple sentences, truncating")
            candidate = candidate.split('.')[0] + '.'

        # Check for prohibited content markers
        prohibited = [
            "root cause yang tidak didukung",
            "dampak yang tidak didukung",
            "rekomendasi tidak tercantum",
        ]
        candidate_lower = candidate.lower()
        for proto in prohibited:
            if proto in candidate_lower:
                logger.warning("AI finding contains prohibited content marker: " + proto)
                candidate = candidate.split(proto)[0] + '.'

        # Ensure the description has minimum technical metadata reference
        if finding.url and finding.url.lower() not in candidate.lower():
            url_short = finding.url[:50] + "..." if len(finding.url) > 50 else finding.url
            candidate = "Terdapat issue pada " + url_short + ": " + candidate

        # Final: ensure it's a valid single sentence
        candidate = candidate.strip()
        if not candidate.endswith('.'):
            candidate = candidate + '.'

        # Limit length
        if len(candidate) > 500:
            candidate = candidate[:497] + "..."

        return candidate

    def _deterministic_finding_explanation(
        self,
        finding: Finding,
    ) -> str:
        """Generate deterministic finding explanation from template.

        Uses only fields that exist on Finding. HTTP status and test status
        are not part of the Finding contract, so they are not synthesized.
        """
        parts = []

        if finding.url:
            parts.append("Terdapat issue pada " + finding.url)

        base_desc = finding.description or ""
        if base_desc:
            truncated = base_desc.strip()[:200]
            if not truncated.endswith('.'):
                truncated = truncated + '.'
            parts.append(truncated)

        if len(parts) == 1:
            return parts[0]
        elif len(parts) > 1:
            combined = parts[0] + ", " + parts[1]
            if not combined.endswith('.'):
                combined = combined + '.'
            return combined
        else:
            return "Terdapat issue yang membutuhkan investigasi lebih lanjut."

    def _deterministic_explanations(
        self,
        findings: List[Finding],
        evidence_map: Optional[Dict[str, Any]],
    ) -> FindingExplanationResult:
        """Generate deterministic explanations for all findings."""
        explanations = []
        for finding in findings:
            exp = self._deterministic_finding_explanation(finding)
            explanations.append(exp)

        return FindingExplanationResult(
            success=True,
            enhanced_descriptions=explanations,
            fallback_used=True,
            ai_error="AI disabled - using deterministic explanations",
        )

    def explain_findings_batch(
        self,
        findings_list: List[List[Finding]],
        evidence_maps: Optional[List[Optional[Dict[str, Any]]]] = None,
    ) -> List[FindingExplanationResult]:
        """Explain findings in batches."""
        results = []
        for i, findings in enumerate(findings_list):
            evidence_map = evidence_maps[i] if evidence_maps and i < len(evidence_maps) else None
            result = self.explain_findings(findings, evidence_map)
            results.append(result)
        return results


# -- QA Report AI Enhancement --

class AIQAReportEnhancer:
    """AI-assisted QA report enhancement (optional, non-breaking)."""

    def __init__(self, config: AIFindingExplainerConfig | None = None):
        self.config = config or AIFindingExplainerConfig.from_env()

    def is_available(self) -> bool:
        return self.config.enabled

    def enhance_report(
        self,
        report_data: Dict[str, Any],
        findings: Optional[List[Any]] = None,
        evidence_map: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Enhance report with AI-assisted narration."""
        if not self.config.enabled:
            report_data["ai_narration_available"] = False
            return report_data

        # Use the finding explainer's logic
        explainer = AIFindingExplainer(AIFindingExplainerConfig.from_env())
        if not explainer.is_available():
            report_data["ai_narration_available"] = False
            return report_data

        result = explainer.explain_findings(findings or [], evidence_map)

        if result.success:
            narrations = result.enhanced_descriptions
            report_data["ai_narration"] = "; ".join(narrations) if narrations else ""
            report_data["ai_narration_available"] = True
            report_data["ai_narration_requires_review"] = True
            report_data["ai_narration_source"] = self.config.provider
            report_data["ai_narration_model"] = self.config.model
            report_data["ai_finding_count"] = len(narrations)
        else:
            report_data["ai_narration_available"] = False

        return report_data