"""P5-2.4: project identity and authorization gate tests for execute_test_case.

No real browser is started in this module. ``core.test_execution_engine``
has its ``sync_playwright`` reference replaced by a recorder so assertions can
prove that a blocked execution never reaches browser launch or page
navigation. The gates themselves run the real code: authorization and project
identity are resolved from an isolated DataRoot fixture instead of being
mocked away, so the tests exercise the production check, not the mock.
"""

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from core import authorization_manager, project_manager
from core.test_case_model import AutomationStatus, TestCase, TestStep
from core.test_execution_engine import execute_test_case


class _BrowserRecorder:
    """Stand-in for ``sync_playwright()`` that records launch and navigation."""

    def __init__(self):
        self.entered = 0
        self.pw = MagicMock()
        browser = self.pw.chromium.launch.return_value
        context = browser.new_context.return_value
        page = context.new_page.return_value
        response = MagicMock()
        response.status = 200
        page.goto.return_value = response
        self.page = page

    def __call__(self):
        return self

    def __enter__(self):
        self.entered += 1
        return self.pw

    def __exit__(self, *exc_info):
        return False

    @property
    def launched(self):
        return self.pw.chromium.launch.called

    @property
    def navigation_count(self):
        return self.page.goto.call_count


class ExecutionGateTestCase(unittest.TestCase):
    PROJECT_ID = "GATE"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.projects_root = Path(self.temp.name) / "projects"
        self.project_dir = self.projects_root / self.PROJECT_ID
        self._write_config(self.project_dir, self.PROJECT_ID)
        (self.project_dir / "evidence" / "screenshots").mkdir(parents=True, exist_ok=True)

        self.pm_patch = patch.object(project_manager, "PROJECTS_DIR", self.projects_root)
        self.pm_patch.start()
        self.addCleanup(self.pm_patch.stop)

        self.base_url = "http://127.0.0.1:8765/"
        self._authorize(self.PROJECT_ID, self.base_url)

    @staticmethod
    def _write_config(directory, project_id):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "project_config.json").write_text(
            json.dumps({"project_id": project_id}), encoding="utf-8"
        )

    @staticmethod
    def _authorize(project_id, target_url, scope=None, expires_at=None):
        return authorization_manager.create_authorization(
            project_id=project_id,
            target_url=target_url,
            authorized_by="QA Manager",
            scope=scope if scope is not None else ["frontend", "read_only"],
            expires_at=expires_at
            or (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
        )

    @staticmethod
    def _authorization_path(project_id):
        return project_manager.get_project_directory(
            project_id, require_exists=False
        ) / "authorization" / "authorization.json"

    @staticmethod
    def _rewrite_authorization(project_id, mutate):
        path = ExecutionGateTestCase._authorization_path(project_id)
        document = json.loads(path.read_text(encoding="utf-8"))
        mutate(document)
        path.write_text(json.dumps(document, indent=4), encoding="utf-8")

    def _tc(self, project_id=None):
        return TestCase(
            test_case_id="TC-GATE-20261211-0001",
            project_id=project_id if project_id is not None else self.PROJECT_ID,
            title="Gate",
            description="gate",
            steps=(TestStep(step_number=1, action="navigate", target="/"),),
            automation_status=AutomationStatus.EXECUTABLE,
        )

    def _run(self, tc=None, base_url=None, project_dir=None, guard_factory=None):
        """Run execute_test_case with a recorded browser and return (result, recorder)."""
        recorder = _BrowserRecorder()
        tc = tc if tc is not None else self._tc()
        base_url = self.base_url if base_url is None else base_url
        project_dir = self.project_dir if project_dir is None else project_dir
        with patch("core.test_execution_engine.sync_playwright", recorder):
            if guard_factory is None:
                result = execute_test_case(tc, base_url, project_dir, timeout_ms=5000)
            else:
                with patch(
                    "core.test_execution_engine.PlaywrightRequestGuard", guard_factory
                ):
                    result = execute_test_case(tc, base_url, project_dir, timeout_ms=5000)
        return result, recorder

    def assertBlockedWithoutBrowser(
        self, result, recorder, reason_fragment, field="error_summary"
    ):
        self.assertEqual(result.status, "blocked")
        self.assertIn(reason_fragment, getattr(result, field))
        self.assertEqual(recorder.entered, 0, "browser must not be started")
        self.assertFalse(recorder.launched, "chromium.launch must not be called")
        self.assertEqual(recorder.navigation_count, 0, "page.goto must not be called")


class TestProjectIdentityGate(ExecutionGateTestCase):
    def test_matching_identity_with_valid_authorization_executes(self):
        """Active A + test case A + project dir A -> execution may continue."""
        result, recorder = self._run()
        self.assertEqual(result.status, "passed")
        self.assertEqual(recorder.entered, 1)
        self.assertTrue(recorder.launched)
        self.assertEqual(recorder.navigation_count, 1)

    def test_project_directory_of_other_project_blocks(self):
        """Active A + project dir B -> blocked before the browser starts."""
        other_dir = self.projects_root / "OTHER"
        self._write_config(other_dir, "OTHER")
        result, recorder = self._run(project_dir=other_dir)
        self.assertBlockedWithoutBrowser(
            result, recorder, "Project identity check failed: project_identity_mismatch"
        )

    def test_project_directory_without_config_blocks(self):
        """An unreadable project identity cannot authorize execution."""
        unknown_dir = self.projects_root / "NOCONFIG"
        unknown_dir.mkdir(parents=True, exist_ok=True)
        result, recorder = self._run(project_dir=unknown_dir)
        self.assertBlockedWithoutBrowser(
            result,
            recorder,
            "Project identity check failed: project_identity_unavailable",
        )

    def test_project_directory_outside_dataroot_blocks(self):
        """A directory that is not the canonical project folder is rejected."""
        stray = Path(self.temp.name) / "stray" / self.PROJECT_ID
        self._write_config(stray, self.PROJECT_ID)
        (stray / "evidence" / "screenshots").mkdir(parents=True, exist_ok=True)
        result, recorder = self._run(project_dir=stray)
        self.assertBlockedWithoutBrowser(
            result,
            recorder,
            "Project identity check failed: project_directory_mismatch",
        )

    def test_missing_project_id_blocks_without_attribute_error(self):
        tc = self._tc()
        object.__setattr__(tc, "project_id", None)
        result, recorder = self._run(tc=tc)
        self.assertBlockedWithoutBrowser(
            result, recorder, "Project identity check failed: project_identity_missing"
        )

    def test_invalid_project_id_blocks(self):
        tc = self._tc()
        object.__setattr__(tc, "project_id", "not a valid id!")
        result, recorder = self._run(tc=tc)
        self.assertBlockedWithoutBrowser(
            result,
            recorder,
            "Project identity check failed: project_identity_invalid",
        )

    def test_removed_project_id_attribute_blocks(self):
        tc = self._tc()
        object.__delattr__(tc, "project_id")
        result, recorder = self._run(tc=tc)
        self.assertBlockedWithoutBrowser(
            result, recorder, "Project identity check failed: project_identity_missing"
        )

    def test_other_project_authorization_is_not_usable(self):
        """Authorization for A never validates an execution for project B."""
        other_dir = self.projects_root / "OTHERB"
        self._write_config(other_dir, "OTHERB")
        (other_dir / "evidence" / "screenshots").mkdir(parents=True, exist_ok=True)
        result, recorder = self._run(
            tc=self._tc(project_id="OTHERB"), project_dir=other_dir
        )
        self.assertBlockedWithoutBrowser(
            result, recorder, "Authorization validation failed: authorization_missing"
        )


class TestAuthorizationGate(ExecutionGateTestCase):
    def test_missing_authorization_blocks_before_browser_launch(self):
        self._authorization_path(self.PROJECT_ID).unlink()
        result, recorder = self._run()
        self.assertBlockedWithoutBrowser(
            result, recorder, "Authorization validation failed: authorization_missing"
        )

    def test_expired_authorization_blocks_before_browser_launch(self):
        def expire(document):
            document["current"]["expires_at"] = "2000-01-01T00:00:00+00:00"

        self._rewrite_authorization(self.PROJECT_ID, expire)
        result, recorder = self._run()
        self.assertBlockedWithoutBrowser(
            result, recorder, "Authorization validation failed: authorization_expired"
        )

    def test_revoked_authorization_blocks_before_browser_launch(self):
        authorization_manager.revoke_authorization(
            self.PROJECT_ID, "QA Manager", reason="checkpoint test"
        )
        result, recorder = self._run()
        self.assertBlockedWithoutBrowser(
            result, recorder, "Authorization validation failed: authorization_inactive"
        )

    def test_scope_mismatch_blocks_before_browser_launch(self):
        self._authorize(self.PROJECT_ID, self.base_url, scope=["frontend"])
        result, recorder = self._run()
        self.assertBlockedWithoutBrowser(
            result, recorder, "Authorization validation failed: scope_not_authorized"
        )

    def test_target_mismatch_blocks_before_browser_launch(self):
        self._authorize(self.PROJECT_ID, "http://127.0.0.1:9999/")
        result, recorder = self._run()
        self.assertBlockedWithoutBrowser(
            result, recorder,
            "Authorization validation failed: target_not_authorized",
        )

    def test_authorization_exception_fails_closed(self):
        """An authorization check that raises must block, never launch."""
        with patch(
            "core.test_execution_engine.validate_authorization",
            side_effect=FileNotFoundError("Proyek tidak ditemukan: GATE"),
        ):
            result, recorder = self._run()
        self.assertBlockedWithoutBrowser(
            result,
            recorder,
            "Authorization validation failed: authorization_check_failed:FileNotFoundError",
        )

    def test_authorization_receives_project_id_and_target_url(self):
        with patch(
            "core.test_execution_engine.validate_authorization",
            wraps=authorization_manager.validate_authorization,
        ) as spy:
            result, recorder = self._run()
        self.assertEqual(result.status, "passed")
        spy.assert_called_once_with(
            project_id=self.PROJECT_ID,
            target_url=self.base_url,
            required_scope=["frontend", "read_only"],
        )
        self.assertTrue(recorder.launched)

    def test_gate6_rejected_url_never_launches_or_navigates(self):
        guard = MagicMock()
        guard.is_allowed_url.return_value = False
        guard_factory = MagicMock(return_value=guard)
        result, recorder = self._run(guard_factory=guard_factory)
        self.assertBlockedWithoutBrowser(
            result, recorder, "Base URL tidak diizinkan.", field="actual_result"
        )
        self.assertIn("Origin restriction.", result.error_summary)
        guard.is_allowed_url.assert_called_once_with(self.base_url)

    def test_disallowed_step_url_never_navigates(self):
        """Gate 6 also applies to a step target: page.goto is never called."""
        tc = TestCase(
            test_case_id="TC-GATE-20261211-0002",
            project_id=self.PROJECT_ID,
            title="Gate",
            description="gate",
            steps=(
                TestStep(
                    step_number=1,
                    action="navigate",
                    target="https://evil.example.invalid/path",
                ),
            ),
            automation_status=AutomationStatus.EXECUTABLE,
        )
        result, recorder = self._run(tc=tc)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(recorder.navigation_count, 0, "page.goto must not be called")
        self.assertIn("URL tidak diizinkan", result.executed_steps[0].message)


if __name__ == "__main__":
    unittest.main()
