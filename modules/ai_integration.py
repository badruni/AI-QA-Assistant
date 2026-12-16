"""Main AI integration module for M4.

Provides optional AI enhancements to the QA workflow without breaking
existing functionality when AI is disabled.

Principles:
- AI is COMPLETELY optional - app works without it
- AI never auto-approves or auto-executes
- AI output always marked needs_review for human validation
- Falls back to deterministic/template behavior when AI unavailable
- API key via OPENROUTER_API_KEY environment variable only
- No mandatory internet/dependencies
"""

from __future__ import annotations

import os
import logging
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Tuple

from core.ai_provider import AIConfig, create_provider, AIProviderUnavailable
from core.evidence_manager import verify_evidence
from core.findings import Finding

from modules.ai_scenario_enhancer import AIScenarioEnhancer, AIScenarioEnhancerConfig
from modules.ai_finding_explainer import AIFindingExplainer, AIFindingExplainerConfig
from modules.ai_user_guide_generator import AIUserGuideGenerator, AIUserGuideConfig
from modules.ai_q_report_enhancer import AIQAReportEnhancer

logger = logging.getLogger(__name__)


# -- Evidence Validation Gate --

@dataclass
class EvidenceValidationResult:
    """Hasil validasi evidence per finding untuk Evidence Validation Gate."""

    finding_id: str
    valid_evidence_ids: Tuple[str, ...]
    invalid_evidence_ids: Dict[str, str]
    evidence_validation_status: str  # VALID, PARTIAL, INVALID, NOT_PROVIDED
    ai_safe: bool
    ai_called: bool = False
    ai_execution_status: str = "NOT_CALLED"  # NOT_CALLED / SUCCESS / FAILED
    fallback_used: bool = False
    review_required: bool = False
    validation_details: Tuple[Dict[str, str], ...] = ()
    error: Optional[str] = None


def _validate_evidence_for_finding(
    project_id: str,
    finding_id: Optional[str],
    evidence_ids: Tuple[str, ...],
    evidence_map: Optional[Dict[str, Any]],
    client_id: Optional[str] = None,
) -> EvidenceValidationResult:
    """Validasi evidence untuk satu finding secara independen.

    Memastikan setiap evidence_id:
    1. Terdaftar di evidence_map
    2. File fisik masih ada (verify_evidence)
    3. SHA-256 cocok (verify_evidence)
    4. Path aman, bukan symlink (verify_evidence)
    5. Project/client sesuai (verify_evidence dengan client_id)

    Tidak menggunakan evidence_map sebagai sumber kebenaran yang menggantikan
    evidence index - verify_evidence selalu dipanggil untuk verifikasi fisik.
    """
    # NOT_PROVIDED jika tidak ada evidence_id
    if not evidence_ids:
        return EvidenceValidationResult(
            finding_id=finding_id,
            valid_evidence_ids=(),
            invalid_evidence_ids={},
            evidence_validation_status="NOT_PROVIDED",
            ai_safe=False,
            ai_called=False,
            fallback_used=False,
            review_required=True,
            validation_details=(
                {"evidence_id": None, "reason": "no_evidence_provided"},
            ),
            error=None,
        )

    valid_ids = []
    invalid_ids = {}
    details = []

    for eid in evidence_ids:
        # Cek apakah ada di evidence_map
        if evidence_map is None or eid not in evidence_map:
            invalid_ids[eid] = "not_registered"
            details.append({"evidence_id": eid, "reason": "not_registered"})
            continue

        # Cek verifikasi fisik (file exists, SHA-256, path safety, symlink, project/client)
        try:
            verified = verify_evidence(project_id, eid, client_id=client_id)
        except KeyError:
            invalid_ids[eid] = "not_registered"
            details.append({"evidence_id": eid, "reason": "not_registered"})
            continue
        except Exception as exc:
            invalid_ids[eid] = "verification_error"
            details.append({"evidence_id": eid, "reason": f"verification_error: {exc}"})
            continue

        if verified:
            valid_ids.append(eid)
            details.append({"evidence_id": eid, "reason": "verified"})
        else:
            invalid_ids[eid] = "file_missing_or_hash_mismatch"
            details.append({"evidence_id": eid, "reason": "file_missing_or_hash_mismatch"})

    # Klasifikasi status
    if invalid_ids and valid_ids:
        status = "PARTIAL"
    elif invalid_ids and not valid_ids:
        status = "INVALID"
    else:
        status = "VALID"

    return EvidenceValidationResult(
        finding_id=finding_id,
        valid_evidence_ids=tuple(valid_ids),
        invalid_evidence_ids=invalid_ids,
        evidence_validation_status=status,
        ai_safe=(status == "VALID"),
        ai_called=False,
        fallback_used=False,
        review_required=(status in ("PARTIAL", "INVALID", "NOT_PROVIDED")),
        validation_details=tuple(details),
        error=None,
    )





