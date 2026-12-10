"""Restricted remote teacher review of the native MM-110 pilot.

Keep native host/origin, oracle, session and prerequisite checks unchanged.
This is not institutional authentication or a production deployment.
TLS must terminate at the trusted hosting ingress. No student data.
"""
import base64
import hmac
import http.client
import os
import re
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from mm110_course_http import Server

MAX_BODY = 4096
MAX_RESPONSE = 8 * 1024 * 1024

# This banner is added only after the gateway verifies the teacher credential.
# It is not a student-facing control and cannot activate review on a local server.
REVIEW_NAV = b"""<nav aria-label="Administracion docente" style="position:sticky;top:0;z-index:1000;background:#174c7c;color:white;padding:.65rem 1rem;display:flex;flex-wrap:wrap;align-items:center;gap:.65rem">
<strong>Revision docente - sin acreditacion</strong>
<button type="button" id="uni-review-home" style="font:inherit;padding:.45rem .7rem;background:white;color:#174c7c;border:1px solid white;border-radius:.35rem;cursor:pointer">Salir del intento y volver a todos los modulos</button>
<span id="uni-review-error" role="status"></span>
</nav><script>
document.getElementById("uni-review-home").addEventListener("click",async function(){
 if(!confirm("Abandonar la sesion temporal de revision? Sus avances de prueba no se conservaran."))return;
 this.disabled=true;
 try{
  const r=await fetch("/api/mm110/teacher/reset",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});
  if(!r.ok)throw Error("No se pudo iniciar una nueva sesion de revision.");
  location.assign("/");
 }catch(e){document.getElementById("uni-review-error").textContent=e.message;this.disabled=false;}
});
</script>"""


def configuration(env):
    origin = env.get("UNI_REVIEW_ORIGIN", "")
    parsed = urlsplit(origin)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.netloc != parsed.hostname
            or parsed.path or parsed.query or parsed.fragment
            or not re.fullmatch(r"[a-z0-9.-]+", parsed.hostname)):
        raise ValueError("Set UNI_REVIEW_ORIGIN to the exact HTTPS review origin")
    secret = env.get("UNI_REVIEW_PASSWORD", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", secret):
        raise ValueError("Set a strong, randomly generated UNI_REVIEW_PASSWORD (32–128 URL-safe characters)")
    port = int(env.get("PORT", "8080"))
    if not 1 <= port <= 65535:
        raise ValueError("Invalid PORT")
    auth = "Basic " + base64.b64encode(("docente:" + secret).encode("ascii")).decode("ascii")
    return origin, parsed.netloc, auth, port

class Gateway(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def setup(self):
        self.request.settimeout(5)
        super().setup()

    def log_message(self, *args):
        # No request paths, cookies or credentials in logs.
        pass

    def reject(self, code):
        self.close_connection = True
        self.send_response(code)
        if code == 401:
            self.send_header("WWW-Authenticate", 'Basic realm="UNI revision docente", charset="UTF-8"')
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        # Minimal unauthenticated liveness probe for the hosting platform.
        # No session state, credentials, user data or upstream internals exposed.
        if self.path == "/healthz":
            if self.headers.get_all("Host", []) != [self.server.public_host]:
                return self.reject(403)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"ok")
            return
        self.forward()

    def do_POST(self):
        self.forward()

    def forward(self):
        self.close_connection = True
        if self.headers.get_all("Host", []) != [self.server.public_host]:
            return self.reject(403)
        auth = self.headers.get_all("Authorization", [])
        if (len(auth) != 1 or len(auth[0]) > 512 or not auth[0].isascii()
                or not hmac.compare_digest(auth[0], self.server.expected_auth)):
            return self.reject(401)
        if (not self.path.startswith("/") or self.path.startswith("//")
                or "\\" in self.path or len(self.path) > 2048
                or any(ord(c) < 32 or ord(c) >= 127 for c in self.path)):
            return self.reject(400)
        if self.headers.get_all("Transfer-Encoding", []) or self.headers.get_all("Expect", []):
            return self.reject(400)
        cookies = self.headers.get_all("Cookie", [])
        if len(cookies) > 1 or (cookies and len(cookies[0]) > 8192):
            return self.reject(400)
        headers = {"Host": "127.0.0.1:" + str(self.server.native_port)}
        if cookies:
            headers["Cookie"] = cookies[0]
        body = None
        lengths = self.headers.get_all("Content-Length", [])
        if self.command == "POST":
            if self.headers.get_all("Origin", []) != [self.server.public_origin]:
                return self.reject(403)
            types = self.headers.get_all("Content-Type", [])
            if len(types) != 1 or self.headers.get_content_type() != "application/json":
                return self.reject(415)
            if len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,4}", lengths[0]):
                return self.reject(400)
            n = int(lengths[0])
            if not 0 < n <= MAX_BODY:
                return self.reject(413)
            try:
                body = self.rfile.read(n)
            except TimeoutError:
                return self.reject(408)
            if len(body) != n:
                return self.reject(400)
            headers.update({"Origin": "http://" + headers["Host"], "Content-Type": types[0]})
        elif lengths not in ([], ["0"]):
            return self.reject(400)
        conn = http.client.HTTPConnection("127.0.0.1", self.server.native_port, timeout=30)
        try:
            conn.request(self.command, self.path, body=body, headers=headers)
            response = conn.getresponse()
            payload = response.read(MAX_RESPONSE + 1)
            if len(payload) > MAX_RESPONSE:
                return self.reject(502)
            selected = []
            for name, value in response.getheaders():
                key = name.lower()
                if key == "set-cookie":
                    # Only the native session cookie; preserve native flags and add Secure.
                    if not value.startswith("mm110="):
                        return self.reject(502)
                    if not re.search(r"(?:^|;)\s*secure(?:;|$)", value, re.I):
                        value += "; Secure"
                    selected.append((name, value))
                elif key == "location":
                    if not value.startswith("/") or value.startswith("//") or "\\" in value:
                        return self.reject(502)
                    selected.append((name, value))
                elif key in ("content-type", "content-security-policy", "x-content-type-options"):
                    selected.append((name, value))
            if response.status == 200 and response.getheader("Content-Type","").startswith("text/html"):
                payload = payload.replace(b"<body>", b"<body>" + REVIEW_NAV, 1)
            self.send_response(response.status)
            for name, value in selected:
                self.send_header(name, value)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Robots-Tag", "noindex, nofollow")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            try:
                self.wfile.write(payload)
            except (BrokenPipeError, ConnectionResetError):
                pass
        except (OSError, http.client.HTTPException, ValueError):
            return self.reject(502)
        finally:
            conn.close()

def main():
    origin, host, auth, port = configuration(os.environ)
    # Deliberately ephemeral; no external DB or volume, no real student data.
    with tempfile.TemporaryDirectory(prefix="uni-review-") as directory:
        with Server(("127.0.0.1", 0), Path(directory) / "review.sqlite", review_only=True) as native:
            worker = threading.Thread(target=native.serve_forever, daemon=True)
            worker.start()
            try:
                with HTTPServer(("0.0.0.0", port), Gateway) as gateway:
                    gateway.public_origin = origin
                    gateway.public_host = host
                    gateway.expected_auth = auth
                    gateway.native_port = native.server_port
                    print("UNI restricted teacher review ready; ephemeral SQLite", flush=True)
                    gateway.serve_forever()
            finally:
                native.shutdown()
                worker.join(timeout=5)

if __name__ == "__main__":
    main()
