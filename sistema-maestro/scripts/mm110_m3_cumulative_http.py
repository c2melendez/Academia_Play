"""Integrated M3 cumulative API, same loopback origin and cookie."""
import json
class Handler:
    def do_GET(self):
        u=self.learner();store=self.server.course.m3_exam
        if self.path=="/api/m3-exam/status":return self.send_data(200,store.status(u))
        if self.path=="/api/m3-exam/active":return self.send_data(200,store.active(u))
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
            d=json.loads(raw);u=self.learner();store=self.server.course.m3_exam
            if not isinstance(d,dict):raise ValueError("object")
            if self.path=="/api/m3-exam/start" and not d:r=store.start(u)
            elif self.path=="/api/m3-exam/submit" and set(d)=={"exam_id","attempt_id","step","solution","reason"}:r=store.submit(u,d["exam_id"],d["attempt_id"],d["step"],d["solution"],d["reason"])
            elif self.path=="/api/m3-exam/finish" and set(d)=={"exam_id"}:r=store.finish(u,d["exam_id"])
            else:return self.send_data(404,{"error":"not found"})
            return self.send_data(200,r)
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):return self.send_data(400,{"error":"invalid request"})
