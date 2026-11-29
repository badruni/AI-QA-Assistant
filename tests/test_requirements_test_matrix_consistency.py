import json
import re
import unittest
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP_JS = ROOT / "local_test_site" / "playground" / "assets" / "app.js"
MATRIX = ROOT / "docs" / "REQUIREMENTS_TEST_MATRIX.md"


def load_source_components():
    source = APP_JS.read_text(encoding="utf-8")
    match = re.search(r"const qaComponents = (\[.*?\n\]);", source, re.S)
    if not match:
        raise AssertionError("qaComponents registry was not found in app.js")
    return json.loads(match.group(1))


class RequirementsTestMatrixConsistencyTests(unittest.TestCase):
    def test_component_inventory_and_source_statuses_match(self):
        components = load_source_components()
        self.assertEqual(len(components), 57)
        self.assertEqual(len({item["id"] for item in components}), 57)

        lines = MATRIX.read_text(encoding="utf-8").splitlines()
        matrix_rows = {}
        for line in lines:
            match = re.match(r"^\| (CMP-\d{3}) \|", line)
            if match:
                cells = [cell.strip() for cell in line.split("|")]
                matrix_rows[match.group(1)] = cells[6]

        self.assertEqual(set(matrix_rows), {item["id"] for item in components})
        expected = {
            "implemented": "Implemented",
            "partial": "Partial",
            "not_implemented": "Not Implemented",
        }
        for component in components:
            self.assertEqual(
                matrix_rows[component["id"]],
                expected[component["source_status"]],
                component["id"],
            )

        self.assertEqual(
            Counter(item["source_status"] for item in components),
            Counter({"implemented": 21, "partial": 19, "not_implemented": 17}),
        )

    def test_planning_scenarios_are_distinct_from_runtime_registry(self):
        source = APP_JS.read_text(encoding="utf-8")
        fixed_block_match = re.search(
            r"const qaScenarios = \[(.*?)\]\.map\(", source, re.S
        )
        self.assertIsNotNone(fixed_block_match, "Fixed runtime scenarios not found")
        fixed_ids = set(
            re.findall(r'\["(SCN-[A-Z]-\d{3})"', fixed_block_match.group(1))
        )
        components = load_source_components()
        runtime_ids = fixed_ids | {
            f'SCN-{component["id"]}-DOM' for component in components
        }

        matrix_lines = MATRIX.read_text(encoding="utf-8").splitlines()
        planning_ids = [
            match.group(1)
            for line in matrix_lines
            if (match := re.match(r"^\| (SCN-[A-Z0-9-]+) \|", line))
        ]
        self.assertEqual(len(planning_ids), 22)
        self.assertEqual(len(set(planning_ids)), 22)
        self.assertTrue(set(planning_ids).isdisjoint(runtime_ids))
        self.assertEqual(len(fixed_ids), 15)
        self.assertEqual(len(runtime_ids), 72)

        matrix_text = "\n".join(matrix_lines)
        self.assertIn("Planning IDs", matrix_text)
        self.assertIn("runtime registry", matrix_text.lower())


if __name__ == "__main__":
    unittest.main()
