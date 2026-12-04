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
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from core.ai_provider import AIConfig, create_provider, AIProviderUnavailable

from modules.ai_scenario_enhancer import AIScenarioEnhancer, AIScenarioEnhancerConfig
from modules.ai_finding_explainer import AIFindingExplainer, AIFindingExplainerConfig
from modules.ai_user_guide_generator import AIUserGuideGenerator, AIUserGuideConfig
from modules.ai_q_report_enhancer import AIQAReportEnhancer

logger = logging.getLogger(__name__)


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

    def __init__(self, config: AIIntegrationConfig | None = None):
        self.config = config or AIIntegrationConfig.from_env()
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
    ) -> Dict[str, Any]:
        """Explain findings with AI-assisted QA language.

        Returns dict with 'explanations' list. Each explanation is based on
        actual evidence. AI output always marked needs_review.
        """
        if not self._finding_explainer:
            # Fallback to deterministic explanations
            from modules.ai_finding_explainer import AIFindingExplainer
            explainer = AIFindingExplainer.from_env()
            if explainer.enabled and explainer._provider:
                self._finding_explainer = explainer
            else:
                return self._deterministic_findings(findings)

        result = self._finding_explainer.explain_findings(findings, evidence_map)

        explanations = result.enhanced_descriptions if result.success else []

        # If AI failed or fallback, add deterministic explanations for missing ones
        if not result.success and self.config.fallback_to_deterministic:
            deterministic = self._deterministic_findings(findings)
            # Merge: use AI where available, deterministic where not
            all_explanations = []
            ai_idx = 0
            for i, finding in enumerate(findings):
                if ai_idx < len(explanations) and explanations[ai_idx]:
                    all_explanations.append(explanations[ai_idx])
                    ai_idx += 1
                else:
                    all_explanations.append(deterministic[i] if i < len(deterministic) else "")
            explanations = all_explanations

        return {
            "explanations": explanations,
            "ai_used": result.success and not result.fallback_used,
            "fallback": result.fallback_used,
            "ai_error": result.ai_error,
            "provider_unavailable": result.provider_unavailable,
            "requires_human_review": True,  # ALWAYS
        }

    def _deterministic_findings(self, findings: List[Any]) -> List[str]:
        """Generate deterministic finding explanations as fallback."""
        from modules.ai_finding_explainer import AIFindingExplainer

        explainer = AIFindingExplainer.from_env()
        if explainer.enabled and explainer._provider:
            return explainer._deterministic_finding_explanation_list(findings)
        return self._simple_deterministic_findings(findings)

    @staticmethod
    def _simple_deterministic_findings(findings: List[Any]) -> List[str]:
        """Simple deterministic fallback for finding explanations."""
        explanations = []
        for finding in findings:
            desc = (finding.description or "")[:200]
            if not desc.endswith('.'):
                desc = desc + '.'
            explanations.append(desc or "Terdapat issue yang membutuhkan investigasi.")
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
        if not self._user_guide_generator:
            return self._deterministic_user_guide(document_type, discovery_result, scanner_results)

        result = self._user_guide_generator.generate_guide(
            document_type, discovery_result, scanner_results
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
            from modules.ai_user_guide_generator import AIUserGuideGenerator
            guide_gen = AIUserGuideGenerator.from_env()
            if guide_gen and guide_gen.config.enabled:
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