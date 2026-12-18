"""Regression tests for the loopback Playground server request backlog.

The Playground is a local fixture. These tests start their own server on a
dynamic loopback port (never 8000), use the real fixture files, and shut the
server down again. They never touch the DataRoot or an external website.
"""

import http.client
import shutil
import socket
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

from core.authorization_manager import validate_authorization
from core.playwright_request_guard import PlaywrightRequestGuard
from core.request_safety import RequestSafetyController, RequestSafetyStop
from local_test_site.playground_server import (
    PlaygroundHandler,
    PlaygroundServer,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
PLAYGROUND = REPO_ROOT / "local_test_site" / "playground"

ASSETS = (
    "/",
    "/assets/styles.css",
    "/assets/app.js",
    "/assets/images/mdz-family-team.png",
    "/assets/images/event-meet.jpg",
    "/assets/images/highlight-review.jpg",
    "/assets/images/highlight-modification.jpg",
    "/assets/images/highlight-motorsport.jpg",
    "/assets/images/highlight-lifestyle.jpg",
    "/assets/images/highlight-garage.jpg",
    "/assets/images/reels-night-drive.jpg",
    "/assets/images/gallery-car.jpg",
    "/assets/images/gallery-wheel.jpg",
    "/assets/images/gallery-meet.jpg",
    "/assets/images/favicon.svg",
)

BURST_SIZE = 32
EXPECTED_BACKLOG = 64


class QuietPlaygroundHandler(PlaygroundHandler):
    def log_message(self, fmt, *args):
        pass


def _start_server():
    server = PlaygroundServer(("127.0.0.1", 0), QuietPlaygroundHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def _stop_server(server, thread):
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)
    return not thread.is_alive()


def _get(port, path, timeout=15):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        body = response.read()
        return response.status, body
    finally:
        connection.close()


class TestPlaygroundServerBacklog(unittest.TestCase):
    def setUp(self):
        self.server, self.thread = _start_server()
        self.port = self.server.server_port

    def tearDown(self):
        self.assertTrue(_stop_server(self.server, self.thread))

    def test_uses_dynamic_loopback_port_not_8000(self):
        self.assertNotEqual(self.port, 8000)
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_backlog_covers_browser_connection_burst(self):
        default_backlog = ThreadingHTTPServer.request_queue_size
        self.assertEqual(PlaygroundServer.request_queue_size, EXPECTED_BACKLOG)
        # PlaygroundServer explicitly sets a backlog (BL-01 decision: 64).
        # The default ThreadingHTTPServer backlog is platform-dependent
        # (e.g. SOMAXCONN on Windows), so the meaningful contract is that
        # PlaygroundServer overrides it with EXPECTED_BACKLOG and that value
        # is above the minimum needed for a browser asset burst.
        self.assertGreater(PlaygroundServer.request_queue_size, 6)
        self.assertTrue(PlaygroundServer.daemon_threads)

    def test_normal_request_is_served(self):
        status, body = _get(self.port, "/")
        self.assertEqual(status, 200)
        self.assertIn(b"<title>", body)
        self.assertEqual(
            len(body), (PLAYGROUND / "index.html").stat().st_size
        )

    def test_concurrent_asset_burst_is_served_without_refusal(self):
        statuses = []
        errors = []
        lock = threading.Lock()
        barrier = threading.Barrier(BURST_SIZE)

        def fetch(path):
            try:
                barrier.wait(timeout=10)
                status, body = _get(self.port, path)
                with lock:
                    statuses.append((path, status, len(body)))
            except Exception as exc:  # noqa: BLE001 - reported as a failure
                with lock:
                    errors.append((path, repr(exc)))

        paths = [ASSETS[index % len(ASSETS)] for index in range(BURST_SIZE)]
        workers = [
            threading.Thread(target=fetch, args=(path,), daemon=True)
            for path in paths
        ]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=30)

        self.assertEqual(errors, [])
        self.assertEqual(len(statuses), BURST_SIZE)
        self.assertTrue(all(status == 200 for _, status, _ in statuses))
        self.assertTrue(all(size > 0 for _, _, size in statuses))

    def test_shutdown_is_clean_and_releases_port(self):
        server, thread = _start_server()
        port = server.server_port
        status, _ = _get(port, "/")
        self.assertEqual(status, 200)

        self.assertTrue(_stop_server(server, thread))
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", port), timeout=2)

    def test_request_guard_still_blocks_disallowed_requests(self):
        base_url = f"http://127.0.0.1:{self.port}/"
        controller = RequestSafetyController(
            max_requests_per_minute=10,
            stop_after_consecutive_403=3,
        )
        guard = PlaywrightRequestGuard(controller, base_url)

        self.assertTrue(guard.is_allowed_url(base_url + "assets/app.js"))
        self.assertFalse(
            guard.is_allowed_url(f"http://127.0.0.1:{self.port + 1}/assets/app.js")
        )
        self.assertFalse(
            guard.is_allowed_url(f"http://localhost:{self.port}/assets/app.js")
        )
        self.assertFalse(guard.is_allowed_url(base_url + "?token=sensitive"))

    def test_authorization_enforcement_still_denies_unknown_project(self):
        from core import project_manager

        project_dir = project_manager.PROJECTS_DIR / "CP14B_AUTH"
        project_dir.mkdir(parents=True, exist_ok=True)
        (project_dir / "project_config.json").write_text(
            '{"project_id": "CP14B_AUTH"}', encoding="utf-8"
        )
        try:
            allowed, reason = validate_authorization(
                "CP14B_AUTH",
                f"http://127.0.0.1:{self.port}/",
                required_scope=["frontend", "read_only"],
            )
        finally:
            shutil.rmtree(project_dir, ignore_errors=True)
        self.assertFalse(allowed)
        self.assertEqual(reason, "authorization_missing")

    def test_403_threshold_still_stops_the_scanner(self):
        controller = RequestSafetyController(
            max_requests_per_minute=10,
            stop_after_consecutive_403=3,
        )
        controller.record_response(403)
        controller.record_response(403)
        self.assertFalse(controller.is_stopped)

        # One non-403 response resets the consecutive counter.
        controller.record_response(200)
        self.assertEqual(controller.consecutive_403, 0)

        controller.record_response(403)
        controller.record_response(403)
        with self.assertRaises(RequestSafetyStop):
            controller.record_response(403)
        self.assertTrue(controller.is_stopped)


if __name__ == "__main__":
    unittest.main()
