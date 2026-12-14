
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core import data_paths, logger
from core.access_classification import classify_access_restriction
from core.playwright_request_guard import PlaywrightRequestGuard
from core.request_safety import RequestSafetyController, RequestSafetyStop
from core.security import sanitize_text, sanitize_url


class TestSanitizationBehavioral(unittest.TestCase):
    """Behavioral verification of sensitive-data sanitization with actual
    persisted output. Uses temporary directories and synthetic data only."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.system_patch = patch.object(logger, "SYSTEM_LOG_DIR", self.root / "logs")
        self.system_patch.start()
        self.addCleanup(self.system_patch.stop)
        self.projects_patch = patch.object(logger, "PROJECTS_DIR", self.root / "projects")
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)

    def _read_latest(self, directory, prefix):
        files = list(directory.glob(f"{prefix}_*.txt"))
        self.assertTrue(files, f"No {prefix} log files in {directory}")
        return max(files, key=lambda p: p.stat().st_mtime).read_text(encoding="utf-8")

    def test_password_redacted_in_persisted_log(self):
        """Synthetic password must not appear unredacted in persisted log."""
        secret = "BEHAVIORAL_PASSWORD_98765"
        logger.log_info("Behavioral Sanitization Test", f"password={secret}")
        content = self._read_latest(self.root / "logs", "system_log")
        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)

    def test_access_token_redacted_in_persisted_log(self):
        """Synthetic access token must not appear unredacted."""
        secret = "BEHAVIORAL_ACCESS_TOKEN_12345"
        logger.log_info("Token Test", f"access_token={secret}")
        content = self._read_latest(self.root / "logs", "system_log")
        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)

    def test_authorization_header_redacted_in_persisted_log(self):
        """Authorization header must be redacted in persisted log."""
        header = "Authorization: Bearer BEHAVIORAL_TOKEN_99999"
        logger.log_info("Auth Header Test", header)
        content = self._read_latest(self.root / "logs", "system_log")
        self.assertNotIn("BEHAVIORAL_TOKEN_99999", content)
        self.assertIn("[REDACTED", content)

    def test_cookie_redacted_in_persisted_log(self):
        """Cookie value must be redacted in persisted log."""
        secret = "BEHAVIORAL_SESSION_COOKIE_55555"
        logger.log_info("Cookie Test", f"Cookie: sessionid={secret}")
        content = self._read_latest(self.root / "logs", "system_log")
        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)

    def test_sensitive_url_query_redacted(self):
        """Sensitive URL query parameter must be redacted by sanitize_url."""
        url = "https://example.test/path?lang=id&token=BEHAVIORAL_URL_TOKEN_77777"
        result = sanitize_url(url)
        self.assertNotIn("BEHAVIORAL_URL_TOKEN_77777", result)
        self.assertIn("token=[REDACTED]", result)
        self.assertIn("lang=id", result)

    def test_exception_traceback_sanitized_in_log(self):
        """Exception messages containing secrets must be redacted in traceback."""
        secret = "BEHAVIORAL_EXCEPTION_SECRET_33333"
        try:
            raise RuntimeError(f"failed: password={secret}")
        except RuntimeError as error:
            logger.log_exception("Behavioral Exception Test", error, "Secret in exception")
        content = self._read_latest(self.root / "logs", "system_log")
        self.assertNotIn(secret, content)
        self.assertIn("[REDACTED]", content)

    def test_opaque_fragment_token_limitation_documented(self):
        """Opaque fragment tokens are NOT reliably detected (known limitation)."""
        # Documented limitation: arbitrary opaque tokens in fragments are not detected
        value = "https://example.com/#opaque_behavioral_token_11111"
        result = sanitize_text(value)
        self.assertEqual(result, value)  # Not redacted - known limitation
        self.assertNotIn("[REDACTED]", result)

    def test_placeholder_idempotency(self):
        """Already-redacted placeholders are not double-redacted."""
        value = "password=[REDACTED]"
        result = sanitize_text(value)
        self.assertEqual(result, value)


class TestRequestSafetyBehavioral(unittest.TestCase):
    """Behavioral verification of request safety with real controller."""

    def test_allowed_requests_within_limit(self):
        """Requests within the per-minute limit are allowed."""
        controller = RequestSafetyController(
            max_requests_per_minute=5,
            stop_after_consecutive_403=3,
        )
        for _ in range(5):
            controller.acquire()  # Should not raise
        self.assertFalse(controller.is_stopped)

    def test_403_threshold_stops_scanner(self):
        """Scanner stops when consecutive 403 count reaches the threshold."""
        controller = RequestSafetyController(
            max_requests_per_minute=10,
            stop_after_consecutive_403=2,
        )
        # First 403: count = 1, not stopped yet
        controller.record_response(403)
        self.assertEqual(controller.consecutive_403, 1)
        self.assertFalse(controller.is_stopped)
        # Second 403: count = 2, threshold reached, scanner stops
        with self.assertRaises(RequestSafetyStop) as ctx:
            controller.record_response(403)
        self.assertTrue(controller.is_stopped)
        self.assertIsNotNone(controller.stop_reason)
        self.assertIn("403", ctx.exception.args[0])

    def test_subsequent_requests_blocked_after_stop(self):
        """After 403 threshold, subsequent acquire() calls are blocked."""
        controller = RequestSafetyController(
            max_requests_per_minute=10,
            stop_after_consecutive_403=1,
        )
        with self.assertRaises(RequestSafetyStop):
            controller.record_response(403)
        self.assertTrue(controller.is_stopped)
        with self.assertRaises(RequestSafetyStop):
            controller.acquire()

    def test_non_403_resets_counter(self):
        """Non-403 responses reset the consecutive 403 counter."""
        controller = RequestSafetyController(
            max_requests_per_minute=10,
            stop_after_consecutive_403=3,
        )
        controller.record_response(403)
        controller.record_response(403)
        self.assertEqual(controller.consecutive_403, 2)
        controller.record_response(200)
        self.assertEqual(controller.consecutive_403, 0)
        self.assertFalse(controller.is_stopped)

    def test_403_count_does_not_affect_other_errors(self):
        """HTTP 500 does not increment the 403 counter."""
        controller = RequestSafetyController(
            max_requests_per_minute=10,
            stop_after_consecutive_403=2,
        )
        controller.record_response(500)
        controller.record_response(500)
        self.assertEqual(controller.consecutive_403, 0)
        self.assertFalse(controller.is_stopped)

    def test_stop_reason_is_recorded_safely(self):
        """Stop reason is recorded without exposing secrets."""
        controller = RequestSafetyController(
            max_requests_per_minute=10,
            stop_after_consecutive_403=1,
        )
        try:
            controller.record_response(403)
        except RequestSafetyStop:
            pass
        self.assertIsNotNone(controller.stop_reason)
        self.assertIn("403", controller.stop_reason)
        self.assertNotIn("password", controller.stop_reason.lower())
        self.assertNotIn("token", controller.stop_reason.lower())

    def test_invalid_status_rejected(self):
        """Invalid HTTP status codes are rejected."""
        controller = RequestSafetyController(
            max_requests_per_minute=10,
            stop_after_consecutive_403=3,
        )
        with self.assertRaises(ValueError):
            controller.record_response(999)
        with self.assertRaises(ValueError):
            controller.record_response(0)
        with self.assertRaises(ValueError):
            controller.record_response("403")


class TestRequestGuardBehavioral(unittest.TestCase):
    """Behavioral verification of Playwright request guard with mocked routes."""

    def setUp(self):
        self.controller = RequestSafetyController(
            max_requests_per_minute=10,
            stop_after_consecutive_403=3,
        )
        self.guard = PlaywrightRequestGuard(
            self.controller,
            "https://trusted.example.com",
        )

    def _make_route(self, url, status=200):
        route = Mock()
        route.request.url = url
        response = Mock()
        response.status = status
        route.fetch.return_value = response
        return route, response

    def test_same_origin_request_allowed(self):
        """Same-origin requests are allowed and fetched."""
        route, response = self._make_route("https://trusted.example.com/page")
        with patch.object(self.controller, "acquire") as acquire:
            self.guard._handle_route(route)
        acquire.assert_called_once()
        route.fetch.assert_called_once_with(max_redirects=0)
        route.fulfill.assert_called_once_with(response=response)
        route.abort.assert_not_called()

    def test_external_origin_blocked(self):
        """External origin requests are aborted before acquire."""
        route, _ = self._make_route("https://evil.example.com/image.png")
        with patch.object(self.controller, "acquire") as acquire:
            self.guard._handle_route(route)
        route.abort.assert_called_once_with("blockedbyclient")
        route.fetch.assert_not_called()
        acquire.assert_not_called()

    def test_different_port_blocked(self):
        """Different port on same host is blocked (origin includes port)."""
        route, _ = self._make_route("https://trusted.example.com:8443/page")
        with patch.object(self.controller, "acquire") as acquire:
            self.guard._handle_route(route)
        route.abort.assert_called_once_with("blockedbyclient")
        route.fetch.assert_not_called()
        acquire.assert_not_called()

    def test_http_scheme_blocked_when_base_is_https(self):
        """HTTP scheme is blocked when base URL is HTTPS."""
        route, _ = self._make_route("http://trusted.example.com/page")
        with patch.object(self.controller, "acquire") as acquire:
            self.guard._handle_route(route)
        route.abort.assert_called_once_with("blockedbyclient")
        route.fetch.assert_not_called()

    def test_sensitive_query_blocked(self):
        """URLs with sensitive query parameters are blocked."""
        route, _ = self._make_route(
            "https://trusted.example.com/page?token=BEHAVIORAL_SECRET_12345"
        )
        with patch.object(self.controller, "acquire") as acquire:
            self.guard._handle_route(route)
        route.abort.assert_called_once_with("blockedbyclient")
        route.fetch.assert_not_called()
        acquire.assert_not_called()

    def test_redirect_blocked(self):
        """3xx redirect responses are aborted (max_redirects=0)."""
        route, response = self._make_route("https://trusted.example.com/page", status=302)
        self.guard._handle_route(route)
        route.fetch.assert_called_once_with(max_redirects=0)
        route.abort.assert_called_once_with("blockedbyclient")
        route.fulfill.assert_not_called()

    def test_403_threshold_integration_stops_requests(self):
        """When controller stops due to 403, subsequent requests are aborted."""
        # Use a controller with stop_after_consecutive_403=1
        stop_controller = RequestSafetyController(
            max_requests_per_minute=10,
            stop_after_consecutive_403=1,
        )
        stop_guard = PlaywrightRequestGuard(stop_controller, "https://trusted.example.com")
        # First request with 403 triggers stop
        route1, response1 = self._make_route("https://trusted.example.com/", status=403)
        stop_guard._handle_route(route1)
        self.assertTrue(stop_controller.is_stopped)
        # Second request should be aborted because controller is stopped
        route2, _ = self._make_route("https://trusted.example.com/page")
        stop_guard._handle_route(route2)
        route2.abort.assert_called_once_with("blockedbyclient")
        route2.fetch.assert_not_called()

    def test_invalid_url_blocked_without_fetch(self):
        """Invalid URLs are blocked without calling fetch."""
        for bad_url in ["javascript:alert(1)", "file:///etc/passwd", "not-a-url"]:
            route, _ = self._make_route(bad_url)
            with patch.object(self.controller, "acquire") as acquire:
                self.guard._handle_route(route)
            route.abort.assert_called_with("blockedbyclient")
            route.fetch.assert_not_called()
            acquire.assert_not_called()


class TestAccessClassificationBehavioral(unittest.TestCase):
    """Behavioral verification of access classification."""

    def test_public_resource_classified_as_none(self):
        """A normal 200 response with no challenge indicators is NONE."""
        result = classify_access_restriction(200, "Welcome", "Home page content")
        self.assertFalse(result.restricted)
        self.assertEqual(result.classification, "NONE")

    def test_http_403_classified_as_restricted(self):
        """HTTP 403 without other indicators is HTTP_ACCESS_RESTRICTED."""
        result = classify_access_restriction(403, "Forbidden", "")
        self.assertTrue(result.restricted)
        self.assertEqual(result.classification, "HTTP_ACCESS_RESTRICTED")
        self.assertIn("http_403", result.indicators)

    def test_http_429_classified_as_rate_limited(self):
        """HTTP 429 is HTTP_RATE_LIMITED."""
        result = classify_access_restriction(429, "Too Many Requests", "")
        self.assertTrue(result.restricted)
        self.assertEqual(result.classification, "HTTP_RATE_LIMITED")
        self.assertIn("http_429", result.indicators)

    def test_cloudflare_challenge_classified(self):
        """Cloudflare challenge page is classified as restricted."""
        result = classify_access_restriction(
            200, "Just a moment...", "Checking your browser before accessing."
        )
        self.assertTrue(result.restricted)
        self.assertEqual(result.classification, "CLOUDFLARE_CHALLENGE")
        self.assertEqual(result.provider, "cloudflare")

    def test_cloudflare_block_classified(self):
        """Cloudflare block page is classified as WAF block."""
        result = classify_access_restriction(
            403, "Attention Required! | Cloudflare",
            "Sorry, you have been blocked. Error 1020."
        )
        self.assertTrue(result.restricted)
        self.assertEqual(result.classification, "CLOUDFLARE_WAF_BLOCK")
        self.assertEqual(result.provider, "cloudflare")

    def test_ambiguous_title_alone_not_restricted(self):
        """'Just a moment' title alone without challenge phrase is not restricted."""
        result = classify_access_restriction(200, "Just a moment", "Welcome")
        self.assertFalse(result.restricted)
        self.assertEqual(result.classification, "NONE")

    def test_no_page_content_retained(self):
        """Classification does not retain full page content in indicators."""
        result = classify_access_restriction(
            200, "Just a moment...", "Checking your browser before accessing."
        )
        # Indicators should only contain codes, not page body text
        for indicator in result.indicators:
            self.assertNotIn("Checking your browser", indicator)
            self.assertNotIn("Just a moment", indicator)


if __name__ == "__main__":
    unittest.main()
