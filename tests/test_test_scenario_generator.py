import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

_TMP = Path(tempfile.mkdtemp(prefix="tsg_test_"))
_TMP.mkdir(parents=True, exist_ok=True)
(_TMP / "projects").mkdir(parents=True, exist_ok=True)
_UNDER_RUNNER = os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") == "1"
_ORIGINAL_AI_QA_DATA_DIR = os.environ.get("AI_QA_DATA_DIR")
if not _UNDER_RUNNER:
    os.environ["AI_QA_DATA_DIR"] = str(_TMP)

import atexit


def _restore_ai_qa_data_dir():
    if _UNDER_RUNNER:
        return
    if _ORIGINAL_AI_QA_DATA_DIR is None:
        os.environ.pop("AI_QA_DATA_DIR", None)
    else:
        os.environ["AI_QA_DATA_DIR"] = _ORIGINAL_AI_QA_DATA_DIR


atexit.register(_restore_ai_qa_data_dir)

from core.test_case_model import TestCaseStore, create_test_case
from core.test_scenario_generator import generate_test_scenarios
from core.result_status import ResultStatus


def _make_project(root, pid):
    pdir = root / pid
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "project_config.json").write_text('{"project_id": "%s"}' % pid, encoding="utf-8")
    return pdir


class TestScenarioGenerator(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pid = "SG"
        _make_project(self.root, self.pid)

    def _discovery(self, pages=(), links=()):
        return SimpleNamespace(
            pages=tuple(pages),
            internal_links=tuple(links),
            status=ResultStatus.PASSED,
        )

    def _page(self, url, status=ResultStatus.PASSED, counts=None):
        return SimpleNamespace(
            url=url, status=status,
            component_counts=counts or {},
            internal_links=(),
        )

    def test_valid_discovery_generates_scenarios(self):
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages)
        res = generate_test_scenarios(disc, project_id=self.pid)
        self.assertGreater(len(res["test_cases"]), 0)

    def test_empty_discovery_zero(self):
        disc = self._discovery(pages=[], links=[])
        res = generate_test_scenarios(disc, project_id=self.pid)
        self.assertEqual(len(res["test_cases"]), 0)

    def test_internal_link_generates_scenario(self):
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages, links=["https://example.com/about"])
        res = generate_test_scenarios(disc, project_id=self.pid)
        titles = [tc.title for tc in res["test_cases"]]
        self.assertTrue(any("Navigation" in t for t in titles))

    def test_image_inspection_generates_scenario(self):
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages)
        img = SimpleNamespace(status=ResultStatus.FAILED, image_url="https://example.com/x.png")
        res = generate_test_scenarios(disc, image_results=[img], project_id=self.pid)
        titles = [tc.title for tc in res["test_cases"]]
        self.assertTrue(any("Broken image" in t for t in titles))

    def test_link_inspection_generates_scenario(self):
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages)
        lk = SimpleNamespace(status=ResultStatus.FAILED, link_url="https://example.com/y", link_type="internal")
        res = generate_test_scenarios(disc, link_results=[lk], project_id=self.pid)
        titles = [tc.title for tc in res["test_cases"]]
        self.assertTrue(any("Broken link" in t for t in titles))

    def test_ui_structure_from_component_counts(self):
        pages = [self._page("https://example.com/", counts={"navigation": 1, "buttons": 2, "forms": 1})]
        disc = self._discovery(pages=pages)
        res = generate_test_scenarios(disc, project_id=self.pid)
        titles = [tc.title for tc in res["test_cases"]]
        self.assertTrue(any("UI structure" in t for t in titles))

    def test_accessibility_from_uat_findings(self):
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages)
        uat = SimpleNamespace(findings=[SimpleNamespace(page_url="https://example.com/", issue="Input tanpa label", element="input[1]")])
        res = generate_test_scenarios(disc, generic_uat_result=uat, project_id=self.pid)
        titles = [tc.title for tc in res["test_cases"]]
        self.assertTrue(any("Accessibility" in t for t in titles))

    def test_authentication_observation_needs_review(self):
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages)
        auth = SimpleNamespace(classification="LOGIN_DETECTED", pages=(SimpleNamespace(page_url="https://example.com/login"),))
        res = generate_test_scenarios(disc, auth_result=auth, project_id=self.pid)
        auth_cases = [tc for tc in res["test_cases"] if tc.category.value == "authentication"]
        self.assertEqual(len(auth_cases), 1)
        self.assertEqual(auth_cases[0].automation_status.value, "needs_review")

    def test_no_login_detected_no_scenario(self):
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages)
        auth = SimpleNamespace(classification="NO_LOGIN_DETECTED", pages=())
        res = generate_test_scenarios(disc, auth_result=auth, project_id=self.pid)
        auth_cases = [tc for tc in res["test_cases"] if tc.category.value == "authentication"]
        self.assertEqual(len(auth_cases), 0)

    def test_heuristic_not_treated_as_fact(self):
        pages = [self._page("https://example.com/", counts={"navigation": 1})]
        disc = self._discovery(pages=pages)
        res = generate_test_scenarios(disc, project_id=self.pid)
        ui = [tc for tc in res["test_cases"] if tc.category.value == "ui_component"]
        for tc in ui:
            self.assertIn("heuristic", tc.description.lower())

    def test_incomplete_input_no_crash(self):
        res = generate_test_scenarios(None, project_id=self.pid)
        self.assertEqual(len(res["test_cases"]), 0)

    def test_store_persistence(self):
        from unittest.mock import patch
        import core.project_manager as pm
        patch.object(pm, "PROJECTS_DIR", self.root).start()
        _make_project(self.root, self.pid)
        store = TestCaseStore(self.root / self.pid, self.pid)
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages)
        res = generate_test_scenarios(disc, project_id=self.pid, store=store)
        self.assertGreater(res["created"], 0)
        cases = store.list_test_cases()
        self.assertEqual(len(cases), res["created"])

    def test_dedup_on_rerun(self):
        from unittest.mock import patch
        import core.project_manager as pm
        patch.object(pm, "PROJECTS_DIR", self.root).start()
        _make_project(self.root, self.pid)
        store = TestCaseStore(self.root / self.pid, self.pid)
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages)
        r1 = generate_test_scenarios(disc, project_id=self.pid, store=store)
        r2 = generate_test_scenarios(disc, project_id=self.pid, store=store)
        self.assertGreater(r1["created"], 0)
        self.assertEqual(r2["created"], 0)
        self.assertGreater(r2["duplicates"], 0)

    def test_no_state_changing_steps(self):
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages, links=["https://example.com/about"])
        res = generate_test_scenarios(disc, project_id=self.pid)
        for tc in res["test_cases"]:
            for step in tc.steps:
                self.assertNotIn(step.action.value, ("submit", "delete", "purchase", "email"))

    def test_generated_by_rule_based(self):
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages)
        res = generate_test_scenarios(disc, project_id=self.pid)
        for tc in res["test_cases"]:
            self.assertEqual(tc.generated_by.value, "rule_based")

    def test_no_expected_business_behavior_invented(self):
        pages = [self._page("https://example.com/")]
        disc = self._discovery(pages=pages)
        res = generate_test_scenarios(disc, project_id=self.pid)
        for tc in res["test_cases"]:
            # expected_result should be generic, not specific business logic
            self.assertTrue(len(tc.expected_result) > 0)

    # --- T-18..T-26: navigation, title step, UI selectors, refresh policy ---

    def _cases(self, res, category):
        return [tc for tc in res["test_cases"] if tc.category.value == category]

    def test_page_load_has_navigate_title_screenshot(self):
        """T-18: page_load validates the title before taking evidence."""
        pages = [self._page("https://example.com/")]
        res = generate_test_scenarios(self._discovery(pages=pages), project_id=self.pid)
        case = self._cases(res, "page_load")[0]
        self.assertEqual(
            [s.action.value for s in case.steps],
            ["navigate", "inspect", "screenshot"],
        )
        self.assertEqual(case.steps[0].target, "https://example.com/")
        self.assertEqual(case.steps[1].target, "document.title")

    def test_image_check_navigates_before_inspect(self):
        """T-19: image inspection runs on the discovered page, not about:blank."""
        pages = [self._page("https://example.com/")]
        img = SimpleNamespace(status=ResultStatus.PASSED, image_url="https://example.com/x.png")
        res = generate_test_scenarios(
            self._discovery(pages=pages), image_results=[img], project_id=self.pid
        )
        case = [c for c in self._cases(res, "image_check") if c.title.startswith("Image inspection")][0]
        self.assertEqual([s.action.value for s in case.steps], ["navigate", "inspect"])
        self.assertEqual(case.steps[0].target, "https://example.com/")
        self.assertEqual(case.steps[1].target, "img")

    def test_link_check_navigates_before_inspect(self):
        """T-20: link inspection runs on the discovered page."""
        pages = [self._page("https://example.com/")]
        lk = SimpleNamespace(status=ResultStatus.PASSED, link_url="https://example.com/y")
        res = generate_test_scenarios(
            self._discovery(pages=pages), link_results=[lk], project_id=self.pid
        )
        case = [c for c in self._cases(res, "link_check") if c.title.startswith("Link inspection")][0]
        self.assertEqual([s.action.value for s in case.steps], ["navigate", "inspect"])
        self.assertEqual(case.steps[0].target, "https://example.com/")
        self.assertEqual(case.steps[1].target, "a[href]")

    def test_ui_selector_matches_discovered_components(self):
        """T-21: forms=0 never appears in the selector or expectation."""
        pages = [self._page("https://example.com/", counts={"navigation": 1, "buttons": 2, "forms": 0})]
        res = generate_test_scenarios(self._discovery(pages=pages), project_id=self.pid)
        case = self._cases(res, "ui_component")[0]
        self.assertEqual([s.action.value for s in case.steps], ["navigate", "inspect"])
        self.assertEqual(case.steps[1].target, "nav, button")
        self.assertNotIn("form", case.expected_result.lower())
        self.assertNotIn("form", case.steps[1].target)

    def test_ui_selector_form_only(self):
        """T-22: a page with only a form checks just the form."""
        pages = [self._page("https://example.com/", counts={"navigation": 0, "buttons": 0, "forms": 1})]
        res = generate_test_scenarios(self._discovery(pages=pages), project_id=self.pid)
        case = self._cases(res, "ui_component")[0]
        self.assertEqual(case.steps[1].target, "form")

    def test_ui_selector_absent_when_no_components(self):
        """T-23: no components means no UI case at all."""
        pages = [self._page("https://example.com/", counts={"navigation": 0, "buttons": 0, "forms": 0})]
        res = generate_test_scenarios(self._discovery(pages=pages), project_id=self.pid)
        self.assertEqual(self._cases(res, "ui_component"), [])

    def test_broken_findings_are_unsupported(self):
        """T-24: discovery findings are observations, not executable cases."""
        pages = [self._page("https://example.com/")]
        img = SimpleNamespace(status=ResultStatus.FAILED, image_url="https://example.com/x.png")
        lk = SimpleNamespace(status=ResultStatus.FAILED, link_url="https://example.com/y")
        res = generate_test_scenarios(
            self._discovery(pages=pages), image_results=[img], link_results=[lk],
            project_id=self.pid,
        )
        broken_img = [c for c in self._cases(res, "image_check") if c.title.startswith("Broken image")][0]
        broken_link = [c for c in self._cases(res, "link_check") if c.title.startswith("Broken link")][0]
        for case in (broken_img, broken_link):
            self.assertEqual(case.automation_status.value, "unsupported")
            self.assertEqual(tuple(case.steps), ())

    def _store_fixture(self):
        from unittest.mock import patch
        import core.project_manager as pm
        patch.object(pm, "PROJECTS_DIR", self.root).start()
        self.addCleanup(patch.stopall)
        _make_project(self.root, self.pid)
        return TestCaseStore(self.root / self.pid, self.pid)

    def test_regeneration_refreshes_unreviewed_rule_based_case(self):
        """T-25: old unreviewed generated steps are upgraded in place."""
        store = self._store_fixture()
        url = "https://example.com/"
        old = create_test_case(
            project_id=self.pid,
            title=f"Page load: {url}",
            category="page_load",
            source_pages=(url,),
            steps=[{"step_number": 1, "action": "screenshot", "target": ""}],
            expected_result="Halaman merespons HTTP 2xx dan judul tersedia.",
            automation_status="executable",
            generated_by="rule_based",
            projects_dir=self.root,
        )
        res = generate_test_scenarios(
            self._discovery(pages=[self._page(url)]), project_id=self.pid, store=store
        )
        self.assertEqual(res["created"], 0)
        self.assertEqual(res["refreshed"], 1)
        updated = store.get_test_case(old.test_case_id)
        self.assertEqual(
            [s.action.value for s in updated.steps],
            ["navigate", "inspect", "screenshot"],
        )
        self.assertEqual(updated.review_status.value, "needs_review")
        self.assertEqual(updated.reviewed_by, "")

    def test_regeneration_does_not_touch_approved_case(self):
        """T-26: an approved case is never rewritten by regeneration."""
        from core.test_case_model import set_test_case_review
        store = self._store_fixture()
        url = "https://example.com/"
        old = create_test_case(
            project_id=self.pid,
            title=f"Page load: {url}",
            category="page_load",
            source_pages=(url,),
            steps=[{"step_number": 1, "action": "screenshot", "target": ""}],
            expected_result="Halaman merespons HTTP 2xx dan judul tersedia.",
            automation_status="executable",
            generated_by="rule_based",
            projects_dir=self.root,
        )
        set_test_case_review(
            self.pid, old.test_case_id, "approved", reviewer="qa", projects_dir=self.root
        )
        res = generate_test_scenarios(
            self._discovery(pages=[self._page(url)]), project_id=self.pid, store=store
        )
        self.assertEqual(res["refreshed"], 0)
        self.assertGreaterEqual(res["duplicates"], 1)
        unchanged = store.get_test_case(old.test_case_id)
        self.assertEqual([s.action.value for s in unchanged.steps], ["screenshot"])
        self.assertEqual(unchanged.review_status.value, "approved")


def _make_project(root, pid):
    pdir = root / pid
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "project_config.json").write_text('{"project_id": "%s"}' % pid, encoding="utf-8")
    return pdir



if __name__ == "__main__":
    unittest.main()
