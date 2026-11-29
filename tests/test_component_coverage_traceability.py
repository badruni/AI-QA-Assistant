import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "local_test_site" / "playground" / "assets" / "app.js"
MATRIX = ROOT / "docs" / "REQUIREMENTS_TEST_MATRIX.md"
REPORT = ROOT / "docs" / "COMPONENT_COVERAGE_TRACEABILITY_2026-11-29.md"


def read_source():
    return APP.read_text(encoding="utf-8")


def load_components(source):
    match = re.search(
        r"const qaComponents\s*=\s*(\[.*?\]);\s*\n\s*const qaSelectorOwners",
        source,
        re.S,
    )
    if not match:
        raise AssertionError("qaComponents registry not found")
    return json.loads(match.group(1))


def load_fixed_scenarios(source):
    match = re.search(r"const qaScenarios\s*=\s*\[(.*?)\]\.map\(", source, re.S)
    if not match:
        raise AssertionError("Fixed qaScenarios registry not found")
    pattern = re.compile(
        r'\["(SCN-[A-Z]-\d{3})","([^"]+)","([^"]+)",(null|"CMP-\d{3}"),"([^"]+)"\]'
    )
    return [
        {
            "id": row.group(1),
            "component_id": None if row.group(4) == "null" else row.group(4).strip('"'),
        }
        for row in pattern.finditer(match.group(1))
    ]


class ComponentCoverageTraceabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = read_source()
        cls.components = load_components(cls.source)
        cls.fixed = load_fixed_scenarios(cls.source)
        cls.matrix = MATRIX.read_text(encoding="utf-8")
        cls.report = REPORT.read_text(encoding="utf-8")

    def test_component_registry_is_57_unique_and_status_distribution_stable(self):
        self.assertEqual(len(self.components), 57)
        ids = [item["id"] for item in self.components]
        self.assertEqual(len(ids), len(set(ids)))
        statuses = [item["source_status"] for item in self.components]
        self.assertEqual(statuses.count("implemented"), 21)
        self.assertEqual(statuses.count("partial"), 19)
        self.assertEqual(statuses.count("not_implemented"), 17)

    def test_each_component_has_exactly_one_dom_inventory_scan(self):
        # The scenario ID is generated from each component at runtime.
        self.assertIn("qaComponents.forEach(component=>{", self.source.replace(" ", ""))
        self.assertIn("id:`SCN-${component.id}-DOM`", self.source.replace(" ", ""))
        self.assertIn("component_id:component.id", self.source.replace(" ", ""))
        self.assertIn("component_scan:true", self.source.replace(" ", ""))
        self.assertIn("scans.length!==qaComponents.length", self.source.replace(" ", ""))
        self.assertIn("scanIds.size!==qaComponents.length", self.source.replace(" ", ""))

    def test_runtime_registry_is_15_fixed_plus_57_dom_scans(self):
        self.assertEqual(len(self.fixed), 15)
        self.assertIn("if(qaScenarios.length!==72)", self.source)
        self.assertIn("57 component inventory scans", self.report)
        self.assertIn("72", self.report)

    def test_fixed_component_links_are_explicit_and_valid(self):
        component_ids = {item["id"] for item in self.components}
        linked = [item for item in self.fixed if item["component_id"]]
        self.assertEqual(len(linked), 2)
        self.assertTrue(all(item["component_id"] in component_ids for item in linked))
        self.assertEqual(
            {item["component_id"] for item in linked},
            {"CMP-001", "CMP-039"},
        )

    def test_planning_ids_remain_separate_from_runtime_ids(self):
        planning = re.findall(r"(?m)^\| (SCN-[A-Z0-9-]+) \|", self.matrix)
        self.assertEqual(len(planning), 22)
        self.assertEqual(len(set(planning)), 22)
        runtime = {item["id"] for item in self.fixed}
        runtime.update(f"SCN-{item['id']}-DOM" for item in self.components)
        self.assertTrue(set(planning).isdisjoint(runtime))
        self.assertIn("belum disahkan", self.report.lower())

    def test_report_states_dom_scan_is_not_behavior_pass(self):
        self.assertIn("bukan functional behavior coverage", self.report.lower())
        self.assertIn("bukan hasil browser execution", self.report.lower())
        self.assertIn("No explicit fixed link", self.report)

    def test_report_preserves_inline_code_literals(self):
        for token in (
            "`tests/test_qa_playground_browser_e2e.py`",
            "`relevant_labs`",
            "`normal`",
            "`behavior assertion`",
            "`responsive assertion`",
            "`C:\\Users\\ASUS\\Projects\\Script_batch`",
        ):
            self.assertIn(token, self.report)

    def test_matrix_component_and_requirement_rows_are_present(self):
        component_rows = re.findall(r"(?m)^\| (CMP-\d{3}) \|", self.matrix)
        requirement_rows = re.findall(r"(?m)^\| (FR-\d{3}) \|", self.matrix)
        self.assertEqual(len(component_rows), 57)
        self.assertEqual(len(set(component_rows)), 57)
        self.assertEqual(len(requirement_rows), 16)