# -- Configuration --

@dataclass
class AIIntegrationConfig:
    """Overall AI integration configuration."""

    # Global enable/disable
    ai_enabled: bool = False

    # Provider configuration
    ai_provider: str = "ollama"  # "ollama" or "openrouter"
    ai_model: str = "llama3.2:1b"
    ai_endpoint: str = "http://localhost:11434"

    # Sub-module configs
    scenario_enhancement: AIScenarioEnhancerConfig = field(default_factory=AIScenarioEnhancerConfig)
    finding_explanation: AIFindingExplainerConfig = field(default_factory=AIFindingExplainerConfig)
    user_guide_generation: AIUserGuideConfig = field(default_factory=AIUserGuideConfig)

    # Report enhancement
    qa_report_enhancement: bool = True

    # Always fallback when AI unavailable
    fallback_to_deterministic: bool = True

    @classmethod
    def from_env(cls):
        """Create config from environment variables."""

        def _bool(value, default=False):
            if value is None:
                return default
            return value.strip().lower() in ("1", "true", "yes", "on")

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

        # Global AI enable/disable from env
        ai_enabled = _bool(os.environ.get("AI_QA_AI_ENABLED"), False)

        # Provider selection
        provider = os.environ.get("AI_QA_AI_PROVIDER", "ollama").strip().lower()
        if provider not in ("ollama", "openrouter"):
            provider = "ollama"  # Default to safe option

        # Endpoint
        endpoint = os.environ.get("AI_QA_AI_ENDPOINT", "http://localhost:11434").strip()

        # Model
        model = os.environ.get("AI_QA_AI_MODEL", "llama3.2:1b").strip()

        # Build sub-configs
        scenario_cfg = AIScenarioEnhancerConfig.from_env()
        finding_cfg = AIFindingExplainerConfig.from_env()
        guide_cfg = AIUserGuideConfig.from_env()

        return cls(
            ai_enabled=ai_enabled,
            ai_provider=provider,
            ai_model=model,
            ai_endpoint=endpoint,
            scenario_enhancement=scenario_cfg,
            finding_explanation=finding_cfg,
            user_guide_generation=guide_cfg,
            qa_report_enhancement=_bool(os.environ.get("AI_QA_REPORT_ENHANCE", "true")),
            fallback_to_deterministic=True,
        )


# -- AI Integration Manager --

