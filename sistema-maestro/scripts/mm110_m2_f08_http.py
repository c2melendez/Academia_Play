"""F08 loopback-only pilot; shared M1 transport guards, separate cookie and progress."""
import json
from pathlib import Path
from http.server import HTTPServer
from mm110_m1_http import Handler as BaseHandler
from mm110_m2_f08 import Store

PAGE=Path(__file__).resolve().parents[1]/"pilot/mm110_m2_f08.html"
CUMULATIVE_PAGE=PAGE.with_name("mm110_m2_exam.html")

class Handler(BaseHandler):
    session_cookie="m2f08"
    def do_GET(self):
        if not self.host_ok():
            return self.send_data(403,{"error":"host"})
        if self.path=="/m2-exam":
            return self.send_data(200,CUMULATIVE_PAGE.read_bytes(),"text/html")
        if self.path in ("/","/m2-f08","/m2-f09","/m2-f10","/m2-f11","/m2-f12","/m2-f13"):
            learner=self.learner()
            if learner and self.server.store.cumulative_active(learner):
                self.send_response(303)
                self.send_header("Location","/m2-exam")
                self.send_header("Cache-Control","no-store")
                self.send_header("Content-Length","0")
                self.end_headers()
                return
            return self.send_data(200,PAGE.read_bytes(),"text/html")
        learner=self.learner()
        if not learner:
            return self.send_data(401,{"error":"session required"})
        if self.path=="/api/m2-exam/status":
            return self.send_data(200,self.server.store.cumulative_status(learner))
        if self.server.store.cumulative_active(learner):
            return self.send_data(403,{"error":"active cumulative exam"})
        if self.path=="/api/f08/active":
            return self.send_data(200,self.server.store.active(learner))
        if self.path in ("/api/f08/progress","/api/f09/progress","/api/f10/progress","/api/f11/progress","/api/f12/progress","/api/f13/progress"):
            return self.send_data(200,self.server.store.progress(learner,self.path.split("/")[2].upper()))
        if self.path in ("/api/f08/exam-available","/api/f09/exam-available","/api/f10/exam-available","/api/f11/exam-available","/api/f12/exam-available","/api/f13/exam-available"):
            return self.send_data(200,self.server.store.exam_available(learner,self.path.split("/")[2].upper()))
        return self.send_data(404,{"error":"not found"})
    def do_POST(self):
        if not self.host_ok() or self.headers.get_all("Origin",[])!=["http://127.0.0.1:"+str(self.server.server_port)]:
            return self.send_data(403,{"error":"origin"})
        if self.headers.get_content_type()!="application/json":
            return self.send_data(415,{"error":"JSON required"})
        try:
            lengths=self.headers.get_all("Content-Length",[])
            if len(lengths)!=1 or self.headers.get("Transfer-Encoding") is not None:
                raise ValueError("framing")
            n=int(lengths[0])
            if not 0<n<=4096:
                raise ValueError("length")
            raw=self.rfile.read(n)
            if len(raw)!=n:
                raise ValueError("body")
            data=json.loads(raw)
            if not isinstance(data,dict):
                raise ValueError("object")
            store=self.server.store
            learner=self.learner()
            if self.path=="/api/f08/session" and not data:
                if learner:
                    return self.send_data(200,{"status":"session active"})
                token=store.create_token()
                return self.send_data(201,{"status":"session active"},token=token) if token else self.send_data(503,{"error":"session limit"})
            if not learner:
                return self.send_data(401,{"error":"session required"})
            if self.path=="/api/m2-exam/start" and not data:
                result=store.cumulative_start(learner)
            elif self.path=="/api/m2-exam/submit" and set(data)=={"exam_id","attempt_id","answer"}:
                result=store.cumulative_submit(learner,data["exam_id"],data["attempt_id"],data["answer"])
            elif self.path=="/api/m2-exam/finish" and set(data)=={"exam_id"}:
                result=store.cumulative_finish(learner,data["exam_id"])
            elif store.cumulative_active(learner):
                return self.send_data(403,{"error":"active cumulative exam"})
            elif self.path in ("/api/f08/start","/api/f09/start","/api/f08/exam-start","/api/f09/exam-start","/api/f10/start","/api/f10/exam-start","/api/f11/start","/api/f11/exam-start","/api/f12/start","/api/f12/exam-start","/api/f13/start","/api/f13/exam-start") and not data:
                result=store.start(learner,self.path.split("/")[2].upper(),self.path.endswith("exam-start"))
            elif self.path in ("/api/f08/coverage-start","/api/f09/coverage-start","/api/f10/coverage-start","/api/f11/coverage-start","/api/f12/coverage-start","/api/f13/coverage-start") and set(data) in (set(),{"skill"}):
                result=store.coverage_start(learner,self.path.split("/")[2].upper(),data.get("skill"))
            elif self.path in ("/api/f08/tutor-start","/api/f09/tutor-start","/api/f10/tutor-start","/api/f11/tutor-start","/api/f12/tutor-start","/api/f13/tutor-start") and set(data)=={"stage"}:
                result=store.start_tutor(learner,self.path.split("/")[2].upper(),data["stage"])
            elif self.path=="/api/f08/submit" and set(data)=={"attempt_id","exclusions","reason"}:
                result=store.submit(learner,data["attempt_id"],data["exclusions"],data["reason"])
            elif self.path in ("/api/f09/submit","/api/f11/submit","/api/f12/submit","/api/f13/submit") and set(data)=={"attempt_id","exclusions","reason","numerator","denominator"}:
                result=store.submit(learner,data["attempt_id"],data["exclusions"],data["reason"],data["numerator"],data["denominator"])
            elif self.path=="/api/f10/submit" and set(data)=={"attempt_id","exclusions","reason","numerator","denominator","lcd"}:
                result=store.submit(learner,data["attempt_id"],data["exclusions"],data["reason"],data["numerator"],data["denominator"],data["lcd"])
            elif self.path in ("/api/f08/exam-finish","/api/f09/exam-finish","/api/f10/exam-finish","/api/f11/exam-finish","/api/f12/exam-finish","/api/f13/exam-finish") and set(data)=={"attempt_id"}:
                result=store.finish_exam(learner,data["attempt_id"])
            else:
                return self.send_data(404,{"error":"not found"})
            return self.send_data(200,result)
        except (ValueError,KeyError,TypeError,OverflowError,RecursionError):
            return self.send_data(400,{"error":"invalid request"})
        except TimeoutError:
            return self.send_data(408,{"error":"timeout"})
        except Exception:
            return self.send_data(500,{"error":"internal failure"})

class Server(HTTPServer):
    def __init__(self,address,store):
        if address[0]!="127.0.0.1":
            raise ValueError("loopback only")
        self.store=store
        super().__init__(address,Handler)

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8767)
    p.add_argument("--db",required=True)
    args=p.parse_args()
    with Server(("127.0.0.1",args.port),Store(args.db)) as server:
        server.serve_forever()
