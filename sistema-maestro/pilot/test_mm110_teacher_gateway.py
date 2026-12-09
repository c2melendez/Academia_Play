"""Container smoke: native course, authenticated gateway and request isolation."""
import base64
import http.client
import json
import os
import time

HOST = "uni-review.example.test"
ORIGIN = "https://" + HOST
PORT = int(os.environ.get("UNI_SMOKE_PORT", "8080"))
AUTH = "Basic " + base64.b64encode(("docente:" + os.environ["UNI_REVIEW_PASSWORD"]).encode()).decode()

def request(method, path, auth=AUTH, origin=ORIGIN, cookie=None, host=HOST, payload=None):
    headers = {"Host": host}
    if auth is not None:
        headers["Authorization"] = auth
    if cookie is not None:
        headers["Cookie"] = cookie
    data = None
    if method == "POST":
        headers["Origin"] = origin
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload if payload is not None else {})
    conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=30)
    try:
        conn.request(method, path, data, headers)
        res = conn.getresponse()
        return res.status, dict(res.getheaders()), res.read()
    finally:
        conn.close()

for _ in range(90):
    try:
        if request("GET", "/", auth=None)[0] == 401:
            break
    except OSError:
        pass
    time.sleep(1)
else:
    raise AssertionError("Gateway did not become ready")

assert request("GET", "/", auth=None)[0] == 401
assert request("GET", "/puentes", auth="Basic invalid")[0] == 401
assert request("GET", "/", host="wrong.example.test")[0] == 403
assert request("POST", "/api/mm110/session", origin="https://wrong.example.test")[0] == 403
status, headers, body = request("GET", "/")
assert status == 200 and b"MM-110" in body and headers["Cache-Control"] == "no-store"
assert request("GET", "/api/mm110/status")[0] == 401
status, headers, body = request("POST", "/api/mm110/session")
assert status in (200, 201), (status, body)
cookie = headers["Set-Cookie"]
assert cookie.startswith("mm110=") and "HttpOnly" in cookie and "SameSite=Strict" in cookie and "Secure" in cookie
cookie = cookie.split(";", 1)[0]
status, headers, body = request("GET", "/api/mm110/status", cookie=cookie)
assert status == 200 and len(json.loads(body)["modules"]) == 10
for path in ("/puentes", "/diagnostico", "/m5-f29", "/m6-f39", "/m7-f44", "/m8-f56", "/m9-f61"):
    status, headers, body = request("GET", path, cookie=cookie)
    assert status == 200 and b"<html" in body.lower(), (path, status)
assert request("POST", "/api/mm110/bridges/start", cookie=cookie,
               payload={"family": "F01"})[0] == 200
assert request("GET", "/api/mm110/status", auth=None, cookie=cookie)[0] == 401
print("UNI_NATIVE_GATEWAY_SMOKE_OK: auth, origin, secure cookie, 10 modules, 7 pages, native guided start")
