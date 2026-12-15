"""M7 route, recovery, exposure, cumulative exams and actual shared HTTP boundary."""
import sys,tempfile,unittest,json,threading
from pathlib import Path
from urllib.request import Request,build_opener,HTTPCookieProcessor
from urllib.error import HTTPError
from http.cookiejar import CookieJar
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m7_assess import POOLS,ALL_INDEX
from mm110_m7_store import Store
from mm110_m7_cumulative import Cumulative
from mm110_course_http import Server
from test_mm110_f01_transfer import PRE,TRANSFER
from test_mm110_m5_oracle import values as m5_values
from test_mm110_m6_route import values as m6_values
def values(a):
    i=ALL_INDEX[a["id"]]
    p,z=i["expected"]
    return p,z,a["choices"].index(i["choices"][i["correct_reason"]])
def answer(store,u,a):
    p,z,k=values(a);return store.submit(u,a["attempt_id"],z,k,p)

def enter_original_f44_transfer_recovery(store,u):
    """Reach the preserved graphical transfer after a real rejected T6."""
    a=store.start(u)
    assert a["id"]=="m7-f44-t-6",a
    p,_,k=values(a)
    result=store.submit(u,a["attempt_id"],"[7,25]",k,p)
    assert result["status"]=="ASSESSED" and not result["accepted"] and not result["eligible_evidence"],result
    assert store.progress(u)["stage"]=="T"

