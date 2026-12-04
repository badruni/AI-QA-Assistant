import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "docs" / "REQUIREMENTS_TEST_MATRIX.md"
APP = ROOT / "local_test_site" / "playground" / "assets" / "app.js"
E2E = ROOT / "tests" / "test_qa_playground_browser_e2e.py"
REPORT = ROOT / "docs" / "FR_SCENARIO_EVIDENCE_CROSSWALK_2026-11-29.md"

class FRScenarioEvidenceCrosswalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = MATRIX.read_text(encoding="utf-8-sig")
        cls.app = APP.read_text(encoding="utf-8")
        cls.e2e = E2E.read_text(encoding="utf-8-sig")
        cls.report = REPORT.read_text(encoding="utf-8-sig")

    def test_matrix_has_16_unique_functional_requirements(self):
        ids = re.findall(r"^\|\s*(FR-\d{3})\s*\|", self.matrix, re.M)
        self.assertEqual(len(ids), 16)
        self.assertEqual(len(set(ids)), 16)

    def test_matrix_has_22_unique_planning_scenarios(self):
        # Locate the section by title, not by section number, so renumbering
        # or retitling other sections cannot break this test.
        heading = re.search(
            r"^##\s+.*\bTest Scenario Matrix\b.*$", self.matrix, re.M
        )
        if heading is None:
            self.fail("Test Scenario Matrix section not found in REQUIREMENTS_TEST_MATRIX.md")
        remainder = self.matrix[heading.end():]
        next_heading = re.search(r"^##\s+", remainder, re.M)
        block = remainder[:next_heading.start()] if next_heading else remainder
        ids = re.findall(r"^\|\s*(SCN-[A-Z0-9]+-\d{3})\s*\|", block, re.M)
        self.assertEqual(len(ids), 22)
        self.assertEqual(len(set(ids)), 22)

    def test_runtime_registry_is_15_fixed_plus_57_dynamic_scans(self):
        self.assertIn("const qaScenarios = [", self.app)
        self.assertIn("id:`SCN-${component.id}-DOM`", self.app)
        self.assertIn("component_scan:true", self.app)
        self.assertIn("qaScenarios.length!==72", self.app)
        block = self.app.split("const qaScenarios = [", 1)[1].split("].map(", 1)[0]
        ids = re.findall(r'\["(SCN-[A-Z]-\d{3})"', block)
        self.assertEqual(len(ids), 15)
        self.assertEqual(len(set(ids)), 15)

    def test_only_three_explicit_e2e_runtime_links_are_recorded(self):
        expected = {
            "test_threshold_scenario_checks_boundary_values": ["SCN-X-002"],
            "test_checkpoint_e_accessibility_scenario_and_export_metadata": ["SCN-A-003"],
            "test_checkpoint_e_functional_tab_scenario_exports_as_behavioral": ["SCN-N-003"],
        }
        matches = list(re.finditer(r"^\s+def (test_[A-Za-z0-9_]+)\(self\):", self.e2e, re.M))
        found = {}
        for index, match in enumerate(matches):
            end = matches[index + 1].start() if index + 1 < len(matches) else len(self.e2e)
            refs = list(dict.fromkeys(re.findall(r"\b(SCN-[A-Z]-\d{3})\b", self.e2e[match.start():end])))
            if refs:
                found[match.group(1)] = refs
        self.assertEqual(found, expected)

    def test_candidate_links_are_unapproved(self):
        self.assertIn("Candidate — review required", self.report)
        self.assertIn("bukan relasi yang sudah disahkan", self.report)
        self.assertIn("No candidate identified", self.report)

    def test_planning_and_runtime_registries_are_separate(self):
        self.assertIn("Tidak ada pemetaan Planning Scenario ↔ Runtime Scenario", self.report)
        self.assertIn("Planning IDs", self.matrix)
        self.assertIn("72 skenario", self.matrix)

    def test_evidence_is_not_fabricated(self):
        self.assertIn("Actual evidence artifacts in ZIP | 0 identified", self.report)
        self.assertIn("evidence_ref", self.report)
        self.assertIn("No actual execution evidence artifact identified", self.report)

    def test_script_batch_and_backup_policy_is_documented(self):
        self.assertIn(r"C:\Users\ASUS\Projects\Script_batch", self.report)
        self.assertIn(r"C:\Users\ASUS\AI_QA_Assistant_Backups", self.report)

if __name__ == "__main__":
    unittest.main(verbosity=2)