import os
import tempfile
import unittest
from types import SimpleNamespace

_TMP = __import__("pathlib").Path(tempfile.mkdtemp(prefix="fc_test_"))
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

from core.findings import FindingStatus, FindingSeverity
from core.result_status import ResultStatus
from core.finding_classifier import (
    ClassificationContext,
    FindingSource,
    classify_image_result,
    classify_link_result,
    classify_uat_finding,
    classify_uat_findings,
    classify_discovery_page,
    classify_authentication_result,
    classify_results,
)
from core.findings import FindingStore


def ctx(project="P1", source=FindingSource.FRONTEND_SCANNER, store=None):
    if store is None:
        d = _TMP / "projects" / project
        d.mkdir(parents=True, exist_ok=True)
        store = FindingStore(d, project)
    return ClassificationContext(project_id=project, source=source, store=store)


class TestImageClassification(unittest.TestCase):
    def test_http_404_confirmed(self):
        r = SimpleNamespace(status=ResultStatus.FAILED, http_status=404, image_url="https://e.com/x.png")
        f = classify_image_result(r, ctx())
        self.assertIsNotNone(f)
        self.assertEqual(f.status, FindingStatus.CONFIRMED)
        self.assertEqual(f.severity, FindingSeverity.MEDIUM)

    def test_http_500_high(self):
        r = SimpleNamespace(status=ResultStatus.FAILED, http_status=500, image_url="https://e.com/x.png")
        f = classify_image_result(r, ctx())
        self.assertEqual(f.severity, FindingSeverity.HIGH)

    def test_timeout_needs_review(self):
        r = SimpleNamespace(status=ResultStatus.TIMEOUT, http_status=None, image_url="https://e.com/x.png")
        f = classify_image_result(r, ctx())
        self.assertEqual(f.status, FindingStatus.NEEDS_REVIEW)

    def test_inconclusive_needs_review(self):
        r = SimpleNamespace(status=ResultStatus.INCONCLUSIVE, http_status=None, image_url="https://e.com/x.png")
        f = classify_image_result(r, ctx())
        self.assertEqual(f.status, FindingStatus.NEEDS_REVIEW)

    def test_access_restricted_none(self):
        r = SimpleNamespace(status=ResultStatus.ACCESS_RESTRICTED, http_status=403, image_url="https://e.com/x.png")
        self.assertIsNone(classify_image_result(r, ctx()))

    def test_passed_none(self):
        r = SimpleNamespace(status=ResultStatus.PASSED, http_status=200, image_url="https://e.com/x.png")
        self.assertIsNone(classify_image_result(r, ctx()))

    def test_decode_failure_potential(self):
        r = SimpleNamespace(status=ResultStatus.FAILED, http_status=None, image_url="https://e.com/x.png")
        f = classify_image_result(r, ctx())
        self.assertEqual(f.status, FindingStatus.POTENTIAL)


class TestLinkClassification(unittest.TestCase):
    def test_http_404_confirmed(self):
        r = SimpleNamespace(status=ResultStatus.FAILED, http_status=404, link_url="https://e.com/a", link_type="internal")
        f = classify_link_result(r, ctx())
        self.assertEqual(f.status, FindingStatus.CONFIRMED)

    def test_timeout_needs_review(self):
        r = SimpleNamespace(status=ResultStatus.TIMEOUT, http_status=None, link_url="https://e.com/a", link_type="internal")
        f = classify_link_result(r, ctx())
        self.assertEqual(f.status, FindingStatus.NEEDS_REVIEW)

    def test_redirect_inconclusive(self):
        r = SimpleNamespace(status=ResultStatus.INCONCLUSIVE, http_status=301, link_url="https://e.com/a", link_type="internal")
        f = classify_link_result(r, ctx())
        self.assertEqual(f.status, FindingStatus.NEEDS_REVIEW)

    def test_external_none(self):
        r = SimpleNamespace(status=ResultStatus.INCONCLUSIVE, http_status=None, link_url="https://ext.com", link_type="external")
        self.assertIsNone(classify_link_result(r, ctx()))

    def test_access_restricted_none(self):
        r = SimpleNamespace(status=ResultStatus.ACCESS_RESTRICTED, http_status=403, link_url="https://e.com/a", link_type="internal")
        self.assertIsNone(classify_link_result(r, ctx()))

    def test_anchor_not_found_confirmed(self):
        r = SimpleNamespace(status=ResultStatus.FAILED, http_status=None, link_url="https://e.com/#x", link_type="anchor")
        f = classify_link_result(r, ctx())
        self.assertEqual(f.status, FindingStatus.CONFIRMED)


class TestUATClassification(unittest.TestCase):
    def test_uat_finding_needs_review(self):
        uf = SimpleNamespace(page_url="https://e.com/", issue="Input tanpa label", element="input[1]", status=ResultStatus.NEEDS_REVIEW)
        f = classify_uat_finding(uf, ctx())
        self.assertEqual(f.status, FindingStatus.NEEDS_REVIEW)

    def test_uat_findings_list(self):
        ufs = [SimpleNamespace(page_url="https://e.com/", issue="Button tanpa name", element="button[1]", status=ResultStatus.NEEDS_REVIEW)]
        fs = classify_uat_findings(ufs, ctx())
        self.assertEqual(len(fs), 1)


class TestDiscoveryClassification(unittest.TestCase):
    def test_failed_page_potential(self):
        p = SimpleNamespace(status=ResultStatus.FAILED, http_status=404, url="https://e.com/x", final_url="https://e.com/x")
        f = classify_discovery_page(p, ctx())
        self.assertEqual(f.status, FindingStatus.POTENTIAL)

    def test_access_restricted_none(self):
        p = SimpleNamespace(status=ResultStatus.ACCESS_RESTRICTED, http_status=403, url="https://e.com/x", final_url="https://e.com/x")
        self.assertIsNone(classify_discovery_page(p, ctx()))

    def test_timeout_needs_review(self):
        p = SimpleNamespace(status=ResultStatus.TIMEOUT, http_status=None, url="https://e.com/x", final_url="https://e.com/x")
        f = classify_discovery_page(p, ctx())
        self.assertEqual(f.status, FindingStatus.NEEDS_REVIEW)


class TestAuthenticationClassification(unittest.TestCase):
    def test_auth_returns_empty(self):
        ar = SimpleNamespace(classification="LOGIN_DETECTED", confidence="HIGH", pages=(), status=ResultStatus.PASSED)
        self.assertEqual(classify_authentication_result(ar, ctx()), [])


class TestDispatch(unittest.TestCase):
    def test_classify_results_skips_none(self):
        r1 = SimpleNamespace(status=ResultStatus.PASSED, http_status=200, image_url="https://e.com/x.png")
        r2 = SimpleNamespace(status=ResultStatus.FAILED, http_status=404, image_url="https://e.com/y.png")
        fs = classify_results([r1, r2], ctx())
        self.assertEqual(len(fs), 1)

    def test_invalid_input_raises(self):
        with self.assertRaises(ValueError):
            classify_image_result(SimpleNamespace(status=None), ctx())


class TestNoNetworkBrowser(unittest.TestCase):
    def test_classifier_does_not_require_network(self):
        # Just ensure classification runs without any browser/network
        r = SimpleNamespace(status=ResultStatus.FAILED, http_status=404, image_url="https://e.com/x.png")
        f = classify_image_result(r, ctx())
        self.assertIsNotNone(f)



if __name__ == "__main__":
    unittest.main()