class M7Routes(unittest.TestCase):
    def test_transfer_polynomial_degree_and_cost_optimum_not_given(self):
        from mm110_m7_assess import assess
        forbidden={
            "m7-f45-t-4":("queda una constante no nula","grado es cero"),
            "m7-f51-t-2":("costo medio decrece","el costo medio decrece"),
            "m7-f51-t-3":("costo medio decrece","el costo medio decrece"),
        }
        for ident,leaks in forbidden.items():
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                self.assertEqual("T",item["stage"])
                preview=" ".join(item["choices"])
                for leaked in leaks:
                    self.assertNotIn(leaked,preview)
                proof,answer=item["expected"]
                key=item["correct_reason"]
                self.assertTrue(assess(ident,answer,key,proof)["accepted"])
                self.assertFalse(assess(ident,answer,(key+1)%3,proof)["accepted"])
                self.assertFalse(assess(ident,"garbage",key,proof).get("accepted",False))
    def test_degree_and_asymptote_transfer_prompts_do_not_presuppose_results(self):
        from mm110_m7_assess import assess
        for ident,leak,proof,solution in (
            ("m7-f45-t-4","0 o indefinido","0","-13/4"),
            ("m7-f49-t-3","la verdadera asíntota recta","3*x-13|50","3*x-13|-3:-+"),
        ):
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                self.assertNotIn(leak,item["expression"]+" "+item["prompt"])
                self.assertTrue(assess(ident,solution,0,proof)["accepted"])
                self.assertFalse(assess(ident,solution,1,proof)["accepted"])
                self.assertFalse(assess(ident,"garbage",0,proof).get("accepted",False))

    def test_p1410_contextual_transfer_recovery(self):
        cases=[
            ("F44","m7-f44-t-5","m7-f44-t-3","3,2,16"),
            ("F45","m7-f45-t-3","m7-f45-t-4","++|1"),
            ("F46","m7-f46-t-3","m7-f46-t-4","0,3/2"),
            ("F47","m7-f47-t-6","m7-f47-t-4","2,-3,2,5,1"),
            ("F48","m7-f48-t-3","m7-f48-t-4","7,1|-2|-5|-35/4"),
            ("F49","m7-f49-t-3","m7-f49-t-1","3*x-13|-3:+-"),
            ("F50","m7-f50-t-6","m7-f50-t-4","2,-4,3,2"),
            ("F51","m7-f51-t-3","m7-f51-t-1","12,12"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"context.sqlite"
            for f,ident,fallback,wrong in cases:
                with self.subTest(family=f):
                    s=Store(db,f)
                    for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                    if f=="F44":enter_original_f44_transfer_recovery(s,"u")
                    a=s.start("u");self.assertEqual(ident,a["id"])
                    self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
                    p,z,k=values(a)
                    bad=s.submit("u",a["attempt_id"],wrong,k,p)
                    self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                    self.assertEqual("T",s.progress("u")["stage"])
                    s=Store(db,f);a=s.start("u");self.assertEqual(fallback,a["id"])
                    good=answer(s,"u",a);self.assertTrue(good["accepted"]);self.assertTrue(good["eligible_evidence"])
                    self.assertEqual("MASTERED",s.progress("u")["mastery"])
                    self.assertEqual("COMPLETE",s.progress("u")["status"])
                    self.assertEqual("A",s.progress("other")["stage"])
    def test_retired_exam_keeps_history_but_never_issues(self):
        old,new="m7-f45-e-3","m7-f45-e-4"
        from mm110_m7_assess import assess
        with tempfile.TemporaryDirectory() as tmp:
            stores={f:Store(Path(tmp)/"local.sqlite",f) for f in POOLS}
            s=stores["F45"];c=Cumulative(stores)
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertIn(new,{i["id"] for i in s.bank})
            self.assertEqual(3,len(c._fresh("F45",{"attempts":{}})))
            self.assertNotIn(old,{i["id"] for i in c._fresh("F45",{"attempts":{}})})
            self.assertTrue(assess(old,"0",0,"indefinido")["accepted"])
            self.assertTrue(assess(new,"-5",0,"0")["accepted"])
            self.assertFalse(assess(new,"0",0,"indefinido")["accepted"])
            # Historical unfinished attempt remains readable and finishable.
            s._run("historical",lambda state:state["attempts"].update({"old":{"item":old,"mode":"exam","order":[0,1,2]}}))
            self.assertEqual(old,s.active("historical")["id"])
            self.assertEqual({"status":"RECORDED"},s.submit("historical","old","0",0,"indefinido"))
            self.assertTrue(s.finish_exam("historical","old")["accepted"])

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
            a=stores["F44"].start("u","exam")
            self.assertEqual({"status":"RECORDED"},answer(stores["F44"],"u",a))
            self.assertTrue(stores["F44"].finish_exam("u",a["attempt_id"])["accepted"])
            used={a["id"]}
            self.assertEqual(2,c.status("u")["balanced_remaining"])
            for _ in range(2):
                e=c.start("u");key=e["exam_id"];families=set()
                self.assertEqual(e,Cumulative({f:Store(db,f) for f in POOLS}).active("u"))
                with self.assertRaises(ValueError):c.finish("u",key)
                with self.assertRaises(ValueError):stores["F44"].start("u","exam")
                with patch("mm110_m7_cumulative.assess",side_effect=AssertionError("early grade")):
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
    def test_poly_rational_construction_coverage_no_exam_or_mastery(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"polycurve.sqlite"
            for f,skill,op,wrong in (("F47","construccion_polinomica","construct_poly","2,-2,1,3,2"),("F50","construccion_racional","construct_rational","3,4,-1,2")):
                s=Store(db,f)
                for _ in range(5):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                before=s.progress("u");a=s.start("u","coverage",skill=skill)
                self.assertEqual(op,a["operation"])
                self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
                p,z,k=values(a)
                bad=s.submit("u",a["attempt_id"],wrong,k,p)
                self.assertFalse(bad["accepted"]);self.assertFalse(bad["coverage_evidence"])
                a=Store(db,f).start("u","coverage",skill=skill)
                ok=answer(s,"u",a);self.assertTrue(ok["coverage_evidence"]);self.assertFalse(ok["eligible_evidence"])
                after=s.progress("u");self.assertIn(skill,after["coverage"]["observed"])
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
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M7"]["access"])
                req("/api/f44/start",{},403);req("/api/m7-exam/start",{},403)
                a=req("/api/f44/tutor-start",{"stage":"A"})
                self.assertEqual("/m7-f44",req("/api/mm110/status")["resume"])
                req("/api/f45/progress",status=403);req("/api/f29/progress",status=403)
                p,z,k=values(a)
                self.assertFalse(req("/api/f44/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":z,"reason":k})["eligible_evidence"])
                # M0 authentic HTTP evidence followed by real M5 and M6 store evidence.
                for item,ans,k in PRE+[TRANSFER[0][:3]]:
                    a=req("/api/f01/guided/start",{"item_id":item})
                    self.assertTrue(req("/api/f01/submit",{"attempt_id":a["attempt_id"],"answer":ans,"reason_choice":k})["accepted"])
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M7"]["access"])
                token=next(c.value for c in jar if c.name=="mm110")
                u=server.course.m2.learner_for_token(token)
                for s in server.course.m5_stores.values():
                    for _ in range(5):
                        a=s.start(u);p,z,k=m5_values(a)
                        self.assertTrue(s.submit(u,a["attempt_id"],z,k,p)["accepted"])
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M7"]["access"])
                for s in server.course.m6_stores.values():
                    for _ in range(5):
                        a=s.start(u);p,z,k=m6_values(a)
                        self.assertTrue(s.submit(u,a["attempt_id"],z,k,p)["accepted"])
                self.assertEqual("AVAILABLE",req("/api/mm110/status")["modules"]["M7"]["access"])
                req("/api/f45/start",{},403)
                for _ in range(5):
                    a=req("/api/f44/start",{});p,z,k=values(a)
                    self.assertTrue(req("/api/f44/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":z,"reason":k})["accepted"])
                self.assertTrue(req("/api/mm110/status")["modules"]["M7"]["family_ready"]["F45"])
                self.assertEqual("F45",req("/api/f45/start",{})["id"].split("-")[1].upper())
            finally:server.shutdown();t.join(timeout=5)

    def test_f46_residue_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f46-diverse.sqlite";s=Store(path,"F46")
            old,new="m7-f46-t-1","m7-f46-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"candidates","residue","multiplicity"},
                             {i["operation"] for i in s.bank if i["stage"]=="T"})
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            a=s.start("u");self.assertEqual("m7-f46-t-3",a["id"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"0,3/2",k,p)["eligible_evidence"])
            s=Store(path,"F46");a=s.start("u")
            self.assertEqual(new,a["id"])
            self.assertEqual("residue",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"si",k,p)["eligible_evidence"])
            self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F46");a=s.start("u")
            self.assertEqual("m7-f46-t-2",a["id"])
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F46_DIVERSE_TRANSFER 3 active, 3 operations, history preserved, recovery verified",flush=True)

    def test_f45_constant_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f45-diverse.sqlite";s=Store(path,"F45")
            old,new="m7-f45-t-1","m7-f45-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual(["constant","end","end"],sorted(i["operation"] for i in s.bank if i["stage"]=="T"))
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            a=s.start("u");self.assertEqual("m7-f45-t-3",a["id"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"++|1",k,p)["eligible_evidence"])
            s=Store(path,"F45");a=s.start("u")
            self.assertEqual(new,a["id"])
            self.assertEqual("constant",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
            self.assertEqual(ALL_INDEX[new]["prompt"],a["prompt"])
            self.assertNotIn("0 o indefinido",a["prompt"])
            self.assertIn("entero no negativo o indefinido",a["prompt"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"0",k,"indefinido")["eligible_evidence"])
            self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F45");a=s.start("u")
            self.assertEqual("m7-f45-t-2",a["id"])
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F45_DIVERSE_TRANSFER constant cancellation, history and recovery verified",flush=True)

    def test_f51_disconnected_area_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f51-diverse.sqlite";s=Store(path,"F51")
            old,new="m7-f51-t-2","m7-f51-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual(["area","area","cost"],sorted(i["operation"] for i in s.bank if i["stage"]=="T"))
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            for ident,wrong in (("m7-f51-t-3","12,12"),("m7-f51-t-1","7,49")):
                a=s.start("u");self.assertEqual(ident,a["id"])
                p,z,k=values(a)
                self.assertFalse(s.submit("u",a["attempt_id"],wrong,k,p)["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                s=Store(path,"F51")
            a=s.start("u");self.assertEqual(new,a["id"])
            self.assertEqual("area",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F51_DIVERSE_TRANSFER disconnected domain, history and recovery verified",flush=True)

    def test_f48_two_holes_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f48-diverse.sqlite";s=Store(path,"F48")
            old,new="m7-f48-t-1","m7-f48-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"m7-f48-t-3","m7-f48-t-4","m7-f48-t-2"},{i["id"] for i in s.bank if i["stage"]=="T"})
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            a=s.start("u");self.assertEqual("m7-f48-t-3",a["id"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"7,1|-2|-5|-35/4",k,p)["eligible_evidence"])
            s=Store(path,"F48");a=s.start("u")
            self.assertEqual(new,a["id"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"0,-18;4,-50/7|-3|-6,9|-18",k,p)["eligible_evidence"])
            self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F48");a=s.start("u")
            self.assertEqual("m7-f48-t-2",a["id"])
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F48_TWO_HOLES_TRANSFER history and recovery verified",flush=True)

    def test_f49_mixed_poles_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f49-diverse.sqlite";s=Store(path,"F49")
            old,new="m7-f49-t-2","m7-f49-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"m7-f49-t-3","m7-f49-t-1",new},{i["id"] for i in s.bank if i["stage"]=="T"})
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            for ident,wrong in (("m7-f49-t-3","3*x-13|-3:+-"),("m7-f49-t-1","x^2+x+1|1:-+")):
                a=s.start("u");self.assertEqual(ident,a["id"])
                if ident=="m7-f49-t-3":
                    self.assertEqual(ALL_INDEX[ident]["expression"],a["expression"])
                    self.assertIn("si existe una asíntota recta",a["expression"])
                    self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
                p,z,k=values(a)
                self.assertFalse(s.submit("u",a["attempt_id"],wrong,k,p)["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                s=Store(path,"F49")
            a=s.start("u");self.assertEqual(new,a["id"])
            self.assertEqual("asymptote",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F49_MIXED_POLES_TRANSFER history and recovery verified",flush=True)

    def test_f50_crossing_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f50-diverse.sqlite";s=Store(path,"F50")
            old,new="m7-f50-t-5","m7-f50-t-7"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual(["construct_rational","construct_rational","crossing"],sorted(i["operation"] for i in s.bank if i["stage"]=="T"))
            for ident in ("m7-f50-t-2","m7-f50-t-3",old):
                p,z=s.index[ident]["expected"]
                self.assertTrue(s.grade(ident,z,s.index[ident]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            for ident,wrong in (("m7-f50-t-6","2,-4,3,2"),("m7-f50-t-4","2,-3,1,5")):
                a=s.start("u");self.assertEqual(ident,a["id"])
                p,z,k=values(a)
                self.assertFalse(s.submit("u",a["attempt_id"],wrong,k,p)["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                s=Store(path,"F50")
            a=s.start("u");self.assertEqual(new,a["id"])
            self.assertEqual("crossing",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            self.assertEqual({"-3","1","4","8"},set(a["graph_spec"]["excluded"]))
            # The excluded root of the ORIGINAL remainder need not be a
            # root of the reduced remainder. Evaluate the reduced quotient.
            from fractions import Fraction as Q
            x=Q(8)
            height=(x+2)*(x-2)*(x-3)/((x+3)*(x-1)*(x-4))
            self.assertEqual(Q(75,77),height)
            self.assertNotEqual(Q(1),height)
            self.assertEqual([["8",str(height)]],a["graph_spec"]["open_points"])
            _, _, reason = values(a)
            before = s.progress("u")
            self.assertEqual({"status": "INVALID_INPUT"}, s.submit(
                "u", a["attempt_id"], "@@@", reason, "0|-x^3+15*x^2-56*x",
            ))
            s = Store(path, "F50")
            self.assertEqual(before, s.progress("u"))
            self.assertEqual(a, s.start("u"))
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F50_CROSSING_TRANSFER history and recovery verified",flush=True)

def complete(stores,u):
    for s in stores.values():
        for _ in range(5):
            a=s.start(u)
            assert answer(s,u,a)["accepted"]