class AIIntegrationManager:
    """Manager for optional AI enhancements in QA workflow.

    All enhancements are optional. When AI is disabled or unavailable,
    the workflow continues completely with deterministic/template behavior.
    """

    def __init__(
        self,
        config: AIIntegrationConfig | None = None,
        client_id: Optional[str] = None,
    ):
        self.config = config or AIIntegrationConfig.from_env()
        # Optional tenant context for the Evidence Validation Gate.
        # None keeps the legacy single-tenant behaviour; an explicit value is
        # forwarded unchanged to verify_evidence() and never falls back to the
        # legacy namespace.
        self._client_id = client_id
        self._scenario_enhancer: Optional[AIScenarioEnhancer] = None
        self._finding_explainer: Optional[AIFindingExplainer] = None
        self._user_guide_generator: Optional[AIUserGuideGenerator] = None
        self._qa_report_enhancer: Optional[AIQAReportEnhancer] = None
        self._initialized = False
        self._initialize()

    def _initialize(self):
        """Initialize AI components if enabled."""
        if not self.config.ai_enabled:
            logger.info("AI integration disabled per global config")
            return

        # Initialize scenario enhancer
        try:
            self._scenario_enhancer = AIScenarioEnhancer(
                self.config.scenario_enhancement
            )
            logger.info("AI scenario enhancer ready")
        except Exception as e:
            logger.warning(f"Failed to initialize scenario enhancer: {e}")
            self._scenario_enhancer = None

        # Initialize finding explainer
        try:
            self._finding_explainer = AIFindingExplainer(
                self.config.finding_explanation
            )
            logger.info("AI finding explainer ready")
        except Exception as e:
            logger.warning(f"Failed to initialize finding explainer: {e}")
            self._finding_explainer = None

        # Initialize User Guide generator
        try:
            self._user_guide_generator = AIUserGuideGenerator(
                self.config.user_guide_generation
            )
            logger.info("AI User Guide generator ready")
        except Exception as e:
            logger.warning(f"Failed to initialize User Guide generator: {e}")
            self._user_guide_generator = None

        # Initialize QA report enhancer
        try:
            self._qa_report_enhancer = AIQAReportEnhancer(
                self.config.finding_explanation
            )
            logger.info("AI QA report enhancer ready")
        except Exception as e:
            logger.warning(f"Failed to initialize QA report enhancer: {e}")
            self._qa_report_enhancer = None

        self._initialized = True
        logger.info("AI integration manager initialized")

    def is_ai_available(self) -> bool:
        """Check if AI is globally enabled and at least one component works."""
        if not self.config.ai_enabled:
            return False
        if not self._initialized:
            return False

        # Check if any component is available
        components_available = False
        if self._scenario_enhancer and self._scenario_enhancer.is_available():
            components_available = True
        if self._finding_explainer and self._finding_explainer.is_available():
            components_available = True
        if self._user_guide_generator and self._user_guide_generator.is_available():
            components_available = True
        if self._qa_report_enhancer and self._qa_report_enhancer.config.enabled:
            components_available = True

        return components_available

    # --- Scenario Generation Enhancement ---

    def enhance_scenarios(
        self,
        rule_scenarios: List[Dict[str, Any]],
        scanner_results: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Enhance scenarios with AI narration.

        Returns dict with 'enhanced_scenarios' and enhancement metadata.
        When AI unavailable, returns original scenarios marked for review.
        """
        if not self._scenario_enhancer:
            return {
                "enhanced_scenarios": rule_scenarios,
                "ai_used": False,
                "fallback": True,
                "reason": "AI scenario enhancer not initialized",
            }

        result = self._scenario_enhancer.enhance_scenarios(
            rule_scenarios, scanner_results
        )

        return {
            "enhanced_scenarios": result.enhanced_scenarios,
            "ai_used": result.success and not result.fallback_used,
            "fallback": result.fallback_used,
            "ai_error": result.ai_error,
            "provider_unavailable": result.provider_unavailable,
            "requires_human_review": True,  # ALWAYS
        }

    def generate_ai_scenarios(
        self,
        discovery_result: Dict[str, Any],
        image_results: Optional[Dict[str, Any]] = None,
        link_results: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate AI-enhanced scenarios based on discovery data.

        Always combines with rule-based generator. AI scenarios never replace
        rule-based, always go through human review.
        """
        if not self._scenario_enhancer:
            return {
                "scenarios": rule_based_generate_fallback(discovery_result),
                "ai_used": False,
                "fallback": True,
                "reason": "AI not available",
            }

        # Get rule-based scenarios first
        from core.test_scenario_generator import generate_test_scenarios as rule_based_generate
        rule_scenarios = rule_based_generate(discovery_result, image_results, link_results)

        # Then enhance with AI
        result = self._scenario_enhancer.enhance_scenarios(rule_scenarios, discovery_result)

        scenarios = result.enhanced_scenarios if result.success and not result.fallback_used else rule_scenarios

        return {
            "scenarios": scenarios,
            "ai_used": result.success and not result.fallback_used,
            "fallback": result.fallback_used or result.ai_error is not None,
            "ai_error": result.ai_error,
            "requires_human_review": True,
        }

    # --- Finding Explanation Enhancement ---

    def explain_findings(
        self,
        findings: List[Any],
        evidence_map: Optional[Dict[str, Any]] = None,
        client_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Explain findings with AI-assisted QA language.

        Returns dict with 'explanations' list. Each explanation is based on
        actual evidence. AI output always marked needs_review.

        Contract: 'explanations' is always aligned one-to-one with 'findings'.
        Any finding without an AI explanation receives the deterministic
        template explanation when fallback is enabled, otherwise an empty
        string. No exception from the AI layer is allowed to escape.

        Tenant context for evidence verification is resolved in this order:
        the explicit ``client_id`` argument, then the manager-level
        ``client_id`` passed to the constructor, then an optional ``client_id``
        attribute on the finding. ``None`` means legacy single-tenant
        behaviour and is never treated as a specific client identity.
        """
        # STEP 1: Validasi evidence per finding (selalu berjalan, meskipun evidence_map None/{})
        # Metadata disimpan sebagai list paralel dengan findings, bukan dict keyed finding_id,
        # agar dua finding dengan finding_id sama tetap memiliki metadata independen.
        validation_results: List[EvidenceValidationResult] = []

        manager_client_id = (
            client_id if client_id is not None else getattr(self, "_client_id", None)
        )

        for finding in findings:
            evidence_ids = tuple(getattr(finding, "evidence_ids", ()) or ())
            # Ambil project_id dari finding (tidak ada fallback ke "DEFAULT")
            # Jika project context tidak tersedia, validasi evidence akan gagal secara aman
            finding_project_id = getattr(finding, "project_id", None)
            finding_client_id = getattr(finding, "client_id", None)
            effective_client_id = (
                manager_client_id
                if manager_client_id is not None
                else finding_client_id
            )

            vr = _validate_evidence_for_finding(
                project_id=finding_project_id,
                finding_id=getattr(finding, "finding_id", None),
                evidence_ids=evidence_ids,
                evidence_map=evidence_map,
                client_id=effective_client_id,
            )
            validation_results.append(vr)

        # STEP 2: Pisahkan findings yang valid dari yang tidak valid
        valid_findings: List[tuple] = []
        invalid_findings: List[tuple] = []

        for i, f in enumerate(findings):
            vr = validation_results[i]
            if vr.evidence_validation_status == "VALID":
                valid_findings.append((i, f))
            else:
                invalid_findings.append((i, f))

        # STEP 3: Panggil AI hanya untuk valid_findings, satu per satu
        ai_descriptions: List[Optional[str]] = [None] * len(findings)
        ai_error_global = None
        provider_unavailable_global = None
        ai_used_any = False
        fallback_used_any = False

        if valid_findings and self._finding_explainer:
            if not self._finding_explainer.is_available():
                provider_unavailable_global = "AI provider unreachable"
            else:
                for i, f in valid_findings:
                    vr = validation_results[i]

                    # Bangun filtered evidence_map hanya untuk finding ini
                    filtered_em: Dict[str, Any] = {}
                    if evidence_map:
                        for eid in vr.valid_evidence_ids:
                            if eid in evidence_map:
                                filtered_em[eid] = evidence_map[eid]

                    # Panggil explainer untuk satu finding saja
                    try:
                        explainer_result = self._finding_explainer.explain_findings(
                            [f], filtered_em
                        )

                        # Ambil trace akurat dari provider invocation
                        trace = self._finding_explainer.get_last_call_trace()
                        if trace:
                            vr.ai_called = trace.get("provider_called", False)
                            if trace.get("provider_called") and trace.get("provider_success"):
                                vr.ai_execution_status = "SUCCESS"
                            elif trace.get("provider_called") and not trace.get("provider_success"):
                                vr.ai_execution_status = "FAILED"
                            else:
                                vr.ai_execution_status = "NOT_CALLED"
                            if trace.get("ai_error"):
                                vr.error = trace["ai_error"]
                        else:
                            # Fallback jika trace tidak tersedia (seharusnya tidak terjadi)
                            vr.ai_called = False
                            vr.ai_execution_status = "NOT_CALLED"

                        if vr.ai_called and vr.ai_execution_status == "SUCCESS" and not vr.fallback_used:
                            # Provider berhasil dan hasil AI digunakan
                            if (
                                explainer_result.enhanced_descriptions
                                and len(explainer_result.enhanced_descriptions) > 0
                            ):
                                ai_descriptions[i] = explainer_result.enhanced_descriptions[0]
                                ai_used_any = True
                                # Deteksi apakah _parse_finding_response secara internal
                                # mengganti respons AI dengan deterministic fallback.
                                # Jika deskripsi yang dikembalikan sama dengan template
                                # deterministik, tandai sebagai fallback_used.
                                deterministic_desc = (
                                    self._finding_explainer._deterministic_finding_explanation(f)
                                )
                                if ai_descriptions[i] == deterministic_desc:
                                    vr.fallback_used = True
                                    fallback_used_any = True
                            else:
                                # Success tapi tidak ada deskripsi, gunakan fallback
                                ai_descriptions[i] = self._simple_deterministic_findings([f])[0]
                                vr.fallback_used = True
                                fallback_used_any = True
                        else:
                            # Fallback digunakan
                            vr.fallback_used = True
                            fallback_used_any = True
                            ai_descriptions[i] = self._simple_deterministic_findings([f])[0]

                        # Catat error jika ada
                        if explainer_result.ai_error:
                            vr.error = explainer_result.ai_error
                            if not ai_error_global:
                                ai_error_global = explainer_result.ai_error
                        if explainer_result.provider_unavailable:
                            vr.error = explainer_result.provider_unavailable
                            if not provider_unavailable_global:
                                provider_unavailable_global = explainer_result.provider_unavailable
                        # Catat error dari trace (provider exception ditangkap internal)
                        if trace.get("ai_error"):
                            if not vr.error:
                                vr.error = trace["ai_error"]
                            if not ai_error_global:
                                ai_error_global = trace["ai_error"]

                    except Exception as exc:
                        # Exception kabur dari explainer (tidak terjangkau internal)
                        vr.ai_called = True
                        vr.ai_execution_status = "FAILED"
                        vr.fallback_used = True
                        fallback_used_any = True
                        vr.error = str(exc)
                        if not ai_error_global:
                            ai_error_global = str(exc)
                        ai_descriptions[i] = self._simple_deterministic_findings([f])[0]

        # STEP 4: Deterministic fallback untuk invalid_findings
        all_fallback_findings = list(invalid_findings)
        # Juga tambahkan valid findings yang belum mendapatkan deskripsi AI
        for i, f in valid_findings:
            if ai_descriptions[i] is None:
                all_fallback_findings.append((i, f))

        if all_fallback_findings:
            det_results = self._simple_deterministic_findings([f for _, f in all_fallback_findings])
            for i, (idx, f) in enumerate(all_fallback_findings):
                vr = validation_results[idx]
                if vr:
                    vr.fallback_used = True
                    fallback_used_any = True
                ai_descriptions[idx] = det_results[i] if i < len(det_results) else ""

        # STEP 5: Gabungkan hasil dalam urutan input
        merged_explanations = []
        merged_metadata = []

        for i, f in enumerate(findings):
            vr = validation_results[i]

            merged_explanations.append(ai_descriptions[i] if ai_descriptions[i] is not None else "")
            merged_metadata.append(asdict(vr))

        # STEP 6: Kembalikan output kompatibel mundur
        return {
            "explanations": merged_explanations,
            "ai_used": ai_used_any,
            "fallback": fallback_used_any,
            "ai_error": ai_error_global,
            "provider_unavailable": provider_unavailable_global,
            "requires_human_review": True,  # ALWAYS
            "evidence_validation_metadata": merged_metadata,  # NEW: metadata per finding
        }

    def _deterministic_findings(
        self,
        findings: List[Any],
        ai_error: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate deterministic finding explanations as fallback.

        Returns a dict consistent with explain_findings() output shape.
        """
        explanations = self._simple_deterministic_findings(findings)
        return {
            "explanations": explanations,
            "ai_used": False,
            "fallback": True,
            "ai_error": ai_error,
            "provider_unavailable": None,
            "requires_human_review": True,
        }

    @staticmethod
    def _simple_deterministic_findings(findings: List[Any]) -> List[str]:
        """Simple deterministic fallback for finding explanations."""
        explanations = []
        for finding in findings:
            desc = (finding.description or "")[:200]
            if not desc.endswith('.'):
                desc = desc + '.'
            parts = []
            url = getattr(finding, 'url', None)
            if url:
                parts.append("Terdapat issue pada " + url)
            # Finding does not store HTTP status as its own field. Only data
            # already recorded in the finding (for example inside description)
            # is used here; never derive or invent a status code.
            if desc:
                parts.append(desc)
            if not parts:
                explanations.append("Terdapat issue yang membutuhkan investigasi.")
            else:
                explanations.append(" ".join(parts))
        return explanations

    # --- User Guide Generation Enhancement ---

    def generate_user_guide(
        self,
        discovery_result: Dict[str, Any],
        scanner_results: Optional[Dict[str, Any]] = None,
        document_type: str = "UAT_Web",
    ) -> Dict[str, Any]:
        """Generate AI-enhanced User Guide.

        Only supports UAT_Web and User_Guide_Web per M4 specification.
        AI narration always marked needs_review.
        """
        # M4: Only UAT_Web and User_Guide_Web are targets
        allowed_types = {"UAT_Web", "User_Guide_Web"}
        if document_type not in allowed_types:
            return {
                "guide_content": "",
                "guide_type": document_type,
                "ai_available": False,
                "ai_requires_review": False,
                "error": f"Document type '{document_type}' not supported in M4. Use UAT_Web or User_Guide_Web.",
            }

        if not self._user_guide_generator:
            return self._deterministic_user_guide(document_type, discovery_result, scanner_results)

        result = self._user_guide_generator.generate_guide(
            discovery_result, scanner_results, document_type
        )

        # Ensure ai_requires_review is always True when AI was attempted
        if result.get("ai_available") and not result.get("ai_requires_review", False):
            result["ai_requires_review"] = True

        return result

    def _deterministic_user_guide(
        self,
        document_type: str,
        discovery_result: Dict[str, Any],
        scanner_results: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Generate deterministic User Guide fallback."""
        if not self._user_guide_generator:
            from modules.ai_user_guide_generator import AIUserGuideGenerator, AIUserGuideConfig
            guide_gen = AIUserGuideGenerator(AIUserGuideConfig.from_env())
            if guide_gen:
                self._user_guide_generator = guide_gen

        if self._user_guide_generator:
            return self._user_guide_generator._deterministic_guide(
                document_type, discovery_result, scanner_results
            )

        # Absolute fallback - empty guide
        return {
            "guide_content": "",
            "guide_type": document_type,
            "ai_available": False,
            "ai_requires_review": False,
            "fallback_reason": "AI generator not available",
            "pages_referenced": [],
            "elements_referenced": [],
            "unverified_sections": [],
        }

    # --- QA Report Enhancement ---

    def enhance_qa_report(
        self,
        report_data: Dict[str, Any],
        findings: Optional[List[Any]] = None,
        evidence_map: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Enhance QA report with AI-assisted narration.

        All technical data preserved. AI narration added and marked needs_review.
        """
        if not self._qa_report_enhancer:
            report_data["ai_narration_available"] = False
            return report_data

        result = self._qa_report_enhancer.enhance_report(
            report_data, findings, evidence_map
        )

        # Ensure narration is marked for review
        if result.get("ai_narration_available") and not result.get("ai_narration_requires_review", False):
            result["ai_narration_requires_review"] = True

        return result


# -- Fallback function for rule-based scenario generation import --

def rule_based_generate_fallback(discovery_result):
    """Fallback rule-based scenario generation when import fails."""
    try:
        from core.test_scenario_generator import generate_test_scenarios as rule_based_generate
        return rule_based_generate(discovery_result, None, None)
    except Exception:
        return []