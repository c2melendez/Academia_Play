"""Integrated M3 cumulative API, same loopback origin and cookie."""
import json
class Handler:
    @staticmethod
    def _exam_target(request):
        if request.path.startswith("/api/m3-exam/"):return "/api/m3-exam",request.server.course.m3_exam
        if request.path.startswith("/api/m4-exam/"):return "/api/m4-exam",request.server.course.m4_exam
        if request.path.startswith("/api/m5-exam/"):return "/api/m5-exam",request.server.course.m5_exam
        if request.path.startswith("/api/m6-exam/"):return "/api/m6-exam",request.server.course.m6_exam
        if request.path.startswith("/api/m7-exam/"):return "/api/m7-exam",request.server.course.m7_exam
        if request.path.startswith("/api/m8-exam/"):return "/api/m8-exam",request.server.course.m8_exam
        if request.path.startswith("/api/m9-exam/"):return "/api/m9-exam",request.server.course.m9_exam
        raise ValueError("exam scope")
    def do_GET(self):
        u=self.learner();prefix,store=Handler._exam_target(self)
        if self.path==prefix+"/status":return self.send_data(200,store.status(u))
        if self.path==prefix+"/active":return self.send_data(200,store.active(u))
        return self.send_data(404,{"error":"not found"})
    def do_POST(self):
        if self.headers.get_content_type()!="application/json":return self.send_data(415,{"error":"JSON required"})
        try:
            lengths=self.headers.get_all("Content-Length",[])
            if len(lengths)!=1 or self.headers.get("Transfer-Encoding") is not None:raise ValueError("framing")
            n=int(lengths[0])
            if not 0<n<=4096:raise ValueError("length")
            raw=self.rfile.read(n)
            if len(raw)!=n:raise ValueError("body")
            d=json.loads(raw);u=self.learner();prefix,store=Handler._exam_target(self)
            if not isinstance(d,dict):raise ValueError("object")
            if self.path==prefix+"/start" and not d:r=store.start(u)
            elif self.path==prefix+"/submit" and set(d)=={"exam_id","attempt_id","step","solution","reason"}:r=store.submit(u,d["exam_id"],d["attempt_id"],d["step"],d["solution"],d["reason"])
            elif self.path==prefix+"/finish" and set(d)=={"exam_id"}:r=store.finish(u,d["exam_id"])
            else:return self.send_data(404,{"error":"not found"})
            return self.send_data(200,r)
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):return self.send_data(400,{"error":"invalid request"})
