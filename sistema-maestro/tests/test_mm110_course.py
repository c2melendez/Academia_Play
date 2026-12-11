"""HTTP course integration: authentic prior evidence, opaque shared cookie, barriers."""
import json,sys,tempfile,threading,unittest
from pathlib import Path
from urllib.request import build_opener,HTTPCookieProcessor,Request
from urllib.error import HTTPError
from http.cookiejar import CookieJar
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_course_http import Server,FAMILIES
from test_mm110_f01_transfer import PRE,TRANSFER
from test_mm110_m1_bank import CASES
from test_mm110_m1_reserved import key_for
from test_mm110_m2_cumulative import complete

class CourseTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"course.sqlite"
        self.server=Server(("127.0.0.1",0),self.path)
        thread=threading.Thread(target=self.server.serve_forever,daemon=True);thread.start()
        def stop():
            self.server.shutdown();self.server.server_close();thread.join(timeout=5)
        self.addCleanup(stop)
        self.url="http://127.0.0.1:"+str(self.server.server_port)
        self.jar=CookieJar();self.opener=build_opener(HTTPCookieProcessor(self.jar))
    def req(self,path,data=None,expected=200,opener=None):
        q=Request(self.url+path,data=None if data is None else json.dumps(data).encode(),
                  headers={"Content-Type":"application/json","Origin":self.url})
        try:
            with (opener or self.opener).open(q,timeout=20) as r:
                self.assertEqual(r.status,expected)
                return json.loads(r.read())
        except HTTPError as exc:
            self.assertEqual(exc.code,expected)
            return json.loads(exc.read())
    def test_free_practice_m2_all_families_without_prerequisites(self):
        from test_mm110_m2_f12_f13 import solve
        self.req("/api/mm110/session",{},201)
        token=next(c.value for c in self.jar if c.name=="mm110")
        learner=self.server.course.m2.learner_for_token(token)
        store=self.server.course.m2
        before=self.req("/api/mm110/status")["modules"]
        self.assertEqual("LOCKED",before["M2"]["access"])
        for family in ("F08","F09","F10","F11","F12","F13"):
            prefix="/api/"+family.lower()
            self.req(prefix+"/start",{},403)
            self.req(prefix+"/exam-start",{},403)
            self.req(prefix+"/coverage-start",{},403)
            self.req(prefix+"/tutor-start",{"stage":"E"},400)
            for stage in ("A","B"):
                a=self.req(prefix+"/tutor-start",{"stage":stage})
                self.assertEqual((family,stage,True),(a["family"],a["stage"],a["tutor"]))
                self.assertFalse({"expected","correct_reason","feedback","oracle_args"}&set(a))
                self.assertEqual("/m2-"+family.lower(),self.req("/api/mm110/status")["resume"])
                self.req("/api/mm110/bridges",expected=403)
                self.req("/api/m2-exam/start",{},400)
                self.req(prefix+"/tutor-start",{"stage":"T"},400)
                r=solve(store,learner,a)
                self.assertTrue(r["accepted"])
                self.assertTrue(r["tutor"])
                self.assertFalse(r["eligible_evidence"])
                self.assertEqual(0,r["progress"]["completed"])
                self.assertEqual(before,self.req("/api/mm110/status")["modules"])
        self.req("/api/m2-exam/start",{},403)

    def test_free_practice_f28_does_not_unlock_or_credit(self):
        from test_mm110_m4_f28 import answer
        self.req("/api/mm110/session",{},201)
        before=self.req("/api/mm110/status")["modules"]
        self.assertEqual("LOCKED",before["M4"]["access"])
        self.req("/api/f28/start",{},403)
        self.req("/api/f28/exam-start",{},403)
        self.req("/api/f28/coverage-start",{},403)
        for stage in ("A","B"):
            a=self.req("/api/f28/tutor-start",{"stage":stage})
            self.assertEqual(("tutor",stage),(a["mode"],a["stage"]))
            self.assertFalse({"expected","model","correct_reason","feedback"}&set(a))
            self.req("/api/mm110/bridges",expected=403)
            self.req("/api/f27/tutor-start",{"stage":"A"},403)
            self.req("/api/f28/exam-start",{},400)
            p,q,k=answer(a)
            r=self.req("/api/f28/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k})
            self.assertTrue(r["accepted"])
            self.assertFalse(r["eligible_evidence"])
            self.assertFalse(r["coverage_evidence"])
            self.assertEqual(before,self.req("/api/mm110/status")["modules"])
        self.req("/api/f28/exam-start",{},403)

    def test_legacy_exam_security_m0_m1_m2(self):
        from test_mm110_f01_exam_bank import CASES as f01_cases
        from test_mm110_m1_bank import CASES as m1_cases
        from mm110_m1_activities import INDEX as m1_index
        from test_mm110_m2_cumulative import complete as complete2, answer_for
        course=self.server.course
        forbidden={"expected","feedback","correct_reason","private_assessment","score","reviews","answer"}
        def clean(obj):
            if isinstance(obj,dict):
                self.assertFalse(forbidden & set(obj),obj.keys())
                for value in obj.values():clean(value)
            elif isinstance(obj,list):
                for value in obj:clean(value)
        def identity():
            jar=CookieJar()
            opener=build_opener(HTTPCookieProcessor(jar))
            self.req("/api/mm110/session",{},201,opener)
            learner=course.m2.learner_for_token(next(c.value for c in jar if c.name=="mm110"))
            return opener,learner
        for module in ("M0","M1","M2"):
            with self.subTest(module=module):
                owner,u=identity();foreign,v=identity()
                self.assertNotEqual(u,v)
                if module=="M0":
                    store=course.f01
                    exam=store.start_exam_set(u)
                    a=exam["items"][0]
                    answer,reason={i:(a,r) for i,a,r,_ in f01_cases}[a["item_id"]]
                    active=store.active_exam_set
                    submit=store.submit
                    finish=store.finish_exam_set
                    submit_path="/api/f01/submit";finish_path="/api/f01/exam/set/finish"
                    payload={"attempt_id":a["attempt_id"],"answer":answer,"reason_choice":reason}
                    args=(a["attempt_id"],answer,reason)
                    foreign_code=400
                    active_path="/api/f01/exam/set/active"
                elif module=="M1":
                    store=course.m1
                    exam=store.start_exam(u)
                    a=exam["items"][0];ident=a.get("id",a.get("item_id"))
                    answer=next(value for i,value,_ in m1_cases if i==ident)
                    item=m1_index[ident]
                    reason=a["choices"].index(item["choices"][item["correct_reason"]])
                    active=store.active_exam
                    submit=store.submit
                    finish=store.finish_exam
                    submit_path="/api/m1/submit";finish_path="/api/m1/exam/finish"
                    payload={"attempt_id":a["attempt_id"],"answer":answer,"reason_choice":reason}
                    args=(a["attempt_id"],answer,reason)
                    foreign_code=403
                    active_path="/api/m1/exam/active"
                else:
                    store=course.m2
                    complete2(store,u)
                    exam=store.cumulative_start(u);a=exam["question"]
                    answer=answer_for(a)
                    active=store.cumulative_active
                    submit=store.cumulative_submit
                    finish=store.cumulative_finish
                    submit_path="/api/m2-exam/submit";finish_path="/api/m2-exam/finish"
                    payload={"exam_id":exam["exam_id"],"attempt_id":a["attempt_id"],"answer":answer}
                    args=(exam["exam_id"],a["attempt_id"],answer)
                    foreign_code=403
                    active_path="/api/m2-exam/status"
                key=exam["exam_id"]
                if module=="M2":
                    self.assertEqual("/m2-exam",self.req("/api/mm110/status",opener=owner)["resume"])
                clean(exam)
                self.assertEqual(exam,self.req(active_path,opener=owner))
                foreign_view=self.req(active_path,opener=foreign)
                self.assertNotIn(key,json.dumps(foreign_view))
                with self.assertRaises((KeyError,ValueError)):submit(v,*args)
                with self.assertRaises((KeyError,ValueError)):finish(v,key)
                self.req(submit_path,payload,foreign_code,foreign)
                self.req(finish_path,{"exam_id":key},foreign_code,foreign)
                self.req(finish_path,{"exam_id":key},400,owner)
                self.assertEqual(exam,active(u));self.assertIsNone(active(v))
                result=self.req(submit_path,payload,opener=owner)
                clean(result)
                self.assertEqual(result,self.req(submit_path,payload,opener=owner))
                after=active(u)
                self.assertNotEqual(exam,after)
                clean(after)
                self.assertIsNone(active(v))
                self.req("/api/mm110/probes",expected=403,opener=owner)
                self.req("/api/mm110/bridges",expected=403,opener=owner)

    def test_cumulative_security_all_shared_modules(self):
        # Real routes and native grading establish the owner's eligibility.
        # The foreign learner has a separate opaque HTTP session and SQLite ledger.
        from test_mm110_m3_cumulative import complete as complete3, values as values3
        from test_mm110_m4_cumulative import complete as complete4, values as values4
        from test_mm110_m5_oracle import values as values5
        from test_mm110_m6_route import values as values6
        from test_mm110_m7_route import values as values7
        from test_mm110_m8_route import values as values8
        from test_mm110_m9_route import values as values9
        course=self.server.course
        secret={"expected","feedback","correct_reason","stimulus","reviews","score","verified_correct"}
        def clean(obj):
            if isinstance(obj,dict):
                self.assertFalse(secret & set(obj),obj.keys())
                for v in obj.values():clean(v)
            elif isinstance(obj,list):
                for v in obj:clean(v)
        for n,get_values in enumerate((values3,values4,values5,values6,values7,values8,values9),3):
            with self.subTest(module=n):
                owner_jar=CookieJar();foreign_jar=CookieJar()
                owner=build_opener(HTTPCookieProcessor(owner_jar))
                foreign=build_opener(HTTPCookieProcessor(foreign_jar))
                self.req("/api/mm110/session",{},201,owner)
                self.req("/api/mm110/session",{},201,foreign)
                u=course.m2.learner_for_token(next(c.value for c in owner_jar if c.name=="mm110"))
                v=course.m2.learner_for_token(next(c.value for c in foreign_jar if c.name=="mm110"))
                self.assertNotEqual(u,v)
                stores=getattr(course,f"m{n}_stores")
                exam=getattr(course,f"m{n}_exam")
                if n==3:complete3(stores,u)
                elif n==4:complete4(stores,u)
                else:
                    for store in stores.values():
                        for _ in range(5):
                            a=store.start(u);p,z,k=get_values(a)
                            self.assertTrue(store.submit(u,a["attempt_id"],z,k,p)["accepted"])
                initial=exam.start(u)
                prefix=f"/api/m{n}-exam"
                self.assertEqual(initial,self.req(prefix+"/active",opener=owner))
                clean(initial)
                self.assertIsNone(self.req(prefix+"/active",opener=foreign))
                a=initial["current"];p,z,k=get_values(a)
                payload={"exam_id":initial["exam_id"],"attempt_id":a["attempt_id"],"step":p,"solution":z,"reason":k}
                # Exercise the real store as well as the HTTP prerequisite barrier.
                with self.assertRaises((KeyError,ValueError)):
                    exam.submit(v,initial["exam_id"],a["attempt_id"],p,z,k)
                with self.assertRaises((KeyError,ValueError)):
                    exam.finish(v,initial["exam_id"])
                self.req(prefix+"/submit",payload,403,foreign)
                self.req(prefix+"/finish",{"exam_id":initial["exam_id"]},403,foreign)
                self.req(prefix+"/finish",{"exam_id":initial["exam_id"]},400,owner)
                self.assertEqual(initial,exam.active(u))
                self.assertIsNone(exam.active(v))
                # No oracle result is exposed even for a valid owner submission.
                result=self.req(prefix+"/submit",payload,opener=owner)
                self.assertEqual("RECORDED",result["status"])
                self.assertEqual(1,result["exam"]["recorded"])
                clean(result)
                self.assertEqual(result,self.req(prefix+"/submit",payload,opener=owner))
                conflict={**payload,"solution":"conflicting"}
                self.req(prefix+"/submit",conflict,400,owner)
                self.assertEqual(result["exam"],exam.active(u))
                self.assertIsNone(exam.active(v))

    def test_strict_transport_and_unambiguous_session(self):
        from http.client import HTTPConnection
        self.req("/api/mm110/session",{},201)
        token=next(c.value for c in self.jar if c.name=="mm110")
        before=self.req("/api/mm110/status")
        def raw(path,body=None,cookies=None,expected=400):
            c=HTTPConnection("127.0.0.1",self.server.server_port,timeout=10)
            try:
                c.putrequest("GET" if body is None else "POST",path)
                for value in (cookies if cookies is not None else ["mm110="+token]):
                    c.putheader("Cookie",value)
                if body is not None:
                    c.putheader("Origin",self.url)
                    c.putheader("Content-Type","application/json")
                    c.putheader("Content-Length",str(len(body)))
                c.endheaders(body)
                response=c.getresponse()
                self.assertEqual(expected,response.status,(path,body))
                response.read()
            finally:c.close()
        raw("/api/mm110/status",cookies=["mm110="+token+"; mm110="+token],expected=401)
        raw("/api/mm110/status",cookies=["mm110="+token,"mm110="+token],expected=401)
        raw("/api/mm110/probes/start",b'{"group":"F30","group":"F31"}')
        raw("/api/mm110/bridges/start",b'{"family":NaN}')
        raw("/api/f01/guided/start",b'{"item_id":"f01-a-sign-positive","item_id":"f01-a-fraction-negative"}')
        raw("/api/f01/guided/start",b'{"item_id":1e999}')
        raw("/api/f01/guided/start",b'[]')
        raw("/api/mm110/session",b'{"x":Infinity}')
        raw("/api/mm110/bridges/submit",b'{"family":"F04","phase":"PREDICT","data":{"answer":"1","answer":"2"}}')
        self.assertEqual(before,self.req("/api/mm110/status"))
        a=self.req("/api/f01/guided/start",{"item_id":"f01-a-sign-positive"})
        other=build_opener(HTTPCookieProcessor(CookieJar()))
        self.req("/api/mm110/session",{},201,other)
        self.req("/api/f01/submit",{"attempt_id":a["attempt_id"],"answer":"15","reason_choice":0},400,other)
        self.assertTrue(self.req("/api/f01/submit",{"attempt_id":a["attempt_id"],"answer":"15","reason_choice":0})["accepted"])

    def test_response_disconnect_is_local_to_transport(self):
        from unittest.mock import patch
        from mm110_course_http import Handler, M2Handler
        handler=Handler.__new__(Handler)
        for failure in (BrokenPipeError("closed"),ConnectionResetError("reset")):
            with self.subTest(failure=type(failure).__name__):
                handler.close_connection=False
                with patch.object(M2Handler,"send_data",side_effect=failure) as send:
                    self.assertIsNone(handler.send_data(200,{"status":"recorded"}))
                    self.assertTrue(handler.close_connection)
                    send.assert_called_once_with(200,{"status":"recorded"},"application/json",None)
        handler.close_connection=False
        with patch.object(M2Handler,"send_data",side_effect=RuntimeError("application")):
            with self.assertRaises(RuntimeError):
                handler.send_data(200,{})
        self.assertFalse(handler.close_connection)

    def test_lost_response_preserves_committed_progress(self):
        from unittest.mock import patch
        from http.client import RemoteDisconnected
        from mm110_course_http import M2Handler
        self.req("/api/mm110/session",{},201)
        a=self.req("/api/f01/guided/start",{"item_id":"f01-a-sign-positive"})
        original=M2Handler.send_data
        calls=[]
        def disconnect_once(handler,status,data,kind="application/json",token=None):
            if handler.path=="/api/f01/submit" and not calls:
                calls.append((status,data))
                raise BrokenPipeError("synthetic response disconnect")
            return original(handler,status,data,kind,token)
        payload={"attempt_id":a["attempt_id"],"answer":"15","reason_choice":0}
        with patch.object(M2Handler,"send_data",new=disconnect_once):
            with self.assertRaises(RemoteDisconnected):
                self.req("/api/f01/submit",payload)
        self.assertEqual(1,len(calls))
        self.assertEqual(200,calls[0][0])
        self.assertTrue(calls[0][1]["accepted"])
        token=next(c.value for c in self.jar if c.name=="mm110")
        learner=self.server.course.m2.learner_for_token(token)
        snapshot=self.server.course.f01.snapshot(learner)
        self.assertEqual([],snapshot["mastery_evidence"])  # Foundation practice grants no mastery credit.
        self.assertIsInstance(self.req("/api/mm110/status"),dict)
        self.assertEqual(snapshot,self.server.course.f01.snapshot(learner))

    def test_incomplete_http_body_timeout_recovers_without_mutation(self):
        from http.client import HTTPConnection
        from unittest.mock import patch
        from mm110_course_http import Handler
        self.req("/api/mm110/session",{},201)
        token=next(c.value for c in self.jar if c.name=="mm110")
        before=self.req("/api/mm110/status")
        with patch.object(Handler,"timeout",0.2):
            for path in ("/api/mm110/session","/api/mm110/probes/start",
                         "/api/mm110/bridges/start","/api/f01/guided/start"):
                with self.subTest(path=path):
                    c=HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
                    try:
                        c.putrequest("POST",path)
                        c.putheader("Cookie","mm110="+token)
                        c.putheader("Origin",self.url)
                        c.putheader("Content-Type","application/json")
                        c.putheader("Content-Length","20")
                        c.endheaders(b"{")
                        response=c.getresponse()
                        self.assertEqual(408,response.status)
                        self.assertEqual({"error":"timeout"},json.loads(response.read()))
                    finally:c.close()
        self.assertEqual(before,self.req("/api/mm110/status"))
        a=self.req("/api/f01/guided/start",{"item_id":"f01-a-sign-positive"})
        self.assertTrue(self.req("/api/f01/submit",{"attempt_id":a["attempt_id"],
                             "answer":"15","reason_choice":0})["accepted"])

    def test_guided_bridge_before_route_and_no_mastery_credit(self):
        self.req("/api/mm110/bridges",expected=401)
        self.req("/api/mm110/session",{},201)
        before=self.req("/api/mm110/status")["modules"]
        bridges=self.req("/api/mm110/bridges")
        self.assertEqual(162,len(bridges))
        self.assertIn("F43-frontera-salto",{b["family"] for b in bridges})
        self.assertIn("F50-cruce-asintota",{b["family"] for b in bridges})
        for family in ("F01-distributividad-inversa","F54-preimagen-rama","F66-cociente-filtro","F67-comparacion-modelos"):
            self.assertIn(family,{b["family"] for b in bridges})
        self.assertIn("F34-perpendicular",{b["family"] for b in bridges})
        self.assertIn("F26-diferencia-racional",{b["family"] for b in bridges})
        self.assertIn("F19-filtro-signo",{b["family"] for b in bridges})
        self.assertIn("F09-division",{b["family"] for b in bridges})
        self.assertIn("F05-cubo",{b["family"] for b in bridges})
        a=self.req("/api/mm110/bridges/start",{"family":"F04"})
        self.assertEqual("PREDICT",a["phase"])
        self.assertNotIn("rows",a)
        def submit(phase,data,expected=200,opener=None):
            return self.req("/api/mm110/bridges/submit",{"family":"F04","phase":phase,"data":data},expected,opener)
        submit("BUILD",{"values":["2","8","-3","-12"]},400)
        a=submit("PREDICT",{"answer":"11"})
        self.assertFalse(a["prediction_accepted"])
        self.assertEqual("BUILD",a["phase"])
        bad=submit("BUILD",{"values":["2","8","3","-12"]})
        self.assertEqual([True,True,False,True],bad["row_correct"])
        other=build_opener(HTTPCookieProcessor(CookieJar()))
        self.req("/api/mm110/session",{},201,other)
        submit("BUILD",{"values":["2","8","-3","-12"]},400,other)
        a=submit("BUILD",{"values":["2","8","-3","-12"]})
        reason=a["choices"].index("Cada término de un factor multiplica cada término del otro.")
        reflect=submit("EXPLAIN",{"reason":reason})
        self.assertEqual("REFLECT",reflect["phase"])
        w=submit("REFLECT",{})
        self.assertEqual("WITHDRAW",w["phase"]);self.assertNotIn("explanation",w)
        self.assertNotIn("rows",w)
        d=submit("WITHDRAW",{"answer":"-13"})
        self.assertTrue(d["withdrawal_accepted"]);self.assertFalse(d["eligible_evidence"])
        self.assertEqual(before,self.req("/api/mm110/status")["modules"])
        self.req("/api/f08/tutor-start",{"stage":"A"})
        self.req("/api/mm110/bridges",expected=403)
        self.req("/api/mm110/bridges/start",{"family":"F04"},403)
        submit("WITHDRAW",{"answer":"-13"},403)

    def test_guided_rational_signs_exact_hole_and_no_credit(self):
        self.req("/api/mm110/session",{},201)
        before=self.req("/api/mm110/status")["modules"]
        a=self.req("/api/mm110/bridges/start",{"family":"F26"})
        self.assertEqual("PREDICT",a["phase"])
        self.assertNotIn("visual",a)
        def submit(phase,data,expected=200):
            return self.req("/api/mm110/bridges/submit",{"family":"F26","phase":phase,"data":data},expected)
        a=submit("PREDICT",{"answer":"2"})
        self.assertEqual("signs",a["visual"])
        self.assertEqual("interval",a["row_kinds"][-1])
        self.assertNotIn("values",a)
        prefix=["1","-2","3","1","-1","-1","1"]
        bad=submit("BUILD",{"values":prefix+["(-2,3]"]})
        self.assertEqual("BUILD",bad["phase"])
        self.assertEqual([True]*7+[False],bad["row_correct"])
        a=submit("BUILD",{"values":prefix+["(1,3] union (-2,1)"]})
        self.assertEqual("EXPLAIN",a["phase"])
        self.assertEqual("(-2,1) union (1,3]",a["values"][-1])
        r=a["choices"].index("Los polos y huecos nunca pertenecen al dominio; un cero permitido sí puede incluirse.")
        submit("EXPLAIN",{"reason":r})
        w=submit("REFLECT",{})
        self.assertEqual("interval",w["answer_kind"])
        self.assertNotIn("visual",w);self.assertNotIn("rows",w);self.assertNotIn("explanation",w)
        malformed=submit("WITHDRAW",{"answer":"1/0"})
        self.assertEqual("WITHDRAW",malformed["phase"])
        self.assertEqual("FORMAT",malformed["answer_status"])
        self.assertFalse(malformed["eligible_evidence"])
        self.assertNotIn("visual",malformed)
        self.assertEqual(before,self.req("/api/mm110/status")["modules"])
        self.assertIn("(x−7)(x+3)",w["prompt"])
        result=submit("WITHDRAW",{"answer":"(-inf,-3] union (2,7) union (7,inf)"})
        self.assertTrue(result["withdrawal_accepted"])
        self.assertFalse(result["eligible_evidence"])
        self.assertEqual(before,self.req("/api/mm110/status")["modules"])

    def test_direct_probes_before_route_without_access_or_mastery_credit(self):
        self.req("/api/mm110/probes",expected=401)
        self.req("/api/mm110/session",{},201)
        before=self.req("/api/mm110/status")["modules"]
        a=self.req("/api/mm110/probes/start",{"group":"F30"})
        self.assertNotIn("args",a)
        reason=a["choices"].index("El cuadrado de la hipotenusa es la suma de los cuadrados de los catetos.")
        bad=self.req("/api/mm110/probes/submit",{"attempt_id":a["attempt_id"],"answer":"7","reason":reason})
        self.assertFalse(bad["accepted"])
        self.assertEqual("REVIEW_AFTER_ATTEMPT",self.req("/api/mm110/probes")["F30"]["state"])
        b=self.req("/api/mm110/probes/start",{"group":"F30"})
        self.assertNotEqual(a["id"],b["id"])
        reason=b["choices"].index("El cuadrado de la hipotenusa es la suma de los cuadrados de los catetos.")
        other=build_opener(HTTPCookieProcessor(CookieJar()))
        self.req("/api/mm110/session",{},201,other)
        self.req("/api/mm110/probes/submit",{"attempt_id":b["attempt_id"],"answer":"13","reason":reason},400,other)
        good=self.req("/api/mm110/probes/submit",{"attempt_id":b["attempt_id"],"answer":"13","reason":reason})
        self.assertTrue(good["accepted"]);self.assertFalse(good["eligible_evidence"])
        partial=self.req("/api/mm110/probes")["F30"]
        self.assertEqual("NOT_OBSERVED",partial["state"])
        self.assertEqual("OBSERVED",partial["components"][0]["state"])
        c=self.req("/api/mm110/probes/start",{"group":"F30"})
        self.assertEqual("distancia-coordenadas",c["component"])
        reason_c=c["choices"].index("La distancia euclidiana es la raíz de la suma de cuadrados de diferencias de coordenadas.")
        result=self.req("/api/mm110/probes/submit",{"attempt_id":c["attempt_id"],"answer":"10","reason":reason_c})
        self.assertTrue(result["accepted"]);self.assertFalse(result["eligible_evidence"])
        status=self.req("/api/mm110/status")
        self.assertEqual(before,status["modules"])
        edge=next(e for t in status["prerequisite_support"]["targets"] if t["target"]=="F30" for e in t["supports"] if e.get("probe_group"))
        self.assertEqual("OBSERVED",edge["state"])
        self.assertEqual("NOT_OBSERVED",self.req("/api/mm110/probes",opener=other)["F30"]["state"])
        self.req("/api/f08/tutor-start",{"stage":"A"})
        self.req("/api/mm110/probes",expected=403)
        self.req("/api/mm110/probes/start",{"group":"F30"},403)
        self.req("/api/mm110/probes/submit",{"attempt_id":b["attempt_id"],"answer":"13","reason":reason},403)

    def test_support_first_exposure_recovery_and_active_boundary(self):
        self.req("/api/mm110/session",{},201)
        def support(target,skill,opener=None):
            status=self.req("/api/mm110/status",opener=opener)
            return next(e for t in status["prerequisite_support"]["targets"] if t["target"]==target
                        for e in t["supports"] if e["skill"]==skill)
        first=support("F03","foundation-sign")
        self.assertEqual(("NOT_OBSERVED","/f01#f01-a-sign-positive"),(first["state"],first["href"]))
        a=self.req("/api/f01/guided/start",{"item_id":"f01-a-sign-positive"})
        self.assertFalse(self.req("/api/f01/submit",{"attempt_id":a["attempt_id"],"answer":"-15","reason_choice":0})["accepted"])
        edge=support("F03","foundation-sign")
        self.assertEqual(("REVIEW_AFTER_ATTEMPT","/f01#f01-a-sign-recovery"),(edge["state"],edge["href"]))
        a=self.req("/api/f01/start",{"item_id":"f01-a-sign-recovery","mode":"learning_path"})
        self.assertTrue(self.req("/api/f01/submit",{"attempt_id":a["attempt_id"],"answer":"24","reason_choice":0})["accepted"])
        self.assertEqual("OBSERVED",support("F03","foundation-sign")["state"])
        self.assertEqual("OBSERVED",support("F12","foundation-sign")["state"])
        self.assertEqual("LOCKED",self.req("/api/mm110/status")["modules"]["M1"]["access"])
        self.assertEqual("UNASSESSED",self.req("/api/mm110/status")["modules"]["M0"]["mastery"])
        other=build_opener(HTTPCookieProcessor(CookieJar()))
        self.req("/api/mm110/session",{},201,other)
        self.assertEqual("NOT_OBSERVED",support("F03","foundation-sign",other)["state"])
        self.req("/api/f08/tutor-start",{"stage":"A"})
        self.assertNotIn("prerequisite_support",self.req("/api/mm110/status"))
        self.req("/api/f01/guided/start",{"item_id":"f01-a-fraction-negative"},403)

    def test_identity_and_real_prerequisites(self):
        self.req("/api/mm110/session",{},201)
        token=next(c.value for c in self.jar if c.name=="mm110")
        learner=self.server.course.m2.learner_for_token(token)
        self.assertIsNotNone(learner)
        for path in ("/api/f01/session","/api/m1/session","/api/f08/session"):
            self.req(path,{})
            self.assertEqual([token],[c.value for c in self.jar])
        state=self.req("/api/mm110/status")["modules"]
        self.assertEqual(state["M5"]["access"],"LOCKED")
        self.req("/api/f29/start",{},403)
        self.req("/api/m5-exam/start",{},403)
        self.assertEqual(state["M1"]["access"],"LOCKED")
        self.assertEqual(state["M2"]["access"],"LOCKED")
        self.req("/api/m1/guided/start",{"family":"F03","item_id":"m1-f03-a-1"},403)
        self.req("/api/f08/start",{},403)
        self.req("/api/m2-exam/start",{},403)
        self.assertEqual(state["M3"]["access"],"LOCKED")
        self.req("/api/f14/start",{},403)
        self.req("/api/f14/exam-start",{},403)
        self.assertEqual(state["M4"]["access"],"LOCKED")
        self.req("/api/f22/start",{},403)
        self.req("/api/f23/start",{},403)
        self.req("/api/f24/start",{},403)
        self.req("/api/f25/start",{},403)
        self.req("/api/f26/start",{},403)
        self.req("/api/f27/start",{},403)
        a=self.req("/api/f22/tutor-start",{"stage":"A"})
        self.assertEqual(self.req("/api/mm110/status")["resume"],"/m4-f22")
        self.req("/api/f14/progress",expected=403)
        from test_mm110_m4_f22 import answer as interval_answer
        sol,reason=interval_answer(a)
        self.assertFalse(self.req("/api/f22/submit",{"attempt_id":a["attempt_id"],"solution":sol,"reason":reason})["eligible_evidence"])
        # Voluntary tutor is available but cannot advance M1/M2 routes.
        r=self.req("/api/m1/assess",{"item_id":"m1-f03-a-1","answer":"5x^2","reason_choice":0})
        self.assertFalse(r["eligible_evidence"])
        a=self.req("/api/f08/tutor-start",{"stage":"A"})
        self.assertTrue(a["tutor"])
        self.req("/api/f01/guided/start",{"item_id":PRE[0][0]},403)
        reason=a["choices"].index("El denominador vale cero")
        r=self.req("/api/f08/submit",{"attempt_id":a["attempt_id"],"exclusions":["7"],"reason":reason})
        self.assertEqual(r["progress"]["completed"],0)
        for item,answer,reason in PRE+[TRANSFER[0][:3]]:
            a=self.req("/api/f01/guided/start",{"item_id":item})
            self.assertTrue(self.req("/api/f01/submit",{"attempt_id":a["attempt_id"],"answer":answer,"reason_choice":reason})["accepted"])
        self.assertTrue(self.req("/api/f01/progress")["access_granted"])
        m0=self.req("/api/mm110/status")["modules"]["M0"]
        self.assertEqual(8,m0["subskill_coverage"]["required"])
        self.assertEqual(8,m0["subskill_coverage"]["observed"])
        self.assertEqual(1,m0["subskill_coverage"]["fully_observed_families"])
        self.assertEqual(self.req("/api/mm110/status")["modules"]["M1"]["access"],"AVAILABLE")
        self.assertEqual(self.req("/api/mm110/status")["modules"]["M5"]["access"],"AVAILABLE")
        self.req("/api/f30/start",{},403)
        cases={i:a for i,a,_ in CASES}
        for f in FAMILIES:
            for stage,n,reason in (("a",1,0),("b",2,1),("c",3,2),("c",4,0),("t",5,1)):
                item=f"m1-{f.lower()}-{stage}-{n}"
                answer=cases[item]
                a=self.req("/api/m1/guided/start",{"family":f,"item_id":item})
                self.assertTrue(self.req("/api/m1/submit",{"attempt_id":a["attempt_id"],"answer":answer,"reason_choice":reason})["accepted"])
            for _ in range(3):
                a=self.req("/api/m1/reserved/start",{"family":f})
                self.req("/api/f08/start",{},403)
                correct,_,reason=key_for(a)
                self.assertTrue(self.req("/api/m1/reserved/submit",{"attempt_id":a["attempt_id"],"answer":correct,"reason_choice":reason})["eligible_evidence"])
        state=self.req("/api/mm110/status")
        self.assertEqual(state["modules"]["M1"]["completed"],6)
        coverage=state["modules"]["M1"]["subskill_coverage"]
        self.assertEqual(40,coverage["required"])
        self.assertGreater(coverage["observed"],0)
        self.assertLess(coverage["observed"],coverage["required"])
        self.assertEqual(state["modules"]["M2"]["access"],"AVAILABLE")
        self.assertEqual(self.req("/api/f08/start",{})["id"],"m2-f08-a")
        self.assertEqual(self.req("/api/mm110/status")["active_module"],"M2")
        self.req("/api/m1/catalog",expected=403)
        # A different authenticated browser cannot see this learner's grant.
        other=build_opener(HTTPCookieProcessor(CookieJar()))
        self.req("/api/mm110/session",{},201,other)
        self.assertEqual(self.req("/api/mm110/status",opener=other)["modules"]["M1"]["access"],"LOCKED")
        from mm110_course_http import Course
        self.assertEqual(Course(self.path).status(learner)["active_module"],"M2")
        self.req("/api/f14/tutor-start",{"stage":"A"},403)
        # Use authentic independent answer fixtures to complete the M2 store,
        # then exercise the integrated F14 API, preserving the same cookie.
        complete(self.server.course.m2,learner)
        state=self.req("/api/mm110/status")["modules"]
        self.assertEqual(state["M2"]["completed"],6)
        self.assertEqual(state["M3"]["access"],"AVAILABLE")
        self.assertEqual(state["M3"]["completed"],0)
        self.req("/api/f15/start",{},403)
        self.req("/api/f16/start",{},403)
        from test_mm110_m3_f14 import FIXTURES
        from mm110_m3_f14 import INDEX
        for _ in range(5):
            a=self.req("/api/f14/start",{})
            self.assertEqual(self.req("/api/mm110/status")["active_module"],"M3")
            self.req("/api/f08/progress",expected=403)
            step,solution,k=FIXTURES[a["id"]]
            reason=a["choices"].index(INDEX[a["id"]]["choices"][k])
            self.assertTrue(self.req("/api/f14/submit",{"attempt_id":a["attempt_id"],"step":step,"solution":solution,"reason":reason})["accepted"])
        self.assertEqual(self.req("/api/mm110/status")["modules"]["M3"]["completed"],1)
        self.req("/api/f16/start",{},403)
        from test_mm110_m3_f15_f16 import FIXTURES as QUADRATIC_FIXTURES
        from mm110_m3_f14 import ALL_INDEX
        for f,n in (("f15",2),("f16",3)):
            for _ in range(5):
                a=self.req("/api/"+f+"/start",{})
                self.assertEqual(self.req("/api/mm110/status")["resume"],"/m3-"+f)
                self.req("/api/f14/progress",expected=403)
                step,solution,k=QUADRATIC_FIXTURES[a["id"]]
                reason=a["choices"].index(ALL_INDEX[a["id"]]["choices"][k])
                self.assertTrue(self.req("/api/"+f+"/submit",{"attempt_id":a["attempt_id"],"step":step,"solution":solution,"reason":reason})["accepted"])
            self.assertEqual(self.req("/api/mm110/status")["modules"]["M3"]["completed"],n)
        # Exercise the two approved expansions after authentic F01/F12/F13/F15/F16 evidence.
        from test_mm110_expansion_route import ANS
        from mm110_expansion_route import INDEX as EXPANSION_INDEX
        prefix="/api/mm110/expansion-route"
        for family in ("P19-C1","P19-C2"):
            for stage in ("A","B","C1","C2","T"):
                a=self.req(prefix+"/start",{"family":family})
                self.assertEqual(stage,a["stage"])
                self.assertEqual({"active_module":"EXPANSION","resume":"/ampliaciones-ruta"},self.req("/api/mm110/status"))
                self.req("/api/f14/progress",expected=403)
                self.req("/api/mm110/expansion-foundations",expected=403)
                self.assertEqual(a,self.req(prefix+"/status")["active"])
                payload={"attempt_id":a["attempt_id"],"values":ANS[a["id"]],"reason":EXPANSION_INDEX[a["id"]]["reason"]}
                self.req(prefix+"/submit",payload,400,other)
                r=self.req(prefix+"/submit",payload)
                self.assertTrue(r["accepted"],r)
                self.assertEqual(stage in ("C1","C2","T"),r["eligible_evidence"])
            self.assertTrue(next(f for f in self.req(prefix+"/status")["families"] if f["family"]==family)["completed"])
        self.assertEqual(3,self.req("/api/mm110/status")["modules"]["M3"]["completed"])
        print("MM110_P195_HTTP authentic prerequisites; ten stages; legacy progress unchanged",flush=True)
        from test_mm110_m3_f17_f18 import FIXTURES as HIGHER_FIXTURES
        self.req("/api/f18/start",{},403)
        for f,n in (("f17",4),("f18",5)):
            for _ in range(5):
                a=self.req("/api/"+f+"/start",{})
                self.assertEqual(self.req("/api/mm110/status")["resume"],"/m3-"+f)
                self.req("/api/f14/progress",expected=403)
                step,solution,k=HIGHER_FIXTURES[a["id"]]
                reason=a["choices"].index(ALL_INDEX[a["id"]]["choices"][k])
                self.assertTrue(self.req("/api/"+f+"/submit",{"attempt_id":a["attempt_id"],"step":step,"solution":solution,"reason":reason})["accepted"])
            self.assertEqual(self.req("/api/mm110/status")["modules"]["M3"]["completed"],n)
        from test_mm110_m3_f19_f20 import FIXTURES as RADICAL_FIXTURES
        self.req("/api/f20/start",{},403)
        for f,n in (("f19",6),("f20",7)):
            for _ in range(5):
                a=self.req("/api/"+f+"/start",{})
                self.assertEqual(self.req("/api/mm110/status")["resume"],"/m3-"+f)
                self.req("/api/f14/progress",expected=403)
                step,solution,k=RADICAL_FIXTURES[a["id"]]
                reason=a["choices"].index(ALL_INDEX[a["id"]]["choices"][k])
                self.assertTrue(self.req("/api/"+f+"/submit",{"attempt_id":a["attempt_id"],"step":step,"solution":solution,"reason":reason})["accepted"])
            self.assertEqual(self.req("/api/mm110/status")["modules"]["M3"]["completed"],n)
        from test_mm110_m3_f21 import FIXTURES as MODEL_FIXTURES
        for _ in range(5):
            a=self.req("/api/f21/start",{})
            self.assertEqual(self.req("/api/mm110/status")["resume"],"/m3-f21")
            self.req("/api/f14/progress",expected=403)
            step,solution,k=MODEL_FIXTURES[a["id"]]
            reason=a["choices"].index(ALL_INDEX[a["id"]]["choices"][k])
            self.assertTrue(self.req("/api/f21/submit",{"attempt_id":a["attempt_id"],"step":step,"solution":solution,"reason":reason})["accepted"])
        self.assertEqual(self.req("/api/mm110/status")["modules"]["M3"]["completed"],8)
        from test_mm110_m3_cumulative import values
        e=self.req("/api/m3-exam/start",{})
        key=e["exam_id"]
        self.assertEqual(self.req("/api/mm110/status")["resume"],"/m3-exam")
        self.req("/api/f21/progress",expected=403)
        self.req("/api/m3-exam/finish",{"exam_id":key},400)
        for _ in range(8):
            a=e["current"];p,q,k=values(a)
            r=self.req("/api/m3-exam/submit",{"exam_id":key,"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k})
            self.assertEqual(set(r),{"status","exam"});e=r["exam"]
        self.assertTrue(e["ready_to_finish"])
        r=self.req("/api/m3-exam/finish",{"exam_id":key})
        self.assertEqual(r["score"],8)
        self.assertEqual(self.req("/api/mm110/status")["modules"]["M3"]["completed"],8)
        self.assertEqual(self.req("/api/mm110/status",opener=other)["modules"]["M3"]["access"],"LOCKED")
        self.assertEqual([token],[c.value for c in self.jar])
        self.assertEqual(self.req("/api/mm110/status")["modules"]["M4"]["access"],"AVAILABLE")
        self.req("/api/f23/start",{},403)
        for _ in range(5):
            a=self.req("/api/f22/start",{})
            self.assertEqual(self.req("/api/mm110/status")["resume"],"/m4-f22")
            self.req("/api/f21/progress",expected=403)
            sol,reason=interval_answer(a)
            self.assertTrue(self.req("/api/f22/submit",{"attempt_id":a["attempt_id"],"solution":sol,"reason":reason})["accepted"])
        state=self.req("/api/mm110/status")["modules"]["M4"]
        self.assertEqual((state["completed"],state["maximum"]),(1,7))
        a=self.req("/api/f22/exam-start",{})
        sol,reason=interval_answer(a)
        self.assertEqual(self.req("/api/f22/submit",{"attempt_id":a["attempt_id"],"solution":sol,"reason":reason}),{"status":"RECORDED"})
        self.req("/api/f14/progress",expected=403)
        self.assertTrue(self.req("/api/f22/exam-finish",{"attempt_id":a["attempt_id"]})["accepted"])
        from test_mm110_m4_f23 import FIXTURES as AFFINE_FIXTURES
        from mm110_m4_f22 import ALL_INDEX as M4_INDEX
        for _ in range(5):
            a=self.req("/api/f23/start",{})
            self.assertEqual(self.req("/api/mm110/status")["resume"],"/m4-f23")
            self.req("/api/f22/progress",expected=403)
            p,q=AFFINE_FIXTURES[a["id"].removeprefix("m4-f23-")]
            i=M4_INDEX[a["id"]]; k=a["choices"].index(i["choices"][i["correct_reason"]])
            self.assertTrue(self.req("/api/f23/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k})["accepted"])
        self.assertEqual(self.req("/api/mm110/status")["modules"]["M4"]["completed"],2)
        self.assertTrue(self.req("/api/mm110/status")["modules"]["M4"]["family_ready"]["F24"])
        a=self.req("/api/f23/exam-start",{})
        p,q=AFFINE_FIXTURES[a["id"].removeprefix("m4-f23-")]
        i=M4_INDEX[a["id"]]; k=a["choices"].index(i["choices"][i["correct_reason"]])
        self.assertEqual(self.req("/api/f23/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k}),{"status":"RECORDED"})
        self.req("/api/f22/progress",expected=403)
        self.assertTrue(self.req("/api/f23/exam-finish",{"attempt_id":a["attempt_id"]})["accepted"])
        from test_mm110_m4_f24 import answer as compound_answer
        for _ in range(5):
            a=self.req("/api/f24/start",{})
            self.assertEqual(self.req("/api/mm110/status")["resume"],"/m4-f24")
            self.req("/api/f23/progress",expected=403)
            p,q,k=compound_answer(a)
            self.assertTrue(self.req("/api/f24/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k})["accepted"])
        state=self.req("/api/mm110/status")["modules"]["M4"]
        self.assertEqual((state["completed"],state["maximum"]),(3,7))
        a=self.req("/api/f24/exam-start",{})
        p,q,k=compound_answer(a)
        self.assertEqual(self.req("/api/f24/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k}),{"status":"RECORDED"})
        self.req("/api/f22/progress",expected=403)
        self.assertTrue(self.req("/api/f24/exam-finish",{"attempt_id":a["attempt_id"]})["accepted"])
        from test_mm110_m4_f25 import answer as sign_answer
        self.assertTrue(self.req("/api/mm110/status")["modules"]["M4"]["family_ready"]["F25"])
        for _ in range(5):
            a=self.req("/api/f25/start",{})
            self.assertEqual(self.req("/api/mm110/status")["resume"],"/m4-f25")
            self.req("/api/f24/progress",expected=403)
            p,q,k=sign_answer(a)
            self.assertTrue(self.req("/api/f25/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k})["accepted"])
        state=self.req("/api/mm110/status")["modules"]["M4"]
        self.assertEqual((state["completed"],state["maximum"]),(4,7))
        a=self.req("/api/f25/exam-start",{})
        p,q,k=sign_answer(a)
        self.assertEqual(self.req("/api/f25/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k}),{"status":"RECORDED"})
        self.req("/api/f22/progress",expected=403)
        self.assertTrue(self.req("/api/f25/exam-finish",{"attempt_id":a["attempt_id"]})["accepted"])
        from test_mm110_m4_f26 import answer as rational_sign_answer
        self.assertTrue(self.req("/api/mm110/status")["modules"]["M4"]["family_ready"]["F26"])
        for _ in range(5):
            a=self.req("/api/f26/start",{})
            self.assertEqual(self.req("/api/mm110/status")["resume"],"/m4-f26")
            self.req("/api/f25/progress",expected=403)
            p,q,k=rational_sign_answer(a)
            self.assertTrue(self.req("/api/f26/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k})["accepted"])
        state=self.req("/api/mm110/status")["modules"]["M4"]
        self.assertEqual((state["completed"],state["maximum"]),(5,7))
        a=self.req("/api/f26/exam-start",{})
        p,q,k=rational_sign_answer(a)
        self.assertEqual(self.req("/api/f26/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k}),{"status":"RECORDED"})
        self.req("/api/f22/progress",expected=403)
        self.assertTrue(self.req("/api/f26/exam-finish",{"attempt_id":a["attempt_id"]})["accepted"])
        from test_mm110_m4_f27 import answer as absolute_answer
        self.assertTrue(self.req("/api/mm110/status")["modules"]["M4"]["family_ready"]["F27"])
        for _ in range(5):
            a=self.req("/api/f27/start",{})
            self.assertEqual(self.req("/api/mm110/status")["resume"],"/m4-f27")
            self.req("/api/f26/progress",expected=403)
            p,q,k=absolute_answer(a)
            self.assertTrue(self.req("/api/f27/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k})["accepted"])
        state=self.req("/api/mm110/status")["modules"]["M4"]
        self.assertEqual((state["completed"],state["maximum"]),(6,7))
        a=self.req("/api/f27/exam-start",{})
        p,q,k=absolute_answer(a)
        self.assertEqual(self.req("/api/f27/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k}),{"status":"RECORDED"})
        self.req("/api/f22/progress",expected=403)
        self.assertTrue(self.req("/api/f27/exam-finish",{"attempt_id":a["attempt_id"]})["accepted"])
        from test_mm110_m4_f28 import answer as context_answer
        self.assertTrue(self.req("/api/mm110/status")["modules"]["M4"]["family_ready"]["F28"])
        for _ in range(5):
            a=self.req("/api/f28/start",{})
            self.assertNotIn("model",a)
            self.assertEqual(self.req("/api/mm110/status")["resume"],"/m4-f28")
            self.req("/api/f27/progress",None,403)
            p,q,k=context_answer(a)
            self.assertTrue(self.req("/api/f28/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k})["accepted"])
        state=self.req("/api/mm110/status")["modules"]["M4"]
        self.assertEqual((state["completed"],state["maximum"]),(7,7))
        from test_mm110_m4_cumulative import values
        e=self.req("/api/m4-exam/start",{})
        self.assertEqual(e["maximum"],7)
        self.assertEqual(self.req("/api/mm110/status")["resume"],"/m4-exam")
        self.req("/api/f22/progress",expected=403)
        self.req("/api/m3-exam/status",expected=403)
        self.req("/api/m4-exam/finish",{"exam_id":e["exam_id"]},400)
        key=e["exam_id"]
        while not e["ready_to_finish"]:
            a=e["current"];p,q,k=values(a)
            response=self.req("/api/m4-exam/submit",{"exam_id":key,"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k})
            self.assertEqual(set(response),{"status","exam"})
            e=response["exam"]
            self.assertEqual(e,self.req("/api/m4-exam/active"))
        v=self.req("/api/m4-exam/finish",{"exam_id":key})
        self.assertEqual(v["score"],7,v)
        self.assertTrue(all(not x["eligible_evidence"] for x in v["reviews"]))
        self.assertEqual(self.req("/api/m4-exam/finish",{"exam_id":key}),v)
        # P18: extend the same learner/session to the full second curricular
        # branch via authentic HTTP routes, no synthetic access grants.
        from test_mm110_m5_oracle import values as v5
        from test_mm110_m6_route import values as v6
        from test_mm110_m7_route import values as v7
        from test_mm110_m8_route import values as v8
        from test_mm110_m9_route import values as v9
        for module,first,last,key_values in (
            ("M5",29,35,v5),("M6",36,43,v6),("M7",44,51,v7),
            ("M8",52,59,v8),("M9",60,67,v9)):
            with self.subTest(module=module):
                prefix="/api/"+module.lower()+"-exam"
                state=self.req("/api/mm110/status")["modules"]
                self.assertEqual("AVAILABLE",state[module]["access"])
                self.assertEqual(0,state[module]["completed"])
                self.req("/api/f"+str(first+1)+"/start",{},403)
                for n in range(first,last+1):
                    f="f"+str(n)
                    for stage in ("A","B","C1","C2","T"):
                        a=self.req("/api/"+f+"/start",{})
                        self.assertEqual(stage,a["stage"])
                        self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                        if stage=="T":
                            current=self.req("/api/mm110/status")
                            self.assertEqual(module,current["active_module"])
                            self.assertEqual("/"+module.lower()+"-"+f,current["resume"])
                            self.req("/api/f22/progress",expected=403)
                            self.assertEqual(a,self.req("/api/"+f+"/active"))
                        p,z,k=key_values(a)
                        result=self.req("/api/"+f+"/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":z,"reason":k})
                        self.assertTrue(result["accepted"],(module,f,stage))
                        self.assertEqual(stage in ("C1","C2","T"),result["eligible_evidence"],(module,f,stage))
                    state=self.req("/api/mm110/status")["modules"][module]
                    self.assertEqual(n-first+1,state["completed"])
                before=self.req("/api/mm110/status")["modules"]
                e=self.req(prefix+"/start",{});exam_id=e["exam_id"]
                self.assertEqual(last-first+1,e["maximum"])
                self.assertEqual("/"+module.lower()+"-exam",self.req("/api/mm110/status")["resume"])
                self.req("/api/f22/progress",expected=403)
                self.req(prefix+"/finish",{"exam_id":exam_id},400)
                examined=set()
                while not e["ready_to_finish"]:
                    a=e["current"]
                    self.assertNotIn(a["family"],examined);examined.add(a["family"])
                    self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                    p,z,k=key_values(a)
                    r=self.req(prefix+"/submit",{"exam_id":exam_id,"attempt_id":a["attempt_id"],"step":p,"solution":z,"reason":k})
                    self.assertEqual({"status","exam"},set(r))
                    e=r["exam"]
                self.assertEqual({"F"+str(n) for n in range(first,last+1)},examined)
                review=self.req(prefix+"/finish",{"exam_id":exam_id})
                self.assertEqual(last-first+1,review["score"])
                self.assertTrue(all(not row["eligible_evidence"] for row in review["reviews"]))
                self.assertEqual(review,self.req(prefix+"/finish",{"exam_id":exam_id}))
                after=self.req("/api/mm110/status")["modules"]
                self.assertEqual(before,after)
                self.assertEqual([token],[c.value for c in self.jar])
        final=self.req("/api/mm110/status")
        self.assertIsNone(final["active_module"])
        self.assertEqual("LOCAL_PROGRESS_ONLY",final["authority"])
        self.assertEqual(10,len(final["modules"]))
        self.assertEqual(67,sum(m["completed"] for m in final["modules"].values()))
        self.assertTrue(all(m["access"]=="AVAILABLE" and m["completed"]==m["maximum"] for m in final["modules"].values()))
        self.assertEqual(final,Course(self.path).status(learner))
        # P19.6: the same learner has now completed the native prerequisites
        # through actual public HTTP activities. No mocked readiness or grants.
        prefix="/api/mm110/expansion-route"
        self.assertEqual(7,len(self.req(prefix+"/status")["families"]))
        for family in ("P19-C3","P19-S1","P19-S2","P19-S3","P19-S4"):
            with self.subTest(expansion=family):
                self.req(prefix+"/start",{"family":family},403,other)
                readiness=next(f for f in self.req(prefix+"/status")["families"] if f["family"]==family)
                self.assertTrue(readiness["ready"],readiness)
                for stage in ("A","B","C1","C2","T"):
                    a=self.req(prefix+"/start",{"family":family})
                    self.assertEqual(stage,a["stage"])
                    self.assertFalse({"checks","reason","feedback"}&set(a))
                    self.assertEqual(a,self.req(prefix+"/status")["active"])
                    self.req("/api/f14/progress",expected=403)
                    reason=EXPANSION_INDEX[a["id"]]["reason"]
                    payload={"attempt_id":a["attempt_id"],"values":ANS[a["id"]],"reason":reason}
                    self.req(prefix+"/submit",payload,400,other)
                    if stage=="C1":
                        wrong={**payload,"reason":(reason+1)%3}
                        result=self.req(prefix+"/submit",wrong)
                        self.assertFalse(result["accepted"])
                        self.assertFalse(result["eligible_evidence"])
                        first=a["id"]
                        a=self.req(prefix+"/start",{"family":family})
                        self.assertNotEqual(first,a["id"])
                        payload={"attempt_id":a["attempt_id"],"values":ANS[a["id"]],"reason":EXPANSION_INDEX[a["id"]]["reason"]}
                    result=self.req(prefix+"/submit",payload)
                    self.assertTrue(result["accepted"],(family,stage,result))
                    self.assertEqual(stage in ("C1","C2","T"),result["eligible_evidence"])
                    self.assertEqual(result,self.req(prefix+"/submit",payload))
                p=next(f for f in self.req(prefix+"/status")["families"] if f["family"]==family)
                self.assertTrue(p["completed"])
                self.assertEqual(3,p["autonomous_evidence"])
                self.assertEqual(final,self.req("/api/mm110/status"))
        self.assertTrue(all(f["completed"] for f in self.req(prefix+"/status")["families"]))
        self.assertFalse(any(f["completed"] for f in self.req(prefix+"/status",opener=other)["families"]))
        self.assertEqual(final,Course(self.path).status(learner))
        print("MM110_P196_HTTP seven persistent expansions; five additional routes with authentic native prerequisites; unique retry, replay, isolation, no legacy mastery change",flush=True)
        from test_mm110_expansion_exam import ANS as EXAM_ANS
        from mm110_expansion_exam import INDEX as EXAM_INDEX
        before_expansion=self.req(prefix+"/status")
        exam_prefix="/api/mm110/expansion-exam"
        self.req(exam_prefix+"/start",{},403,other)
        self.assertTrue(self.req(exam_prefix+"/status")["available"])
        e=self.req(exam_prefix+"/start",{});exam_id=e["exam_id"]
        self.assertEqual({"active_module":"EXPANSION_EXAM","resume":"/ampliaciones-examen"},self.req("/api/mm110/status"))
        self.req(prefix+"/status",expected=403)
        self.req("/api/mm110/expansion-foundations",expected=403)
        self.req("/api/f14/progress",expected=403)
        self.req(exam_prefix+"/finish",{"exam_id":exam_id},400)
        while not e["ready_to_finish"]:
            a=e["current"]
            self.assertFalse({"checks","reason","feedback"}&set(a))
            payload={"exam_id":exam_id,"item_id":a["id"],"values":EXAM_ANS[a["id"]],"reason":EXAM_INDEX[a["id"]]["reason"]}
            self.req(exam_prefix+"/submit",payload,400,other)
            result=self.req(exam_prefix+"/submit",payload)
            self.assertEqual({"status","exam"},set(result));self.assertEqual("RECORDED",result["status"])
            e=result["exam"]
            self.assertIsNone(self.req(exam_prefix+"/status")["review"])
        review=self.req(exam_prefix+"/finish",{"exam_id":exam_id})
        self.assertEqual(7,review["score"])
        self.assertEqual(review,self.req(exam_prefix+"/finish",{"exam_id":exam_id}))
        self.assertTrue(all(not r["eligible_evidence"] for r in review["reviews"]))
        self.assertEqual(before_expansion,self.req(prefix+"/status"))
        self.assertEqual(final,self.req("/api/mm110/status"))
        print("MM110_P197_EXAM_HTTP authentic seven completed routes; separate no-credit exam and active boundaries",flush=True)
        separate=self.req("/api/mm110/status",opener=other)
        self.assertEqual(0,sum(m["completed"] for m in separate["modules"].values()))
        self.assertTrue(all(m["access"]=="LOCKED" for k,m in separate["modules"].items() if k!="M0"))
        print("MM110_P18_INTEGRATED_ROUTE 10 modules 67 local family completions; M5-M9 HTTP exams; no exam credit; reopened storage; separate learner",flush=True)
    def test_m5_real_prerequisite_and_accumulation(self):
        self.req("/api/mm110/session",{},201)
        for item,answer,reason in PRE+[TRANSFER[0][:3]]:
            a=self.req("/api/f01/guided/start",{"item_id":item})
            self.assertTrue(self.req("/api/f01/submit",{"attempt_id":a["attempt_id"],"answer":answer,"reason_choice":reason})["accepted"])
        from test_mm110_m5_oracle import values
        for n in range(29,36):
            f="f"+str(n)
            for _ in range(5):
                a=self.req("/api/"+f+"/start",{})
                self.assertEqual(self.req("/api/mm110/status")["resume"],"/m5-"+f)
                self.req("/api/f22/progress",expected=403)
                p,q,k=values(a)
                self.assertTrue(self.req("/api/"+f+"/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k})["accepted"])
        self.assertEqual(self.req("/api/mm110/status")["modules"]["M5"]["completed"],7)
        e=self.req("/api/m5-exam/start",{});key=e["exam_id"]
        self.assertEqual(self.req("/api/mm110/status")["resume"],"/m5-exam")
        self.req("/api/f29/progress",expected=403)
        self.req("/api/m5-exam/finish",{"exam_id":key},400)
        while not e["ready_to_finish"]:
            a=e["current"];p,q,k=values(a)
            v=self.req("/api/m5-exam/submit",{"exam_id":key,"attempt_id":a["attempt_id"],"step":p,"solution":q,"reason":k})
            self.assertEqual(set(v),{"status","exam"});e=v["exam"]
        v=self.req("/api/m5-exam/finish",{"exam_id":key})
        self.assertEqual(v["score"],7)
        self.assertTrue(all(not x["eligible_evidence"] for x in v["reviews"]))
    def test_exam_barrier(self):
        self.req("/api/mm110/session",{},201)
        # Existing F01 exam is started by actual HTTP route.
        a=self.req("/api/f01/exam/set/start",{})
        self.assertIsNotNone(a)
        self.assertEqual(self.req("/api/mm110/status")["active_module"],"M0")
        self.req("/api/m1/catalog",expected=403)
        self.req("/api/m2-exam/status",expected=403)
        self.req("/api/f08/tutor-start",{"stage":"A"},403)

    def test_registered_coverage_separate_from_route_mastery(self):
        self.req("/api/mm110/session",{},201)
        token=next(c.value for c in self.jar if c.name=="mm110")
        u=self.server.course.m2.learner_for_token(token)
        state=self.req("/api/mm110/status")["modules"]
        self.assertEqual(8,state["M0"]["subskill_coverage"]["required"])
        self.assertEqual(0,state["M0"]["subskill_coverage"]["observed"])
        self.assertEqual(0,state["M0"]["completed"])
        a=self.req("/api/f01/guided/start",{"item_id":"f01-a-sign-positive"})
        self.assertTrue(self.req("/api/f01/submit",{"attempt_id":a["attempt_id"],"answer":"15","reason_choice":0})["accepted"])
        state=self.req("/api/mm110/status")["modules"]
        self.assertEqual(1,state["M0"]["subskill_coverage"]["observed"])
        self.assertEqual(0,state["M0"]["completed"])
        self.assertEqual("LOCKED",state["M1"]["access"])
        initial=state["M9"]["subskill_coverage"]
        self.assertEqual(40,initial["required"])
        self.assertEqual(0,initial["observed"])
        self.assertEqual(0,initial["fully_observed_families"])
        self.assertEqual(40,state["M1"]["subskill_coverage"]["required"])
        self.assertEqual(6,state["M1"]["subskill_coverage"]["families_reported"])
        self.assertEqual(0,state["M1"]["subskill_coverage"]["observed"])
        self.assertEqual("LOCKED",state["M1"]["access"])
        self.assertEqual(38,state["M2"]["subskill_coverage"]["required"])
        self.assertEqual(0,state["M2"]["subskill_coverage"]["observed"])
        from test_mm110_m9_route import values
        store=self.server.course.m9_stores["F60"]
        for _ in range(5):
            a=store.start(u);p,z,k=values(a)
            self.assertTrue(store.submit(u,a["attempt_id"],z,k,p)["accepted"])
        state=self.req("/api/mm110/status")["modules"]["M9"]
        self.assertEqual(1,state["completed"])
        self.assertEqual("LOCKED",state["access"])
        self.assertEqual(2,state["subskill_coverage"]["observed"])
        self.assertEqual(0,state["subskill_coverage"]["fully_observed_families"])
        for _ in range(2):
            a=store.start(u,"coverage");p,z,k=values(a)
            self.assertTrue(store.submit(u,a["attempt_id"],z,k,p)["accepted"])
        state=self.req("/api/mm110/status")["modules"]["M9"]
        self.assertEqual(1,state["completed"])
        self.assertEqual(4,state["subskill_coverage"]["observed"])
        self.assertEqual(1,state["subskill_coverage"]["fully_observed_families"])
        self.assertEqual("LOCKED",state["access"])
