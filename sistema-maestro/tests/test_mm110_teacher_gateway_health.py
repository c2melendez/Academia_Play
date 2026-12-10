"""Regression tests for the teacher review gateway liveness path.

The health probe deliberately does not launch a native course, access SQLite,
or bypass authentication for any other endpoint or method.
"""
import http.client
import sys
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mm110_teacher_gateway import Gateway


class GatewayHealthTest(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), Gateway)
        self.server.public_host = "review.example.test"
        self.server.expected_auth = "Basic dGVzdA=="
        self.server.public_origin = "https://review.example.test"
        self.server.native_port = 1
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.shutdown)

    def shutdown(self):
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()

    def request(self, method, path, host="review.example.test"):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            conn.putrequest(method, path, skip_host=True)
            conn.putheader("Host", host)
            conn.endheaders()
            res = conn.getresponse()
            return res.status, dict(res.getheaders()), res.read()
        finally:
            conn.close()

    def test_health_is_minimal(self):
        status, headers, body = self.request("GET", "/healthz")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"ok")
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(headers["Content-Type"], "text/plain; charset=utf-8")
        self.assertNotIn(b"session", body)

    def test_wrong_host_is_rejected(self):
        status, _, body = self.request("GET", "/healthz", host="untrusted.test")
        self.assertEqual((status, body), (403, b""))

    def test_only_exact_get_path_bypasses_teacher_auth(self):
        for method, path in (("GET", "/"), ("GET", "/healthz?details=1"),
                             ("POST", "/healthz"), ("GET", "/api/mm110/status")):
            with self.subTest(method=method, path=path):
                status, _, body = self.request(method, path)
                self.assertEqual((status, body), (401, b""))


if __name__ == "__main__":
    unittest.main()
