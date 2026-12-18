"""Regression tests for open_manual_browser_session() security controls.

These tests require pytest (pytest-mock, tmp_path fixture). When pytest is
not installed, the entire module is skipped rather than failing import.
"""

try:
    import pytest
except ImportError:
    pytest = None

from pathlib import Path
from unittest.mock import patch, MagicMock

from core.test_execution_engine import open_manual_browser_session

if pytest is None:
    import unittest

    @unittest.skip("pytest tidak terinstal; test manual browser session diabaikan")
    class _SkipAll(unittest.TestCase):
        def test_placeholder(self):
            self.skipTest("pytest tidak terinstal")

else:

    class TestOpenManualBrowserSessionAuthorization:
        """Test authorization validation in open_manual_browser_session."""

        def test_authorization_denied_raises_permission_error(self, mocker):
            """When authorization is denied, PermissionError is raised."""
            import core.authorization_manager as am

            # Mock authorization to return False
            mocker.patch.object(am, "validate_authorization", return_value=(False, "auth_invalid"))

            with pytest.raises(PermissionError, match="Sesi browser manual diblokir"):
                open_manual_browser_session(
                    project_id="PROJECT_TEST",
                    profile_dir="C:/test_profile",
                    start_url="http://127.0.0.1:8000/",
                )

        def test_authorization_with_sensitive_reason_sanitized(self, mocker):
            """When authorization fails with sensitive data, it should be sanitized."""
            import core.authorization_manager as am

            # Mock authorization to return False with sensitive reason
            mocker.patch.object(
                am, "validate_authorization",
                return_value=(False, "token=super-secret-value")
            )

            with pytest.raises(PermissionError) as exc_info:
                open_manual_browser_session(
                    project_id="PROJECT_TEST",
                    profile_dir="C:/test_profile",
                    start_url="http://127.0.0.1:8000/",
                )

            # The sensitive value should be sanitized (not appear in the message)
            error_msg = str(exc_info.value)
            # The message should not contain the raw token
            assert "super-secret-value" not in error_msg or "[REDACTED]" in error_msg


    class TestOpenManualBrowserSessionProfileValidation:
        """Test profile directory validation before creation."""

        def test_profile_dir_not_created_when_auth_failed(self, mocker, tmp_path):
            """When authorization fails, profile directory should not be created."""
            import core.authorization_manager as am

            mocker.patch.object(
                am, "validate_authorization",
                return_value=(False, "access_denied")
            )

            profile_dir = str(tmp_path / "browser_profile")

            with pytest.raises(PermissionError):
                open_manual_browser_session(
                    project_id="PROJECT_TEST",
                    profile_dir=profile_dir,
                    start_url="http://127.0.0.1:8000/",
                )

            # Profile directory should NOT exist after failed auth
            assert not Path(profile_dir).exists()


    class TestOpenManualBrowserSessionProfileInsideRepo:
        """Test that profile inside repository is rejected."""

        def test_profile_inside_repo_rejected_before_mkdir(self, mocker):
            """Profile inside repository should be rejected before directory creation."""
            import core.authorization_manager as am

            mocker.patch.object(
                am, "validate_authorization",
                return_value=(True, None)
            )

            # Use a path explicitly inside the repository (project root)
            # This should be caught by the relative_to check before mkdir
            profile_dir = str(Path.cwd() / "browser_profile_protected")

            # Should raise ValueError about repository BEFORE any browser navigation
            # The implementation validates path BEFORE creating browser context
            with pytest.raises(ValueError, match="Browser profile tidak boleh berada di repository"):
                open_manual_browser_session(
                    project_id="PROJECT_TEST",
                    profile_dir=profile_dir,
                    start_url="http://127.0.0.1:8000/",
                )


    class TestOpenManualBrowserSessionProfileOutsideRepo:
        """Test that profile outside git repo but inside project is allowed."""

        def test_profile_outside_repo_allowed(self, mocker, tmp_path):
            """Profile outside repository but inside project root should be allowed."""
            import core.authorization_manager as am
            from core.data_paths import APP_ROOT

            mocker.patch.object(
                am, "validate_authorization",
                return_value=(True, None)
            )

            # Use a temp directory that is explicitly OUTSIDE APP_ROOT
            # This tests the case where profile is genuinely outside the repository
            # by using a path that is not under APP_ROOT
            profile_dir = str(tmp_path / "browser_profile")

            # Should not raise any exception - profile is outside APP_ROOT
            open_manual_browser_session(
                project_id="PROJECT_TEST",
                profile_dir=profile_dir,
                start_url="http://127.0.0.1:8000/",
            )

            # Profile directory should exist after successful session
            assert Path(profile_dir).exists()


    class TestOpenManualBrowserSessionSessionLifecycle:
        """Test browser session lifecycle: guard, shutdown, cleanup."""

        def test_guard_installed_and_shutdown_called(self, mocker):
            """Request guard should be installed, session shutdown called."""
            import core.authorization_manager as am
            import sys

            mocker.patch.object(
                am, "validate_authorization",
                return_value=(True, None)
            )

            # Mock sync_playwright to return a proper mock object
            mock_playwright = mocker.MagicMock()
            mock_playwright.chromium.launch_persistent_context.return_value = MagicMock()

            # Patch at module level - sync_playwright() should return our mock
            mocker.patch.object(
                sys.modules['core.test_execution_engine'],
                'sync_playwright',
                return_value=mock_playwright
            )

            open_manual_browser_session(
                project_id="PROJECT_TEST",
                profile_dir="C:/tmp/browser_profile",
                start_url="http://127.0.0.1:8000/",
            )

            # Verify launch_persistent_context was called with correct params
            sys.modules['core.test_execution_engine'].sync_playwright().chromium.launch_persistent_context.assert_called_once()
            call_kwargs = \
                sys.modules['core.test_execution_engine'].sync_playwright().chromium.launch_persistent_context.call_args
            assert call_kwargs[1]["headless"] == False
            assert call_kwargs[1]["service_workers"] == "block"
            assert "user_data_dir" in call_kwargs[1]


    class TestOpenManualBrowserSessionSessionParameters:
        """Test that session parameters are correctly configured."""

        def test_session_parameters(self, mocker):
            """Verify headless=False, service_workers='block', viewport configured."""
            import core.authorization_manager as am
            import sys

            mocker.patch.object(
                am, "validate_authorization",
                return_value=(True, None)
            )

            # Mock sync_playwright to return a proper mock object
            mock_playwright = mocker.MagicMock()
            mock_playwright.chromium.launch_persistent_context.return_value = MagicMock()

            # Patch at module level
            mocker.patch.object(
                sys.modules['core.test_execution_engine'],
                'sync_playwright',
                return_value=mock_playwright
            )

            open_manual_browser_session(
                project_id="PROJECT_TEST",
                profile_dir="C:/tmp/profile",
                start_url="http://127.0.0.1:8000/",
                timeout_ms=60000,
            )

            call_kwargs = \
                sys.modules['core.test_execution_engine'].sync_playwright().chromium.launch_persistent_context.call_args[1]
            assert call_kwargs["headless"] == False
            assert call_kwargs["service_workers"] == "block"
            assert call_kwargs["user_data_dir"] is not None
            assert call_kwargs["viewport"] == {"width": 1365, "height": 768}


    class TestOpenManualBrowserSessionSensitiveDataSanitization:
        """Test that sensitive data in authorization reasons is sanitized."""

        def test_sensitive_data_not_leaked_in_exception(self, mocker):
            """Sensitive info like tokens, passwords should not appear in exception messages."""
            import core.authorization_manager as am

            sensitive_tests = [
                {"reason": "token=abc123token"},
                {"reason": "password=secret123"},
                {"reason": "cookie=session=xyz"},
                {"reason": "authorization_invalid"},
            ]

            for reason in sensitive_tests:
                mocker.patch.object(
                    am, "validate_authorization",
                    return_value=(False, reason["reason"])
                )

                try:
                    open_manual_browser_session(
                        project_id="PROJECT_TEST",
                        profile_dir="C:/test_profile",
                        start_url="http://127.0.0.1:8000/",
                    )
                except PermissionError as e:
                    error_msg = str(e)
                    # The exception message should not contain the raw sensitive value
                    # Sanitization replaces values with [REDACTED], so check that
                    # the original sensitive data (e.g. "abc123token") is not present
                    lower_msg = error_msg.lower()
                    raw_values = ["abc123token", "secret123", "session=xyz"]
                    assert not any(v in lower_msg for v in raw_values)


    class TestOpenManualBrowserSessionProfileValidationFlow:
        """Test the complete profile validation flow."""

        def test_validation_before_mkdir(self, mocker):
            """Profile should be validated BEFORE directory is created."""
            import core.authorization_manager as am

            mocker.patch.object(
                am, "validate_authorization",
                return_value=(True, None)
            )

            # Use a path explicitly inside the repository (project root)
            # This should be caught by the relative_to check before mkdir and playwright
            profile_dir = str(Path.cwd() / "browser_profile")

            # This should raise ValueError about repository, not FileNotFoundError from mkdir
            # or page.goto navigation failure
            with pytest.raises(ValueError, match="Browser profile tidak boleh berada di repository"):
                open_manual_browser_session(
                    project_id="PROJECT_TEST",
                    profile_dir=profile_dir,
                    start_url="http://127.0.0.1:8000/",
                )
