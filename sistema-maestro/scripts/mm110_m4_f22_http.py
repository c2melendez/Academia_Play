"""F22 API, called only by the integrated loopback course server."""
import json
from mm110_m1_http import Handler as BaseHandler
class Handler(BaseHandler):
    def do_GET(self):
        learner=self.learner()
        if not self.host_ok() or not learner:return self.send_data(403,{"error":"session required"})
        store=self.server.store
        prefix="/api/"+store.family.lower()
        if self.path==prefix+"/progress":return self.send_data(200,store.progress(learner))
        if self.path==prefix+"/active":return self.send_data(200,store.active(learner))
        return self.send_data(404,{"error":"not found"})
    def do_POST(self):
        if not self.host_ok() or self.headers.get_all("Origin",[])!=["http://127.0.0.1:"+str(self.server.server_port)]:return self.send_data(403,{"error":"origin"})
        if self.headers.get_content_type()!="application/json":return self.send_data(415,{"error":"JSON required"})
        try:
            lengths=self.headers.get_all("Content-Length",[])
            if len(lengths)!=1 or self.headers.get("Transfer-Encoding") is not None:raise ValueError("framing")
            n=int(lengths[0])
            if not 0<n<=4096:raise ValueError("length")
            raw=self.rfile.read(n)
            if len(raw)!=n:raise ValueError("body")
            d=json.loads(raw);u=self.learner();store=self.server.store
            if not u:return self.send_data(401,{"error":"session"})
            if not isinstance(d,dict):raise ValueError("object")
            prefix="/api/"+store.family.lower()
            if self.path==prefix+"/start" and not d:r=store.start(u)
            elif self.path==prefix+"/coverage-start" and set(d) in (set(),{"skill"}):r=store.start(u,"coverage",skill=d.get("skill"))
            elif self.path==prefix+"/tutor-start" and set(d)=={"stage"}:r=store.start(u,"tutor",d["stage"])
            elif self.path==prefix+"/exam-start" and not d:r=store.start(u,"exam")
            elif self.path==prefix+"/submit" and not store.needs_step and set(d)=={"attempt_id","solution","reason"}:r=store.submit(u,d["attempt_id"],d["solution"],d["reason"])
            elif self.path==prefix+"/submit" and store.needs_step and set(d)=={"attempt_id","solution","reason","step"}:r=store.submit(u,d["attempt_id"],d["solution"],d["reason"],d["step"])
            elif self.path==prefix+"/exam-finish" and set(d)=={"attempt_id"}:r=store.finish_exam(u,d["attempt_id"])
            else:return self.send_data(404,{"error":"not found"})
            return self.send_data(200,r)
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):return self.send_data(400,{"error":"invalid request"})
