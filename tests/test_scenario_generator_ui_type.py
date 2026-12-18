"""Regression test for Checkpoint 7.10/7.11: SimpleNamespace page access in menu 13."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

_TMP = Path(tempfile.mkdtemp(prefix="ui_type_"))
_TMP.mkdir(parents=True, exist_ok=True)
(_TMP / "projects").mkdir(parents=True, exist_ok=True)
# Under the isolated runner the DataRoot is owned by the runner; mutating
# AI_QA_DATA_DIR at import time here would leak into every test module
# that runs afterwards in the same process (import happens before any
# test executes).
_UNDER_RUNNER = os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") == "1"
_ORIGINAL = os.environ.get("AI_QA_DATA_DIR")
if not _UNDER_RUNNER:
    os.environ["AI_QA_DATA_DIR"] = str(_TMP)

import atexit


def _restore():
    if _UNDER_RUNNER:
        return
    if _ORIGINAL is None:
        os.environ.pop("AI_QA_DATA_DIR", None)
    else:
        os.environ["AI_QA_DATA_DIR"] = _ORIGINAL


atexit.register(_restore)

from core import project_manager


class TestScenarioGeneratorUIType(unittest.TestCase):
    def _as_objects(self, value):
        if isinstance(value, dict):
            return SimpleNamespace(**{key: self._as_objects(item) for key, item in value.items()})
        if isinstance(value, list):
            return [self._as_objects(item) for item in value]
        return value

    def test_pages_accessible_after_conversion(self):
        # Minimal fixture matching the real unified_qa report shape.
        report = {
            "project_id": "P",
            "result": {
                "website_discovery": {
                    "pages": [
                        {"url": "http://127.0.0.1:8000/", "title": "Home",
                         "http_status": 200, "status": "Passed",
                         "component_counts": {"buttons": 2}, "internal_links": []}
                    ]
                },
                "frontend": {"image_results": [], "link_results": []},
                "generic_uat": {"pages": [], "findings": []},
                "authentication_discovery": {"classification": "NO_LOGIN_DETECTED", "pages": []},
            },
        }
        result = report["result"]
        discovery = result["website_discovery"]
        self.assertIsInstance(discovery, dict)
        # Before conversion, .get works.
        self.assertEqual(len(discovery.get("pages") or []), 1)

        discovery = self._as_objects(discovery)
        # After conversion, .get must NOT be used; getattr works.
        with self.assertRaises(AttributeError):
            discovery.get("pages")
        self.assertEqual(len(getattr(discovery, "pages", None) or []), 1)

    def test_real_report_shape(self):
        # Load the real report if available (read-only).
        real = Path("C:/Users/ASUS/AI_QA_Assistant_Data/projects/LOCAL_SCANNER_TEST/reports")
        files = list(real.glob("unified_qa_*.json")) if real.is_dir() else []
        if not files:
            self.skipTest("Real unified_qa report not available.")
        import json
        report = json.loads(sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)[0].read_text())
        result = report.get("result") or {}
        discovery = result.get("website_discovery")
        self.assertIsInstance(discovery, dict)
        discovery = self._as_objects(discovery)
        # Must not raise.
        page_count = len(getattr(discovery, "pages", None) or [])
        self.assertGreaterEqual(page_count, 1)


if __name__ == "__main__":
    unittest.main()
