
import unittest

from core.security import sanitize_text, sanitize_url


class TestSensitiveDataFilter(unittest.TestCase):

    def assert_secret_hidden(self, text, secret):
        result = sanitize_text(text)

        self.assertNotIn(
            secret,
            result,
            msg=f"Data sensitif masih terlihat: {result}"
        )

        self.assertIn("[REDACTED", result)

    def test_password(self):
        self.assert_secret_hidden(
            "password=MySecret123",
            "MySecret123"
        )

    def test_json_token(self):
        self.assert_secret_hidden(
            '"access_token": "ABC123SECRET"',
            "ABC123SECRET"
        )

    def test_authorization_header(self):
        self.assert_secret_hidden(
            "Authorization: Bearer TESTTOKEN123",
            "TESTTOKEN123"
        )

    def test_cookie_header(self):
        self.assert_secret_hidden(
            "Cookie: sessionid=SESSION123; csrf=CSRF456",
            "SESSION123"
        )

    def test_url_credentials(self):
        self.assert_secret_hidden(
            "https://user123:pass123@example.com/login",
            "pass123"
        )

    def test_url_query_token(self):
        self.assert_secret_hidden(
            "https://example.com/?token=URLTOKEN123",
            "URLTOKEN123"
        )

    def test_signature_and_signed_url_parameter_variants(self):
        for key in (
            "sig", "signature", "X-Amz-Signature", "api-key",
            "client_secret", "access_token", "credential",
        ):
            with self.subTest(key=key):
                self.assert_secret_hidden(
                    f"https://example.test/path?lang=id&{key}=SYNTHETIC_SECRET_2026",
                    "SYNTHETIC_SECRET_2026",
                )

    def test_safe_url_redacts_secret_values_and_keeps_ordinary_query(self):
        value = (
            "https://example.test/path?lang=id&page=2&token=SYNTHETIC_SECRET_2026"
            "&X-Amz-Signature=another-secret#access_token=fragment-secret"
        )
        safe = sanitize_url(value)
        self.assertNotIn("SYNTHETIC_SECRET_2026", safe)
        self.assertNotIn("another-secret", safe)
        self.assertNotIn("fragment-secret", safe)
        self.assertIn("lang=id", safe)
        self.assertIn("page=2", safe)
        self.assertIn("token=[REDACTED]", safe)
        self.assertIn("X-Amz-Signature=[REDACTED]", safe)

    def test_jwt(self):
        jwt = (
            "eyJhbGciOiJIUzI1NiJ9."
            "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
            "abcdefghijklmnop123456"
        )

        self.assert_secret_hidden(jwt, jwt)

    def test_idempotency_placeholders(self):
        placeholders = (
            "[REDACTED]",
            "[REDACTED AUTH TOKEN]",
            "[REDACTED JWT]",
        )
        keys = ("password", "token", "secret", "authorization")
        for placeholder in placeholders:
            for key in keys:
                value = f"{key}={placeholder}"
                self.assertEqual(
                    sanitize_text(value), value,
                    msg=f"Not idempotent for {value!r}: {sanitize_text(value)!r}",
                )

    def test_idempotency_seven_synthetic_inputs(self):
        inputs = (
            "https://example.com/?auth=synthetic_secret",
            "https://example.com/?access_token=synthetic_secret",
            "https://example.com/#access_token=synthetic_secret",
            "https://synthetic_user:synthetic_password@example.com/",
            "Authorization: Bearer synthetic_token",
            "auth=synthetic_secret",
            "Cookie: sessionid=synthetic_session",
        )
        for original in inputs:
            once = sanitize_text(original)
            twice = sanitize_text(once)
            self.assertEqual(
                once, twice,
                msg=f"Not idempotent for {original!r}: {once!r} != {twice!r}",
            )

    def test_fragment_key_value_redacted_by_sanitize_text(self):
        value = "https://example.com/#access_token=synthetic_secret"
        result = sanitize_text(value)
        self.assertNotIn("synthetic_secret", result)
        self.assertIn("[REDACTED]", result)

    def test_fragment_jwt_redacted_by_sanitize_text(self):
        jwt = (
            "eyJhbGciOiJIUzI1NiJ9."
            "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
            "abcdefghijklmnop123456"
        )
        value = f"https://example.com/#{jwt}"
        result = sanitize_text(value)
        self.assertNotIn(jwt, result)
        self.assertIn("[REDACTED JWT]", result)

    def test_fragment_bare_opaque_token_not_redacted_by_sanitize_text(self):
        value = "https://example.com/#opaque_token_12345"
        # Documented limitation: arbitrary opaque fragment tokens are not detected.
        self.assertEqual(sanitize_text(value), value)

    def test_sanitize_url_drops_fragment(self):
        value = "https://example.com/path#access_token=synthetic_secret"
        result = sanitize_url(value)
        self.assertNotIn("synthetic_secret", result)
        self.assertNotIn("access_token", result)
        self.assertEqual(result, "https://example.com/path")

    def test_url_secret_pattern_positive_params(self):
        params = (
            "auth", "apikey", "X-Amz-Signature", "sig", "signature",
            "access_token", "client_secret", "credential", "session", "password",
        )
        for param in params:
            value = f"https://example.com/?{param}=SYNTHETIC_SECRET_2026"
            result = sanitize_text(value)
            self.assertNotIn("SYNTHETIC_SECRET_2026", result, msg=f"{param} not redacted: {result}")
            self.assertIn("[REDACTED]", result, msg=f"{param} missing marker: {result}")

    def test_url_secret_pattern_negative_params(self):
        params = (
            "lang", "page", "foo", "q", "limit", "offset", "sort", "format",
            "view", "category", "tag", "ref", "source", "author",
        )
        for param in params:
            value = f"https://example.com/?{param}=SAFE_VALUE_2026"
            result = sanitize_text(value)
            self.assertIn("SAFE_VALUE_2026", result, msg=f"{param} wrongly redacted: {result}")
            self.assertNotIn("[REDACTED]", result, msg=f"{param} unexpected marker: {result}")

    def test_input_contracts(self):
        self.assertEqual(sanitize_text(None), "None")
        self.assertEqual(sanitize_text(123), "123")
        self.assertEqual(sanitize_text(""), "")
        self.assertEqual(sanitize_url(None), "[URL_REDACTED]")
        self.assertEqual(sanitize_url(""), "[URL_REDACTED]")
        self.assertEqual(sanitize_url("not a url"), "[URL_REDACTED]")
        self.assertEqual(sanitize_url("http:///bad"), "[URL_REDACTED]")
        self.assertEqual(sanitize_url("https://example.com?token=x"), "https://example.com?token=[REDACTED]")


if __name__ == "__main__":
    unittest.main()
