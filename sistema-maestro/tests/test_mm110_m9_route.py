"""M9 route, recovery, exposure, cumulative exams and actual shared HTTP boundary."""
import sys,tempfile,unittest,json,threading
from pathlib import Path
from urllib.request import Request,build_opener,HTTPCookieProcessor
from urllib.error import HTTPError
from http.cookiejar import CookieJar
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m9_assess import POOLS,ALL_INDEX
from mm110_m9_store import Store
from mm110_m9_cumulative import Cumulative
from mm110_course_http import Server
from test_mm110_f01_transfer import PRE,TRANSFER
from test_mm110_m5_oracle import values as m5_values
from test_mm110_m6_route import values as m6_values
from test_mm110_m7_route import values as m7_values
from test_mm110_m8_route import values as m8_values
def values(a):
    i=ALL_INDEX[a["id"]]
    p,z=i["expected"]
    return p,z,a["choices"].index(i["choices"][i["correct_reason"]])
def answer(store,u,a):
    p,z,k=values(a);return store.submit(u,a["attempt_id"],z,k,p)
class M9Routes(unittest.TestCase):
    def test_f60_f65_transfer_must_infer_sign_and_level(self):
        from mm110_m9_assess import assess
        forbidden={
            "m9-f60-t-4":("menor que uno","factor es positivo"),
            "m9-f65-t-5":("su cociente es positivo","ambos niveles sean negativos"),
        }
        for ident,leaks in forbidden.items():
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                preview=" ".join(item["choices"])
                for leak in leaks:
                    self.assertNotIn(leak,preview)
                proof,solution=item["expected"]
                key=item["correct_reason"]
                self.assertTrue(assess(ident,solution,key,proof)["accepted"])
                self.assertFalse(assess(ident,solution,(key+1)%3,proof)["accepted"])
                self.assertFalse(assess(ident,"garbage",key,proof).get("accepted",False))
    def test_f62_transfer_exponent_sign_must_be_inferred(self):
        from mm110_m9_assess import assess
        item=ALL_INDEX["m9-f62-t-4"]
        self.assertEqual(0,item["correct_reason"])
        preview=" ".join(item["choices"])
        self.assertNotIn("exponente es negativo",preview)
        self.assertNotIn("ln(7/2)/ln(3/4)",preview)
        self.assertIn("negativo",item["feedback"])
        procedure,solution=item["expected"]
        self.assertTrue(assess(item["id"],solution,0,procedure)["eligible_evidence"])
        self.assertFalse(assess(item["id"],"3",0,procedure)["accepted"])
        self.assertFalse(assess(item["id"],solution,1,procedure)["accepted"])
    def test_p1412_contextual_transfer_recovery(self):
        cases=[
            ("F60","m9-f60-t-3","m9-f60-t-1","geometrica|102"),
            ("F61","m9-f61-t-5","m9-f61-t-3","3,12,-9"),
            ("F62","m9-f62-t-3","m9-f62-t-4","3"),
            ("F63","m9-f63-t-5","m9-f63-t-3","4,9,-1,6,7"),
            ("F64","m9-f64-t-3","m9-f64-t-4","(-inf,26) union (30,inf)"),
            ("F65","m9-f65-t-3","m9-f65-t-5","1"),
            ("F66","m9-f66-t-5","m9-f66-t-7","7,14"),
            ("F67","m9-f67-t-3","m9-f67-t-1","2544"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"context.sqlite"
            for f,ident,fallback,wrong in cases:
                with self.subTest(family=f):
                    s=Store(db,f)
                    for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                    a=s.start("u");self.assertEqual(ident,a["id"])
                    self.assertFalse({"expected","stimulus","feedback","correct_reason","exp_log_spec"}&set(a))
                    p,z,k=values(a)
                    bad=s.submit("u",a["attempt_id"],wrong,k,p)
                    self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                    self.assertEqual("T",s.progress("u")["stage"])
                    s=Store(db,f);a=s.start("u");self.assertEqual(fallback,a["id"])
                    if f=="F66":
                        for choice in a["choices"]:
                            for key in ("x>36","92/3","(x−32)/(x−36)","mayor que 1","no puede ser −1"):
                                self.assertNotIn(key,choice)
                        proof="(36,inf)|3/4*x-23|92/3"
                        self.assertFalse(s.grade(a["id"],"vacio",1,proof)["eligible_evidence"])
                        self.assertFalse(s.grade(a["id"],"92/3",0,proof)["eligible_evidence"])
                    good=answer(s,"u",a);self.assertTrue(good["accepted"]);self.assertTrue(good["eligible_evidence"])
                    self.assertEqual("MASTERED",s.progress("u")["mastery"])
                    self.assertEqual("COMPLETE",s.progress("u")["status"])
                    self.assertEqual("A",s.progress("other")["stage"])
    def test_f65_f66_transfer_requires_classification_and_candidate_count(self):
        from mm110_m9_assess import assess
        constant = ALL_INDEX["m9-f65-t-2"]
        self.assertNotIn("Modelo constante", constant["expression"])
        self.assertTrue(assess(constant["id"], "R", 0, "5")["accepted"])
        self.assertFalse(assess(constant["id"], "vacio", 0, "5")["accepted"])
        self.assertFalse(assess(constant["id"], "R", 1, "5")["accepted"])
        logarithm = ALL_INDEX["m9-f66-t-7"]
        self.assertNotIn("tiene una raíz", logarithm["expression"])
        proof = "(36,inf)|3/4*x-23|92/3"
        self.assertTrue(assess(logarithm["id"], "vacio", 0, proof)["accepted"])
        self.assertFalse(assess(logarithm["id"], "92/3", 0, proof)["accepted"])
        self.assertFalse(assess(logarithm["id"], "vacio", 1, proof)["accepted"])

    def test_p152_diverse_recovery_after_three_prior_transfers(self):
        cases=[
            ("F65","m9-f65-t-4",["m9-f65-t-3","m9-f65-t-5","m9-f65-t-2"],["1","2.000","vacio"]),
            ("F66","m9-f66-t-6",["m9-f66-t-5","m9-f66-t-7","m9-f66-t-4"],["7,14","92/3","20"]),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"diversity.sqlite"
            for f,ident,prior,wrong_answers in cases:
                with self.subTest(family=f):
                    s=Store(db,f)
                    for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                    if f=="F66":
                        historical="m9-f66-t-3"
                        self.assertIn(historical,s.index)
                        self.assertNotIn(historical,{i["id"] for i in s.bank})
                        self.assertTrue(s.grade(historical,"9",0,"(-inf,17)|9-x|9")["accepted"])
                    for old,wrong in zip(prior,wrong_answers):
                        a=s.start("u");self.assertEqual(old,a["id"])
                        if old=="m9-f65-t-2":
                            self.assertNotIn("Modelo constante",a["expression"])
                        if old=="m9-f66-t-7":
                            self.assertNotIn("tiene una raíz",a["expression"])
                        p,z,k=values(a)
                        if old=="m9-f65-t-5":
                            before=s.progress("u")
                            self.assertEqual({"status":"INVALID_INPUT"},s.submit("u",a["attempt_id"],"2",k,p))
                            self.assertEqual(before,s.progress("u"))
                            self.assertEqual(a,s.start("u"))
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
            a=stores["F60"].start("u","exam")
            self.assertEqual({"status":"RECORDED"},answer(stores["F60"],"u",a))
            self.assertTrue(stores["F60"].finish_exam("u",a["attempt_id"])["accepted"])
            used={a["id"]}
            self.assertEqual(2,c.status("u")["balanced_remaining"])
            for _ in range(2):
                e=c.start("u");key=e["exam_id"];families=set()
                self.assertEqual(e,Cumulative({f:Store(db,f) for f in POOLS}).active("u"))
                with self.assertRaises(ValueError):c.finish("u",key)
                with self.assertRaises(ValueError):stores["F60"].start("u","exam")
                with patch("mm110_m9_cumulative.assess",side_effect=AssertionError("early grade")):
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
    def test_curve_construction_coverage_is_not_mastery(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"curve.sqlite"
            for f,skill,op in (("F61","construccion_exponencial","construct_exp"),("F63","construccion_logaritmica","construct_log")):
                s=Store(db,f)
                for _ in range(5):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                before=s.progress("u")
                a=s.start("u","coverage",skill=skill)
                self.assertEqual(op,a["operation"])
                self.assertFalse({"expected","stimulus","feedback","correct_reason","exp_log_spec"}&set(a))
                p,z,k=values(a)
                wrong="2,-3,4" if f=="F61" else "2,3,-1,3,5"
                bad=s.submit("u",a["attempt_id"],wrong,k,p)
                self.assertFalse(bad["accepted"]);self.assertFalse(bad["coverage_evidence"])
                a=Store(db,f).start("u","coverage",skill=skill)
                self.assertTrue(a["id"].endswith("-2"))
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
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M9"]["access"])
                req("/api/f60/start",{},403);req("/api/m9-exam/start",{},403)
                a=req("/api/f60/tutor-start",{"stage":"A"})
                self.assertEqual("/m9-f60",req("/api/mm110/status")["resume"])
                req("/api/f61/progress",status=403);req("/api/f29/progress",status=403)
                p,z,k=values(a)
                self.assertFalse(req("/api/f60/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":z,"reason":k})["eligible_evidence"])
                # M0 authentic HTTP evidence followed by real M5, M6 and M7 store evidence.
                for item,ans,k in PRE+[TRANSFER[0][:3]]:
                    a=req("/api/f01/guided/start",{"item_id":item})
                    self.assertTrue(req("/api/f01/submit",{"attempt_id":a["attempt_id"],"answer":ans,"reason_choice":k})["accepted"])
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M9"]["access"])
                token=next(c.value for c in jar if c.name=="mm110")
                u=server.course.m2.learner_for_token(token)
                for s in server.course.m5_stores.values():
                    for _ in range(5):
                        a=s.start(u);p,z,k=m5_values(a)
                        self.assertTrue(s.submit(u,a["attempt_id"],z,k,p)["accepted"])
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M9"]["access"])
                for s in server.course.m6_stores.values():
                    for _ in range(5):
                        a=s.start(u);p,z,k=m6_values(a)
                        self.assertTrue(s.submit(u,a["attempt_id"],z,k,p)["accepted"])
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M9"]["access"])
                for s in server.course.m7_stores.values():
                    for _ in range(5):
                        a=s.start(u);p,z,k=m7_values(a)
                        self.assertTrue(s.submit(u,a["attempt_id"],z,k,p)["accepted"])
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M9"]["access"])
                for s in server.course.m8_stores.values():
                    for _ in range(5):
                        a=s.start(u);p,z,k=m8_values(a)
                        self.assertTrue(s.submit(u,a["attempt_id"],z,k,p)["accepted"])
                self.assertEqual("AVAILABLE",req("/api/mm110/status")["modules"]["M9"]["access"])
                req("/api/f61/start",{},403)
                for _ in range(5):
                    a=req("/api/f60/start",{});p,z,k=values(a)
                    self.assertTrue(req("/api/f60/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":z,"reason":k})["accepted"])
                self.assertTrue(req("/api/mm110/status")["modules"]["M9"]["family_ready"]["F61"])
                self.assertEqual("F61",req("/api/f61/start",{})["id"].split("-")[1].upper())
            finally:server.shutdown();t.join(timeout=5)

    def test_f62_f64_log_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"log-diverse.sqlite"
            cases=(("F62","3","49/4|9/16","2/7|4/3"),("F64","(-inf,26) union (30,inf)","-3:x-29;1:37-x;2:x-31","(31,37)"))
            for family,wrong,alt_step,alt_z in cases:
                prefix="m9-"+family.lower()+"-t-";s=Store(path,family)
                old,new=prefix+"1",prefix+"4"
                self.assertIn(old,s.index)
                self.assertNotIn(old,{i["id"] for i in s.bank})
                self.assertEqual({prefix+n for n in ("2","3","4")},{i["id"] for i in s.bank if i["stage"]=="T"})
                p,z=s.index[old]["expected"]
                self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
                for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                a=s.start("u");self.assertEqual(prefix+"3",a["id"])
                p,z,k=values(a)
                self.assertFalse(s.submit("u",a["attempt_id"],wrong,k,p)["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                s=Store(path,family);a=s.start("u");self.assertEqual(new,a["id"])
                self.assertFalse({"expected","stimulus","feedback","correct_reason","exp_log_spec"}&set(a))
                p,z,k=values(a)
                self.assertFalse(s.grade(new,z,(s.index[new]["correct_reason"]+1)%3,p)["accepted"])
                self.assertTrue(s.submit("u",a["attempt_id"],alt_z,k,alt_step)["eligible_evidence"])
                self.assertEqual("MASTERED",s.progress("u")["mastery"])
                self.assertEqual("A",s.progress("other")["stage"])
                print("MM110_LOG_DIVERSITY_TRANSFER "+family+" history and recovery verified",flush=True)

    def test_f64_change_base_flexible_exact_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"change-base.sqlite"
            s=Store(db,"F64")
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            for ident,wrong in (("3","(-inf,26) union (30,inf)"),("4","(31,37]")):
                a=s.start("u");self.assertEqual("m9-f64-t-"+ident,a["id"])
                p,z,k=values(a)
                r=s.submit("u",a["attempt_id"],wrong,k,p)
                self.assertFalse(r["accepted"]);self.assertFalse(r["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
            s=Store(db,"F64");a=s.start("u")
            self.assertEqual("m9-f64-t-2",a["id"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            p,z,k=values(a)
            self.assertFalse(s.grade(a["id"],z,s.index[a["id"]]["correct_reason"],"2/6|18/2|2")["accepted"])
            r=s.submit("u",a["attempt_id"],"-2/4",k,"2/6|18/2|6/2")
            self.assertTrue(r["accepted"]);self.assertTrue(r["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F64_EQUIVALENT_BASE_TRANSFER",flush=True)

    def test_f65_f67_numeric_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"numeric-diverse.sqlite"
            for family,retired,new,prior,wrong in (
                ("F60","2","4",("3","1"),("geometrica|102","aritmetica|4")),
                ("F65","1","5",("3",),("1",)),
                ("F67","2","4",("3","1"),("2544","0"))):
                prefix="m9-"+family.lower()+"-t-";s=Store(path,family)
                old=prefix+retired
                self.assertIn(old,s.index)
                self.assertNotIn(old,{i["id"] for i in s.bank})
                p,z=s.index[old]["expected"]
                self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
                for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                for n,bad in zip(prior,wrong):
                    a=s.start("u");self.assertEqual(prefix+n,a["id"])
                    p,z,k=values(a)
                    self.assertFalse(s.submit("u",a["attempt_id"],bad,k,p)["eligible_evidence"])
                    self.assertEqual("T",s.progress("u")["stage"])
                    s=Store(path,family)
                a=s.start("u");self.assertEqual(prefix+new,a["id"])
                self.assertFalse({"expected","stimulus","feedback","correct_reason","exp_log_spec"}&set(a))
                p,z,k=values(a)
                self.assertTrue(s.submit("u",a["attempt_id"],z.replace(".",","),k,p)["eligible_evidence"])
                self.assertEqual("MASTERED",s.progress("u")["mastery"])
                self.assertEqual("A",s.progress("other")["stage"])
                print("MM110_NUMERIC_TRANSFER "+family+" history and recovery verified",flush=True)

def complete(stores,u):
    for s in stores.values():
        for _ in range(5):
            a=s.start(u)
            assert answer(s,u,a)["accepted"]

class NumericCoverage(unittest.TestCase):
    def test_numeric_supplemental_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"numeric.sqlite"
            for f in ("F61","F62","F64","F65","F67"):
                s=Store(db,f)
                for _ in range(5):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                before=s.progress("u")
                a=s.start("u","coverage",skill="aproximacion-controlada")
                self.assertIn(a["operation"],("exp_rounded","log_rounded","recover_rounded","exp_level_rounded"))
                self.assertFalse({"expected","stimulus","correct_reason"}&set(a))
                self.assertEqual(a,Store(db,f).start("u","coverage",skill="aproximacion-controlada"))
                v=answer(s,"u",a);self.assertTrue(v["accepted"]);self.assertTrue(v["coverage_evidence"]);self.assertFalse(v["eligible_evidence"])
                after=s.progress("u");self.assertIn("aproximacion-controlada",after["coverage"]["observed"])
                for k in ("mastery","completed","exam_available"):self.assertEqual(before[k],after[k])
