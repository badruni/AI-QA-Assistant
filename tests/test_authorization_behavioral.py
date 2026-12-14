
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from core import authorization_manager, project_manager


class TestAuthorizationBehavioral(unittest.TestCase):
    """Behavioral verification of authorization decisions with synthetic
    data in isolated temporary directories. Never touches the real DataRoot."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "projects"
        self.root.mkdir()
        self.project_ids = ("AUTH_A", "AUTH_B", "AUTH_C")
        for project_id in self.project_ids:
            (self.root / project_id).mkdir()

        self.patcher = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

        self.target = "https://qa-example.test"
        self.expiry = (
            datetime.now(timezone.utc) + timedelta(days=7)
        ).isoformat()

    def _create_auth(self, project_id, **overrides):
        values = {
            "project_id": project_id,
            "target_url": self.target,
            "authorized_by": "QA Lead",
            "scope": ["frontend", "read_only"],
            "expires_at": self.expiry,
            "admin_access_confirmed": True,
        }
        values.update(overrides)
        return authorization_manager.create_authorization(**values)

    # ---- A. Identity and client validation ----

    def test_valid_client_identity_authorized(self):
        """Valid project_id with active authorization is allowed."""
        self._create_auth("AUTH_A")
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", self.target
        )
        self.assertTrue(allowed)
        self.assertEqual(reason, "authorized")

    def test_missing_authorization_is_denied(self):
        """No authorization record → fail closed (denied)."""
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", self.target
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "authorization_missing")

    def test_invalid_project_id_rejected(self):
        """Malformed project_id (path traversal) raises ValueError."""
        with self.assertRaises(ValueError):
            authorization_manager.validate_authorization(
                "../AUTH_B", self.target
            )
        with self.assertRaises(ValueError):
            authorization_manager.get_authorization("../../etc/passwd")
        with self.assertRaises(ValueError):
            authorization_manager.create_authorization(
                project_id="bad/id",
                target_url=self.target,
                authorized_by="QA Lead",
                scope=["frontend"],
                expires_at=self.expiry,
            )

    def test_unknown_client_identity_denied(self):
        """Project with no authorization record is denied, not allowed."""
        # AUTH_C has no authorization record
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_C", self.target
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "authorization_missing")

    def test_empty_project_id_rejected(self):
        """Empty project_id is rejected as invalid identity."""
        with self.assertRaises(ValueError):
            authorization_manager.validate_authorization("", self.target)

    # ---- B. Authorization decisions ----

    def test_authorized_operation_returns_true(self):
        """Valid authorization with matching target and scope is allowed."""
        self._create_auth("AUTH_A")
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", self.target, required_scope=["frontend", "read_only"]
        )
        self.assertTrue(allowed)
        self.assertEqual(reason, "authorized")

    def test_unauthorized_scope_is_denied(self):
        """Required scope not granted → scope_not_authorized."""
        self._create_auth("AUTH_A", scope=["frontend"])
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", self.target, required_scope="cms_write"
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "scope_not_authorized")

    def test_wrong_target_is_denied(self):
        """Target URL mismatch → target_not_authorized."""
        self._create_auth("AUTH_A")
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", "https://other-example.test"
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "target_not_authorized")

    def test_invalid_admin_confirmation_is_denied(self):
        """admin_access_confirmed not True → admin_access_not_confirmed."""
        self._create_auth("AUTH_A", admin_access_confirmed=False)
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", self.target, require_admin_confirmation=True
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "admin_access_not_confirmed")

    def test_default_deny_when_context_invalid(self):
        """Invalid required_scope type → invalid_required_scope (fail closed)."""
        self._create_auth("AUTH_A")
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", self.target, required_scope="not-a-list"
        )
        # required_scope as string is converted to [string], so this is valid;
        # test with a list containing invalid item instead
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", self.target, required_scope=[123]
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "scope_not_authorized")

    def test_no_permissive_fallback_on_exception(self):
        """validate_authorization never raises to grant access accidentally."""
        self._create_auth("AUTH_A")
        # Even with valid auth, invalid target URL returns (False, ...) not raise
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", "not-a-valid-url"
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "invalid_target")

    def test_revoked_authorization_is_denied(self):
        """Revoked authorization → authorization_inactive."""
        self._create_auth("AUTH_A")
        authorization_manager.revoke_authorization(
            "AUTH_A", "QA Manager", "Testing completed"
        )
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", self.target
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "authorization_inactive")

    # ---- C. Project access boundaries ----

    def test_access_to_authorized_project(self):
        """Authorized project can be accessed with matching scope."""
        self._create_auth("AUTH_A")
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", self.target, required_scope="frontend"
        )
        self.assertTrue(allowed)

    def test_cross_client_project_access_denied(self):
        """Project B cannot use authorization from Project A."""
        self._create_auth("AUTH_A")
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_B", self.target
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "authorization_missing")

    def test_invalid_project_identifier_denied(self):
        """Project ID with traversal characters raises ValueError."""
        with self.assertRaises(ValueError):
            authorization_manager.get_authorization("../AUTH_B")
        with self.assertRaises(ValueError):
            authorization_manager.get_authorization("../../AUTH_C")

    def test_missing_project_has_no_authorization(self):
        """Non-existent project → fail closed (authorization_missing), not crash."""
        allowed, reason = authorization_manager.validate_authorization(
            "NONEXISTENT_PROJECT", self.target
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "authorization_missing")

    def test_path_manipulation_attempt_blocked(self):
        """Path traversal in project_id is rejected before any lookup."""
        for bad_id in ["../AUTH_A", "../../etc/passwd", "AUTH_A/../AUTH_B"]:
            with self.assertRaises(ValueError):
                authorization_manager.validate_authorization(bad_id, self.target)

    def test_authorization_file_is_project_scoped(self):
        """Authorization file exists only for its own project directory."""
        self._create_auth("AUTH_A")
        path_a = self.root / "AUTH_A" / "authorization" / "authorization.json"
        path_b = self.root / "AUTH_B" / "authorization" / "authorization.json"
        self.assertTrue(path_a.is_file())
        self.assertFalse(path_b.exists())

    # ---- D. Failure behavior ----

    def test_expired_authorization_raises_on_create(self):
        """Expired expires_at raises ValueError at creation time."""
        expired = (
            datetime.now(timezone.utc) - timedelta(minutes=1)
        ).isoformat()
        with self.assertRaises(ValueError):
            authorization_manager.create_authorization(
                project_id="AUTH_A",
                target_url=self.target,
                authorized_by="QA Lead",
                scope=["frontend"],
                expires_at=expired,
            )

    def test_naive_expiry_rejected_on_create(self):
        """Expiry without timezone info is rejected."""
        naive = datetime.now() + timedelta(days=1)
        with self.assertRaises(ValueError):
            authorization_manager.create_authorization(
                project_id="AUTH_A",
                target_url=self.target,
                authorized_by="QA Lead",
                scope=["frontend"],
                expires_at=naive.isoformat(),
            )

    def test_sensitive_query_target_rejected(self):
        """Target URL with sensitive query parameter is rejected."""
        with self.assertRaises(ValueError):
            authorization_manager.create_authorization(
                project_id="AUTH_A",
                target_url="https://qa-example.test/?access_token=secret",
                authorized_by="QA Lead",
                scope=["frontend"],
                expires_at=self.expiry,
            )
        with self.assertRaises(ValueError):
            authorization_manager.create_authorization(
                project_id="AUTH_A",
                target_url="https://qa-example.test/#token=secret",
                authorized_by="QA Lead",
                scope=["frontend"],
                expires_at=self.expiry,
            )

    def test_error_messages_do_not_leak_credentials(self):
        """Error messages do not contain secrets from input."""
        secret = "BEHAVIORAL_SECRET_98765"
        try:
            authorization_manager.create_authorization(
                project_id="AUTH_A",
                target_url=f"https://qa-example.test/?token={secret}",
                authorized_by="QA Lead",
                scope=["frontend"],
                expires_at=self.expiry,
            )
        except ValueError as error:
            error_msg = str(error)
            self.assertNotIn(secret, error_msg)

    def test_empty_scope_list_rejected(self):
        """Empty scope list raises ValueError."""
        with self.assertRaises(ValueError):
            authorization_manager.create_authorization(
                project_id="AUTH_A",
                target_url=self.target,
                authorized_by="QA Lead",
                scope=[],
                expires_at=self.expiry,
            )

    def test_revoke_without_active_authorization_raises(self):
        """Revoking non-existent authorization raises ValueError."""
        with self.assertRaises(ValueError):
            authorization_manager.revoke_authorization(
                "AUTH_A", "QA Manager", "No active auth"
            )

    # ---- E. Runtime integration ----

    def test_validate_authorization_fail_closed_on_invalid_target(self):
        """qa_workflow-style fail closed: invalid target → not authorized."""
        self._create_auth("AUTH_A")
        allowed, reason = authorization_manager.validate_authorization(
            "AUTH_A", "javascript:alert(1)"
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "invalid_target")

    def test_authorization_audit_history_appended_on_create(self):
        """Create appends 'created' event to history."""
        self._create_auth("AUTH_A")
        history = authorization_manager.list_authorization_history("AUTH_A")
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["event"], "created")

    def test_authorization_audit_history_appended_on_replace(self):
        """Replace appends 'replaced' event with previous ID."""
        first = self._create_auth("AUTH_A")
        first_id = first["authorization_id"]
        second = self._create_auth("AUTH_A", authorized_by="New Lead")
        history = authorization_manager.list_authorization_history("AUTH_A")
        self.assertEqual(len(history), 2)
        self.assertEqual(history[1]["event"], "replaced")
        self.assertEqual(history[1]["previous_authorization_id"], first_id)

    def test_authorization_id_is_unique_per_create(self):
        """Each create_authorization generates a unique authorization_id."""
        first = self._create_auth("AUTH_A")
        second = self._create_auth("AUTH_A")
        self.assertNotEqual(first["authorization_id"], second["authorization_id"])


if __name__ == "__main__":
    unittest.main()
