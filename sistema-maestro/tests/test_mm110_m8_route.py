"""M8 route, recovery, exposure, cumulative exams and actual shared HTTP boundary."""
import sys,tempfile,unittest,json,threading
from pathlib import Path
from urllib.request import Request,build_opener,HTTPCookieProcessor
from urllib.error import HTTPError
from http.cookiejar import CookieJar
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m8_assess import POOLS,ALL_INDEX
from mm110_m8_store import Store
from mm110_m8_cumulative import Cumulative
from mm110_course_http import Server
from test_mm110_f01_transfer import PRE,TRANSFER
from test_mm110_m5_oracle import values as m5_values
from test_mm110_m6_route import values as m6_values
from test_mm110_m7_route import values as m7_values
def values(a):
    i=ALL_INDEX[a["id"]]
    p,z=i["expected"]
    return p,z,a["choices"].index(i["choices"][i["correct_reason"]])
def answer(store,u,a):
    p,z,k=values(a);return store.submit(u,a["attempt_id"],z,k,p)
class M8Routes(unittest.TestCase):
    def test_branch_inverse_condition_is_not_given_before_transfer(self):
        from mm110_m8_assess import assess
        item=ALL_INDEX["m8-f58-t-5"]
        self.assertEqual(0,item["correct_reason"])
        preview=" ".join(item["choices"])
        for leak in ("t−7≤0","están a la derecha de 7","exige x-h<=0"):
            self.assertNotIn(leak,preview)
        self.assertIn("g(3)=6≠8",item["feedback"])
        step,solution=item["expected"]
        self.assertTrue(assess(item["id"],solution,0,step)["accepted"])
        self.assertFalse(assess(item["id"],solution,1,step)["accepted"])
        self.assertFalse(assess(item["id"],"si",0,step)["accepted"])
    def test_f52_transfer_options_do_not_supply_composition_intermediates(self):
        item=ALL_INDEX["m8-f52-t-4"]
        self.assertEqual(["fuera,6","fuera,-2"],item["expected"])
        self.assertEqual(0,item["correct_reason"])
        joined=" ".join(item["choices"])
        for leaked in ("g(−3)","f(−3)","g(6)","=6","=−2"):
            self.assertNotIn(leaked,joined)
        self.assertIn("g(6)=−2",item["feedback"])
    def test_f56_transfer_requires_inversion_without_giving_the_method(self):
        from mm110_m8_assess import assess
        cases = (
            ("m8-f56-t-3", "[-3,-1] union (5,11]|[-5,-2) union [1,3]", "-3,1,-1,3,closed,closed;5,-2,11,-5,open,closed"),
            ("m8-f56-t-4", "[-4,-4] union (1,9]|(-3,1] union [5,5]", "-4,5,-4,5,closed,closed;1,-3,9,1,open,closed"),
            ("m8-f56-t-5", "[-5,-1] union [1,1] union (5,14]|[-4,-1) union [2,4] union [6,6]", "-5,2,-1,4,closed,closed;1,6,1,6,closed,closed;5,-1,14,-4,open,closed"),
        )
        for ident, proof, solution in cases:
            with self.subTest(id=ident):
                item = ALL_INDEX[ident]
                self.assertIn("Construye la gráfica de la función inversa", item["prompt"])
                self.assertNotIn("Refleja toda la gráfica", item["prompt"])
                self.assertTrue(assess(ident, solution, 0, proof)["accepted"])
                self.assertFalse(assess(ident, solution, 1, proof)["accepted"])
                self.assertFalse(assess(ident, solution.replace("open,closed", "closed,closed"), 0, proof)["accepted"])

    def test_p1411_contextual_transfer_recovery(self):
        cases=[
            ("F52","m8-f52-t-3","m8-f52-t-1","4,0"),
            ("F53","m8-f53-t-3","m8-f53-t-1","(3*x-2)^2+5|[1,4]"),
            ("F54","m8-f54-t-3","m8-f54-t-1","[5,6]"),
            ("F55","m8-f55-t-3","m8-f55-t-1","no"),
            ("F56","m8-f56-t-5","m8-f56-t-3","-5,2,-1,4,closed,closed;1,6,1,6,closed,closed;5,-1,14,-4,closed,closed"),
            ("F57","m8-f57-t-3","m8-f57-t-4","2,7,0,5|[-17/2,13/2]"),
            ("F58","m8-f58-t-3","m8-f58-t-5","si"),
            ("F59","m8-f59-t-3","m8-f59-t-1","[6,6]"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"context.sqlite"
            for f,ident,fallback,wrong in cases:
                with self.subTest(family=f):
                    s=Store(db,f)
                    for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                    a=s.start("u");self.assertEqual(ident,a["id"])
                    self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                    self.assertEqual(f=="F56","source_segments" in a)
                    if f=="F56":
                        self.assertIn("Construye la gráfica de la función inversa",a["prompt"])
                        self.assertNotIn("Refleja toda la gráfica",a["prompt"])
                    p,z,k=values(a)
                    bad=s.submit("u",a["attempt_id"],wrong,k,p)
                    self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                    self.assertEqual("T",s.progress("u")["stage"])
                    s=Store(db,f);a=s.start("u");self.assertEqual(fallback,a["id"])
                    good=answer(s,"u",a);self.assertTrue(good["accepted"]);self.assertTrue(good["eligible_evidence"])
                    self.assertEqual("MASTERED",s.progress("u")["mastery"])
                    self.assertEqual("COMPLETE",s.progress("u")["status"])
                    self.assertEqual("A",s.progress("other")["stage"])
    def test_p152_diverse_recovery_after_three_prior_transfers(self):
        cases=[
            ("F58","m8-f58-t-4",["m8-f58-t-3","m8-f58-t-5","m8-f58-t-2"],["si","si","dominio"]),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"diversity.sqlite"
            for f,ident,prior,wrong_answers in cases:
                with self.subTest(family=f):
                    s=Store(db,f)
                    for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                    historical="m8-f58-t-1"
                    self.assertIn(historical,s.index)
                    self.assertNotIn(historical,{i["id"] for i in s.bank})
                    self.assertTrue(s.grade(historical,"dominio",0,"x-h<=0")["accepted"])
                    for old,wrong in zip(prior,wrong_answers):
                        a=s.start("u");self.assertEqual(old,a["id"])
                        p,z,k=values(a)
                        bad=s.submit("u",a["attempt_id"],wrong,k,p)
                        self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                        self.assertEqual("T",s.progress("u")["stage"])
                        self.assertEqual("IN_PROGRESS",s.progress("u")["status"])
                    s=Store(db,f);a=s.start("u");self.assertEqual(ident,a["id"])
                    self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                    self.assertEqual(a,s.start("u"))
                    result=answer(s,"u",a)
                    self.assertTrue(result["accepted"]);self.assertTrue(result["eligible_evidence"])
                    self.assertEqual("MASTERED",s.progress("u")["mastery"])
                    self.assertEqual("COMPLETE",s.progress("u")["status"])
                    self.assertEqual("A",s.progress("other")["stage"])
                    print("MM110_P152_DIVERSE_RECOVERY "+f,flush=True)
    def test_f59_physical_filter_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"f59.sqlite"
            s=Store(db,"F59")
            historical="m8-f59-t-2"
            self.assertIn(historical,s.index)
            self.assertNotIn(historical,{i["id"] for i in s.bank})
            self.assertTrue(s.grade(historical,"vacio",0,"9-(x-2)^2|[5,9)|m|m2")["accepted"])
            for _ in range(4):
                self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            for ident,wrong in (("m8-f59-t-3","[6,6]"),("m8-f59-t-1","0")):
                a=s.start("u");self.assertEqual(ident,a["id"])
                p,z,k=values(a)
                if ident == "m8-f59-t-1":
                    before = s.progress("u")
                    self.assertEqual({"status": "INVALID_INPUT"}, s.submit("u", a["attempt_id"], "@@@", k, p))
                    s = Store(db, "F59")
                    self.assertEqual(before, s.progress("u"))
                    self.assertEqual(a, s.start("u"))
                bad=s.submit("u",a["attempt_id"],wrong,k,p)
                self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                self.assertEqual("IN_PROGRESS",s.progress("u")["status"])
            s=Store(db,"F59");a=s.start("u")
            self.assertEqual("m8-f59-t-4",a["id"])
            self.assertEqual(a,s.start("u"))
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            p,z,k=values(a)
            result=s.submit("u",a["attempt_id"],z,k,p)
            self.assertTrue(result["accepted"]);self.assertTrue(result["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("COMPLETE",s.progress("u")["status"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F59_PHYSICAL_FILTER unique local preimage, recovery verified",flush=True)

    def test_all_routes_coverage_and_balanced_exam(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"local.sqlite"
            stores={f:Store(db,f) for f in POOLS};c=Cumulative(stores)
            with self.assertRaises(ValueError):c.start("u")
            for f,s in stores.items():
                a=s.start("u","tutor","A")
                self.assertFalse(answer(s,"u",a)["eligible_evidence"])
                for _ in range(5):
                    a=s.start("u");s=Store(db,f)
                    self.assertEqual(a,s.start("u"))
                    self.assertFalse({"expected","feedback","stimulus","correct_reason"}&set(a))
                    self.assertTrue(answer(s,"u",a)["accepted"])
                self.assertEqual(s.progress("u")["mastery"],"MASTERED")
                while s.progress("u")["coverage"]["available"]:
                    p=s.progress("u")["coverage"]
                    target=next(x for x in reversed(p["missing"]) if x not in p["exhausted"])
                    a=s.start("u","coverage",skill=target)
                    self.assertEqual(target,ALL_INDEX[a["id"]]["subskill"])
                    self.assertEqual(a,s.start("u","coverage",skill=target))
                    with self.assertRaises(ValueError):s.start("u","coverage",skill="unknown skill")
                    v=answer(s,"u",a)
                    self.assertTrue(v["coverage_evidence"]);self.assertFalse(v["eligible_evidence"])
                self.assertEqual([],s.progress("u")["coverage"]["missing"])
            a=stores["F52"].start("u","exam")
            self.assertEqual({"status":"RECORDED"},answer(stores["F52"],"u",a))
            self.assertTrue(stores["F52"].finish_exam("u",a["attempt_id"])["accepted"])
            used={a["id"]}
            self.assertEqual(2,c.status("u")["balanced_remaining"])
            for _ in range(2):
                e=c.start("u");key=e["exam_id"];families=set()
                self.assertEqual(e,Cumulative({f:Store(db,f) for f in POOLS}).active("u"))
                with self.assertRaises(ValueError):c.finish("u",key)
                with self.assertRaises(ValueError):stores["F52"].start("u","exam")
                with patch("mm110_m8_cumulative.assess",side_effect=AssertionError("early grade")):
                    while not e["ready_to_finish"]:
                        a=e["current"];families.add(a["family"])
                        self.assertNotIn(a["id"],used);used.add(a["id"])
                        p,z,k=values(a)
                        v=c.submit("u",key,a["attempt_id"],p,z,k)
                        self.assertEqual(set(v),{"status","exam"})
                        self.assertEqual(v,c.submit("u",key,a["attempt_id"],p,z,k))
                        e=v["exam"]
                self.assertEqual(set(POOLS),families)
                review=c.finish("u",key)
                self.assertEqual(8,review["score"],review)
                self.assertEqual(review,c.finish("u",key))
                self.assertTrue(all(not i["eligible_evidence"] for i in review["reviews"]))
            self.assertEqual(0,c.status("u")["balanced_remaining"])
            self.assertIsNone(c.active("other"))
    def test_inverse_graph_coverage_and_no_answer_exposure(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"inverse.sqlite";s=Store(db,"F56")
            for _ in range(5):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            before=s.progress("u")
            a=s.start("u","coverage",skill="inversa_grafica")
            self.assertEqual("m8-f56-c2-graph-1",a["id"])
            self.assertEqual({"x1":"-3","y1":"-5","x2":"-1","y2":"-1","lc":True,"hc":False},a["source_segments"][0])
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            p,z,k=values(a)
            bad=s.submit("u",a["attempt_id"],"-5,-1,-1,-3,closed,open;2,2,4,0,closed,closed",k,p)
            self.assertFalse(bad["accepted"]);self.assertFalse(bad["coverage_evidence"])
            a=Store(db,"F56").start("u","coverage",skill="inversa_grafica")
            self.assertEqual("m8-f56-c2-graph-2",a["id"])
            ok=answer(s,"u",a);self.assertTrue(ok["coverage_evidence"]);self.assertFalse(ok["eligible_evidence"])
            after=s.progress("u");self.assertIn("inversa_grafica",after["coverage"]["observed"])
            for field in ("mastery","completed","exam_available"):self.assertEqual(before[field],after[field])

    def test_http_prerequisite_tutor_and_active_boundary(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"local.sqlite") as server:
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            try:
                base="http://127.0.0.1:"+str(server.server_port)
                jar=CookieJar();opener=build_opener(HTTPCookieProcessor(jar))
                def req(path,data=None,status=200):
                    request=Request(base+path,data=None if data is None else json.dumps(data).encode(),headers={"Content-Type":"application/json","Origin":base})
                    try:
                        with opener.open(request,timeout=20) as response:
                            self.assertEqual(status,response.status);return json.loads(response.read())
                    except HTTPError as e:
                        self.assertEqual(status,e.code);return json.loads(e.read())
                req("/api/mm110/session",{},201)
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M8"]["access"])
                req("/api/f52/start",{},403);req("/api/m8-exam/start",{},403)
                a=req("/api/f52/tutor-start",{"stage":"A"})
                self.assertEqual("/m8-f52",req("/api/mm110/status")["resume"])
                req("/api/f53/progress",status=403);req("/api/f29/progress",status=403)
                p,z,k=values(a)
                self.assertFalse(req("/api/f52/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":z,"reason":k})["eligible_evidence"])
                # M0 authentic HTTP evidence followed by real M5, M6 and M7 store evidence.
                for item,ans,k in PRE+[TRANSFER[0][:3]]:
                    a=req("/api/f01/guided/start",{"item_id":item})
                    self.assertTrue(req("/api/f01/submit",{"attempt_id":a["attempt_id"],"answer":ans,"reason_choice":k})["accepted"])
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M8"]["access"])
                token=next(c.value for c in jar if c.name=="mm110")
                u=server.course.m2.learner_for_token(token)
                for s in server.course.m5_stores.values():
                    for _ in range(5):
                        a=s.start(u);p,z,k=m5_values(a)
                        self.assertTrue(s.submit(u,a["attempt_id"],z,k,p)["accepted"])
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M8"]["access"])
                for s in server.course.m6_stores.values():
                    for _ in range(5):
                        a=s.start(u);p,z,k=m6_values(a)
                        self.assertTrue(s.submit(u,a["attempt_id"],z,k,p)["accepted"])
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M8"]["access"])
                for s in server.course.m7_stores.values():
                    for _ in range(5):
                        a=s.start(u);p,z,k=m7_values(a)
                        self.assertTrue(s.submit(u,a["attempt_id"],z,k,p)["accepted"])
                self.assertEqual("AVAILABLE",req("/api/mm110/status")["modules"]["M8"]["access"])
                req("/api/f53/start",{},403)
                for _ in range(5):
                    a=req("/api/f52/start",{});p,z,k=values(a)
                    self.assertTrue(req("/api/f52/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":z,"reason":k})["accepted"])
                self.assertTrue(req("/api/mm110/status")["modules"]["M8"]["family_ready"]["F53"])
                self.assertEqual("F53",req("/api/f53/start",{})["id"].split("-")[1].upper())
            finally:server.shutdown();t.join(timeout=5)

    def test_f57_mobius_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f57-diverse.sqlite";s=Store(path,"F57")
            old,new="m8-f57-t-1","m8-f57-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"m8-f57-t-2","m8-f57-t-3",new},{i["id"] for i in s.bank if i["stage"]=="T"})
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            a=s.start("u");self.assertEqual("m8-f57-t-3",a["id"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"2,7,0,5|[-17/2,13/2]",k,p)["eligible_evidence"])
            s=Store(path,"F57");a=s.start("u")
            self.assertEqual(new,a["id"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason","source_segments"}&set(a))
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"2,5,1,-3|(-5/2,14)",k,p)["eligible_evidence"])
            self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F57");a=s.start("u")
            self.assertEqual("m8-f57-t-2",a["id"])
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F57_MOBIUS_TRANSFER history and recovery verified",flush=True)

    def test_f54_reciprocal_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f54-diverse.sqlite";s=Store(path,"F54")
            old,new="m8-f54-t-2","m8-f54-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"m8-f54-t-1","m8-f54-t-3",new},{i["id"] for i in s.bank if i["stage"]=="T"})
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            for ident,wrong in (("m8-f54-t-3","[5,6]"),("m8-f54-t-1","[-1,10]")):
                a=s.start("u");self.assertEqual(ident,a["id"])
                p,z,k=values(a)
                self.assertFalse(s.submit("u",a["attempt_id"],wrong,k,p)["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                s=Store(path,"F54")
            a=s.start("u");self.assertEqual(new,a["id"])
            self.assertEqual("reciprocal_domain",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason","source_segments"}&set(a))
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F54_RECIPROCAL_TRANSFER history and recovery verified",flush=True)

    def test_f55_mobius_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f55-diverse.sqlite";s=Store(path,"F55")
            old,new="m8-f55-t-2","m8-f55-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"m8-f55-t-1","m8-f55-t-3",new},{i["id"] for i in s.bank if i["stage"]=="T"})
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            active = s.start("u")
            self.assertEqual("m8-f55-t-3", active["id"])
            p, _, k = values(active)
            before = s.progress("u")
            self.assertEqual({"status": "INVALID_INPUT"}, s.submit("u", active["attempt_id"], "@@@", k, p))
            s = Store(path, "F55")
            self.assertEqual(before, s.progress("u"))
            self.assertEqual(active["attempt_id"], s.start("u")["attempt_id"])
            for ident,wrong in (("m8-f55-t-3","no"),("m8-f55-t-1","si")):
                a=s.start("u");self.assertEqual(ident,a["id"])
                p,z,k=values(a)
                self.assertFalse(s.submit("u",a["attempt_id"],wrong,k,p)["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                s=Store(path,"F55")
            a=s.start("u");self.assertEqual(new,a["id"])
            self.assertEqual("inject_mobius",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason","source_segments"}&set(a))
            p,z,k=values(a)
            self.assertFalse(s.grade(new,z,(s.index[new]["correct_reason"]+1)%3,p)["accepted"])
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F55_MOBIUS_TRANSFER history and recovery verified",flush=True)

    def test_f52_f53_composition_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"composition-diverse.sqlite"
            cases=(("F52","4,0","25,25"),("F53","(3*x-2)^2+5|[1,4]","4*x^2+8*x+2"))
            for family,wrong1,wrong2 in cases:
                prefix="m8-"+family.lower()+"-t-";s=Store(path,family)
                old,new=prefix+"2",prefix+"4"
                self.assertIn(old,s.index)
                self.assertNotIn(old,{i["id"] for i in s.bank})
                p,z=s.index[old]["expected"]
                self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
                for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                for n,wrong in (("3",wrong1),("1",wrong2)):
                    a=s.start("u");self.assertEqual(prefix+n,a["id"])
                    p,z,k=values(a)
                    self.assertFalse(s.submit("u",a["attempt_id"],wrong,k,p)["eligible_evidence"])
                    self.assertEqual("T",s.progress("u")["stage"])
                    s=Store(path,family)
                a=s.start("u");self.assertEqual(new,a["id"])
                self.assertFalse({"expected","stimulus","feedback","correct_reason","source_segments"}&set(a))
                if family=="F53":
                    p,z,k=values(a)
                    self.assertTrue(s.submit("u",a["attempt_id"],z,k,"x^2+3|(5-2*x)^2|R|[-1,1) union (3,5]")["eligible_evidence"])
                else:self.assertTrue(answer(s,"u",a)["eligible_evidence"])
                self.assertEqual("MASTERED",s.progress("u")["mastery"])
                self.assertEqual("A",s.progress("other")["stage"])
                print("MM110_COMPOSITION_TRANSFER "+family+" history and recovery verified",flush=True)

def complete(stores,u):
    for s in stores.values():
        for _ in range(5):
            a=s.start(u)
            assert answer(s,u,a)["accepted"]
