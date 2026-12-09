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
# General laboratory: authenticated native model, exact result, no progress credit.
assert request("GET", "/laboratorio-inecuaciones", auth=None)[0] == 401
assert request("GET", "/laboratorio-inecuaciones", cookie=cookie)[0] == 200
lab={"a":-5,"b":17,"k":6,"relation":"<=","n":23,"d":5,"prediction":"interior"}
code, _, raw=request("POST", "/api/mm110/lab/inequalities", cookie=cookie, payload=lab)
assert code==200 and json.loads(raw)["solution"]=="[11/5,23/5]" and json.loads(raw)["authority"]=="FORMATIVE_ONLY_NO_CREDIT"
assert request("POST", "/api/mm110/lab/inequalities", auth=None, cookie=cookie, payload=lab)[0]==401
def read(path, token):
    code, _, body = request("GET", path, cookie=token)
    assert code == 200, (path, code, body)
    return json.loads(body)

def reset(token):
    code, headers, body = request("POST", "/api/mm110/teacher/reset", cookie=token)
    assert code == 201, (code, body)
    assert json.loads(body)["authority"] == "TEACHER_REVIEW_ONLY"
    new = headers["Set-Cookie"].split(";", 1)[0]
    assert new != token
    assert request("GET", "/api/mm110/status", cookie=token)[0] == 401
    return new

s = read("/api/mm110/status", cookie)
assert s["authority"] == "TEACHER_REVIEW_ONLY"
assert all(m["access"] == "AVAILABLE" and m["completed"] == 0 for m in s["modules"].values())
assert s["modules"]["M9"]["student_access"] == "LOCKED"
assert all(s["modules"]["M9"]["family_ready"].values())
assert request("POST", "/api/mm110/teacher/reset", auth=None, cookie=cookie)[0] == 401
assert request("POST", "/api/mm110/teacher/reset", origin="https://other.example.test", cookie=cookie)[0] == 403
assert b'uni-review-home' in request("GET", "/m9-f67", cookie=cookie)[2]
assert request("POST", "/api/f67/start", cookie=cookie)[0] == 200
assert read("/api/mm110/status", cookie)["active_module"] == "M9"
assert request("POST", "/api/mm110/lab/inequalities", cookie=cookie, payload=lab)[0]==403
cookie = reset(cookie)
assert read("/api/mm110/status", cookie)["active_module"] is None
assert read("/api/f13/progress", cookie)["status"] == "IN_PROGRESS"
assert request("POST", "/api/f13/start", cookie=cookie)[0] == 200
cookie = reset(cookie)
for module in range(2,10):
    prefix = "/api/m"+str(module)+"-exam"
    assert request("GET", prefix+"/status", cookie=cookie)[0] == 200
    code, _, body = request("POST", prefix+"/start", cookie=cookie)
    assert code == 200, (prefix, code, body)
    cookie = reset(cookie)
assert all(f["ready"] for f in read("/api/mm110/expansion-route/status", cookie)["families"])
assert request("POST", "/api/mm110/expansion-route/start", cookie=cookie, payload={"family":"P19-S4"})[0] == 200
cookie = reset(cookie)
assert request("POST", "/api/mm110/expansion-exam/start", cookie=cookie)[0] == 200
cookie = reset(cookie)
assert read("/api/mm110/status", cookie)["active_module"] is None
print("UNI_NATIVE_GATEWAY_SMOKE_OK: teacher access M0-M9, F67/F13, eight cumulative exams, expansions, reset/revoke, no initial mastery")
