"""Exercise the actual local-review launcher and its native HTTP course."""
import json
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPCookieProcessor, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "scripts" / "mm110_teacher_local.py"


class TeacherLocalTest(unittest.TestCase):
    def test_review_native_course(self):
        with tempfile.TemporaryDirectory() as tmp:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            db = Path(tmp) / "teacher.sqlite"
            base = f"http://127.0.0.1:{port}"
            opener = build_opener(HTTPCookieProcessor(CookieJar()))
            with subprocess.Popen(
                [sys.executable, str(LAUNCHER), "--no-browser", "--port", str(port), "--db", str(db)],
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            ) as process:
                try:
                    deadline = time.monotonic() + 30
                    while True:
                        if process.poll() is not None:
                            self.fail(process.stderr.read().decode(errors="replace"))
                        try:
                            with opener.open(base, timeout=2) as response:
                                self.assertEqual(response.status, 200)
                                self.assertIn("MM-110", response.read().decode())
                            break
                        except URLError:
                            if time.monotonic() >= deadline:
                                self.fail("Local server did not start")
                            time.sleep(.1)
                    with self.assertRaises(HTTPError) as exc:
                        opener.open(base + "/api/mm110/status", timeout=10)
                    self.assertEqual(exc.exception.code, 401)
                    request = Request(base + "/api/mm110/session", data=b"{}",
                                      headers={"Origin": base, "Content-Type": "application/json"})
                    with opener.open(request, timeout=15) as response:
                        self.assertEqual(response.status, 201)
                    with opener.open(base + "/api/mm110/status", timeout=20) as response:
                        status = json.load(response)
                    self.assertEqual(set(status["modules"]), {f"M{i}" for i in range(10)})
                    self.assertEqual(status["authority"], "LOCAL_PROGRESS_ONLY")
                    self.assertEqual(status["modules"]["M0"]["access"], "AVAILABLE")
                    self.assertEqual(status["modules"]["M9"]["access"], "LOCKED")
                    self.assertTrue(db.is_file())
                finally:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()


if __name__ == "__main__":
    unittest.main()
