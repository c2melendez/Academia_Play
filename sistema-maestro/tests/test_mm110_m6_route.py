"""M6 route, recovery, exposure, cumulative exams and actual shared HTTP boundary."""
import sys,tempfile,unittest,json,threading
from pathlib import Path
from urllib.request import Request,build_opener,HTTPCookieProcessor
from urllib.error import HTTPError
from http.cookiejar import CookieJar
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m6_assess import POOLS,ALL_INDEX
from mm110_m6_store import Store
from mm110_m6_cumulative import Cumulative
from mm110_course_http import Server
from test_mm110_f01_transfer import PRE,TRANSFER
from test_mm110_m5_oracle import values as m5_values
def values(a):
    i=ALL_INDEX[a["id"]]
    p,z=i["expected"]
    return p,z,a["choices"].index(i["choices"][i["correct_reason"]])
def answer(store,u,a):
    p,z,k=values(a);return store.submit(u,a["attempt_id"],z,k,p)
class M6Routes(unittest.TestCase):
    def test_revised_transfer_options_leave_the_calculation_to_the_learner(self):
        cases = {
            "m6-f37-t-3": ("5 L", "todos los instantes"),
            "m6-f38-t-3": ("5/2",),
            "m6-f39-t-3": ("un solo valor", "no se alcanza"),
            "m6-f39-t-4": ("segmento inclinado", "punto aislado"),
            "m6-f40-t-2": ("satisface ambas",),
            "m6-f40-t-4": ("tramo horizontal",),
            "m6-f42-t-5": ("3−u", "1−2v", "u+3"),
        }
        for ident, reveals in cases.items():
            with self.subTest(item=ident):
                item = ALL_INDEX[ident]
                self.assertEqual("T", item["stage"])
                self.assertFalse(item.get("retired_from_new_attempts", False))
                for reveal in reveals:
                    self.assertNotIn(reveal, " ".join(item["choices"]))

    def test_local_extremum_transfer_does_not_assume_classification(self):
        from mm110_m6_assess import assess
        ident="m6-f40-t-2"
        item=ALL_INDEX[ident]
        self.assertNotIn("Extremo local no estricto en x=3",item["expression"])
        self.assertIn("Clasifica x=3",item["expression"])
        self.assertTrue(assess(ident,"ambos",0,"10")["accepted"])
        self.assertFalse(assess(ident,"ninguno",0,"10")["accepted"])
        self.assertFalse(assess(ident,"ambos",1,"10")["accepted"])

    def test_transfer_preimages_and_zeros_not_gifted_before_answer(self):
        from mm110_m6_assess import assess
        forbidden={
            "m6-f37-t-3":("todos los instantes de la meseta","Además del instante"),
            "m6-f39-t-4":("además del cruce","punto aislado; el corte vertical"),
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
    def test_f42_graph_transfer_withholds_the_affine_map(self):
        from mm110_m6_assess import assess
        cases = (
            ("m6-f42-t-3", "[0,1] union (2,3]",
             "0,5,1,5,closed,closed;2,-5,3,-9,open,closed",
             "0,5,1,5,closed,closed;2,-5,3,-9,closed,closed"),
            ("m6-f42-t-4", "[-2,0) union [1,1]",
             "-2,2,0,6,closed,open;1,3,1,3,closed,closed",
             "-2,2,0,6,closed,closed;1,3,1,3,closed,closed"),
        )
        for ident,domain,segments,wrong in cases:
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                self.assertEqual("T",item["stage"])
                self.assertFalse(item.get("retired_from_new_attempts",False))
                self.assertEqual([domain,segments],item["expected"])
                self.assertNotIn("u/b+h", " ".join(item["choices"]))
                self.assertNotIn("a·v+k", " ".join(item["choices"]))
                self.assertIn("u/b+h",item["feedback"])
                self.assertTrue(assess(ident,segments,0,domain)["accepted"])
                self.assertFalse(assess(ident,segments,1,domain)["accepted"])
                self.assertFalse(assess(ident,wrong,0,domain)["accepted"])
        for ident in ("m6-f42-a-1","m6-f42-c2-graph-1"):
            self.assertIn("u/b+h", " ".join(ALL_INDEX[ident]["choices"]))

    def test_f41_transfer_parity_and_range_not_solved_in_choices(self):
        from mm110_m6_assess import assess
        item=ALL_INDEX["m6-f41-t-3"]
        self.assertEqual(0,item["correct_reason"])
        correct=item["choices"][item["correct_reason"]]
        self.assertNotIn("9",correct)
        self.assertNotIn("36",correct)
        self.assertNotIn("f(−x)=f(x)",correct)
        self.assertIn("(9,36]",item["feedback"])
        p,z=item["expected"]
        self.assertTrue(assess(item["id"],z,0,p)["accepted"])
        self.assertFalse(assess(item["id"],z,1,p)["accepted"])
    def test_f41_reads_range_and_parity_before_grading_the_claimed_domain(self):
        from mm110_m6_assess import assess
        ident = "m6-f41-t-3"
        for malformed, output in (("[-6,6];@@@", "par"), ("[-6,6];(9,36]", "@@@")):
            with self.subTest(proof=malformed, parity=output):
                self.assertEqual({"status": "INVALID_INPUT"}, assess(ident, output, 0, malformed))
        incorrect = assess(ident, "ninguna", 0, "[-6,6];[0,36]")
        self.assertEqual("ASSESSED", incorrect["status"])
        self.assertFalse(incorrect["accepted"])
        with tempfile.TemporaryDirectory() as tmp:
            database = Path(tmp) / "f41.sqlite"
            store = Store(database, "F41")
            for _ in range(4):
                self.assertTrue(answer(store, "learner", store.start("learner"))["accepted"])
            attempt = store.start("learner")
            self.assertEqual(ident, attempt["id"])
            before = store.progress("learner")
            _, _, reason = values(attempt)
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "learner", attempt["attempt_id"], "par", reason, "[-6,6];@@@",
            ))
            reopened = Store(database, "F41")
            self.assertEqual(before, reopened.progress("learner"))
            self.assertEqual(attempt, reopened.start("learner"))
            self.assertTrue(answer(reopened, "learner", attempt)["eligible_evidence"])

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
            a=stores["F36"].start("u","exam")
            self.assertEqual({"status":"RECORDED"},answer(stores["F36"],"u",a))
            self.assertTrue(stores["F36"].finish_exam("u",a["attempt_id"])["accepted"])
            used={a["id"]}
            self.assertEqual(2,c.status("u")["balanced_remaining"])
            for _ in range(2):
                e=c.start("u");key=e["exam_id"];families=set()
                self.assertEqual(e,Cumulative({f:Store(db,f) for f in POOLS}).active("u"))
                with self.assertRaises(ValueError):c.finish("u",key)
                with self.assertRaises(ValueError):stores["F36"].start("u","exam")
                with patch("mm110_m6_cumulative.assess",side_effect=AssertionError("early grade")):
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
    def test_graph_coverage_rejects_wrong_shape_and_never_grants_mastery(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"graph.sqlite"
            s=Store(db,"F43")
            for _ in range(5):
                a=s.start("u")
                self.assertFalse(ALL_INDEX[a["id"]].get("coverage_only",False))
                self.assertTrue(answer(s,"u",a)["accepted"])
            before=s.progress("u")
            self.assertIn("construccion_grafica",before["coverage"]["missing"])
            while True:
                a=s.start("u","coverage")
                if a["operation"]=="construct_piecewise":break
                self.assertTrue(answer(s,"u",a)["coverage_evidence"])
            self.assertEqual("m6-f43-c2-graph-1",a["id"])
            p,z,k=values(a)
            wrong="-2,3,1,0,closed,open;1,-1,4,-1,closed,closed"
            result=s.submit("u",a["attempt_id"],wrong,k,p)
            self.assertFalse(result["accepted"])
            self.assertFalse(result["coverage_evidence"])
            self.assertIn("construccion_grafica",s.progress("u")["coverage"]["missing"])
            a=Store(db,"F43").start("u","coverage")
            self.assertEqual("m6-f43-c2-graph-2",a["id"])
            result=answer(s,"u",a)
            self.assertTrue(result["coverage_evidence"])
            self.assertFalse(result["eligible_evidence"])
            after=Store(db,"F43").progress("u")
            self.assertIn("construccion_grafica",after["coverage"]["observed"])
            self.assertEqual(before["mastery"],after["mastery"])
            self.assertEqual(before["completed"],after["completed"])
            self.assertEqual(before["exam_available"],after["exam_available"])
            self.assertNotIn("construccion_grafica",s.progress("other")["coverage"]["observed"])

    def test_transform_graph_coverage_preserves_route_and_exam(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"transform.sqlite";s=Store(db,"F42")
            for _ in range(5):
                a=s.start("u")
                self.assertFalse(ALL_INDEX[a["id"]].get("coverage_only",False))
                self.assertTrue(answer(s,"u",a)["accepted"])
            before=s.progress("u")
            a=s.start("u","coverage",skill="transformacion_grafica")
            self.assertEqual("m6-f42-c2-graph-1",a["id"])
            self.assertEqual({"x1":"-2","y1":"-3","x2":"1","y2":"3","lc":True,"hc":False},a["graph_segments"][0])
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            p,z,k=values(a)
            bad=s.submit("u",a["attempt_id"],"-1,-5,1,-5,closed,open;1,-3,4,9,closed,closed",k,p)
            self.assertFalse(bad["accepted"]);self.assertFalse(bad["coverage_evidence"])
            s=Store(db,"F42");a=s.start("u","coverage",skill="transformacion_grafica")
            self.assertEqual("m6-f42-c2-graph-2",a["id"])
            ok=answer(s,"u",a)
            self.assertTrue(ok["coverage_evidence"]);self.assertFalse(ok["eligible_evidence"])
            after=s.progress("u")
            self.assertIn("transformacion_grafica",after["coverage"]["observed"])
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
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M6"]["access"])
                req("/api/f36/start",{},403);req("/api/m6-exam/start",{},403)
                a=req("/api/f36/tutor-start",{"stage":"A"})
                self.assertEqual("/m6-f36",req("/api/mm110/status")["resume"])
                req("/api/f37/progress",status=403);req("/api/f29/progress",status=403)
                p,z,k=values(a)
                self.assertFalse(req("/api/f36/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":z,"reason":k})["eligible_evidence"])
                # M0 authentic HTTP evidence followed by real M5 store evidence.
                for item,ans,k in PRE+[TRANSFER[0][:3]]:
                    a=req("/api/f01/guided/start",{"item_id":item})
                    self.assertTrue(req("/api/f01/submit",{"attempt_id":a["attempt_id"],"answer":ans,"reason_choice":k})["accepted"])
                self.assertEqual("LOCKED",req("/api/mm110/status")["modules"]["M6"]["access"])
                token=next(c.value for c in jar if c.name=="mm110")
                u=server.course.m2.learner_for_token(token)
                for s in server.course.m5_stores.values():
                    for _ in range(5):
                        a=s.start(u);p,z,k=m5_values(a)
                        self.assertTrue(s.submit(u,a["attempt_id"],z,k,p)["accepted"])
                self.assertEqual("AVAILABLE",req("/api/mm110/status")["modules"]["M6"]["access"])
                req("/api/f37/start",{},403)
                for _ in range(5):
                    a=req("/api/f36/start",{});p,z,k=values(a)
                    self.assertTrue(req("/api/f36/submit",{"attempt_id":a["attempt_id"],"step":p,"solution":z,"reason":k})["accepted"])
                self.assertTrue(req("/api/mm110/status")["modules"]["M6"]["family_ready"]["F37"])
                self.assertEqual("F37",req("/api/f37/start",{})["id"].split("-")[1].upper())
            finally:server.shutdown();t.join(timeout=5)

    def test_p08_graph_transfer_is_required_for_new_route_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"transfer.sqlite"
            for f,op,first,second in [("F42","construct_transform","m6-f42-t-5","m6-f42-t-3"),("F43","construct_piecewise","m6-f43-t-5","m6-f43-t-3")]:
                s=Store(db,f)
                for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
                self.assertEqual("T",s.progress("u")["stage"])
                a=s.start("u");self.assertEqual(first,a["id"]);self.assertEqual(op,a["operation"])
                self.assertFalse({"expected","feedback","stimulus","correct_reason"}&set(a))
                if f=="F43":
                    self.assertNotIn("graph_segments",a)
                    self.assertIn("retrocede 2 m por minuto",a["expression"])
                    self.assertNotIn("15−2x",a["expression"])
                else:
                    self.assertIn("graph_segments",a)
                    self.assertIn("dato aislado",a["expression"])
                    self.assertEqual(2,len(a["graph_segments"]))
                p,z,k=values(a)
                bad=s.submit("u",a["attempt_id"],"0,0,0,0,closed,closed",k,p)
                self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                s=Store(db,f);a=s.start("u");self.assertEqual(second,a["id"])
                good=answer(s,"u",a);self.assertTrue(good["accepted"]);self.assertTrue(good["eligible_evidence"])
                self.assertEqual("MASTERED",s.progress("u")["mastery"])
                self.assertEqual("COMPLETE",s.progress("u")["status"])
                self.assertEqual("A",s.progress("other")["stage"])
                for old in (f"m6-{f.lower()}-t-1",f"m6-{f.lower()}-t-2"):
                    self.assertIn(old,s.index);self.assertNotIn(old,{i["id"] for i in s.bank})
                    i=s.index[old];p,z=i["expected"]
                    self.assertTrue(s.grade(i["id"],z,i["correct_reason"],p)["accepted"])

    def test_contextual_transfer_block_recovery(self):
        cases=[
            ("F36","m6-f36-t-3","m6-f36-t-1","no"),
            ("F37","m6-f37-t-3","m6-f37-t-4","[2,2]"),
            ("F38","m6-f38-t-3","m6-f38-t-1","3,4,6"),
            ("F39","m6-f39-t-3","m6-f39-t-4","[-4,7]"),
            ("F40","m6-f40-t-3","m6-f40-t-4","-1"),
            ("F41","m6-f41-t-3","m6-f41-t-1","ninguna"),
            ("F42","m6-f42-t-5","m6-f42-t-3","1,9,1,9,closed,closed;3,-1,6,11,closed,closed"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'context-block.sqlite'
            for family,ident,fallback,wrong in cases:
                with self.subTest(family=family):
                    s=Store(db,family)
                    for _ in range(4):self.assertTrue(answer(s,'u',s.start('u'))['accepted'])
                    a=s.start('u');self.assertEqual(ident,a['id'])
                    self.assertFalse({'expected','stimulus','feedback','correct_reason'}&set(a))
                    p,z,k=values(a);r=s.submit('u',a['attempt_id'],wrong,k,p)
                    self.assertEqual('ASSESSED',r['status']);self.assertFalse(r['accepted']);self.assertFalse(r['eligible_evidence'])
                    self.assertEqual('T',s.progress('u')['stage'])
                    s=Store(db,family);a=s.start('u');self.assertEqual(fallback,a['id'])
                    self.assertTrue(answer(s,'u',a)['eligible_evidence'])
                    self.assertEqual('MASTERED',s.progress('u')['mastery'])
                    self.assertEqual('A',s.progress('other')['stage'])

    def test_f40_extrema_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f40-diverse.sqlite";s=Store(path,"F40")
            old,new="m6-f40-t-1","m6-f40-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"rate","extrema","local_extremum"},
                             {i["operation"] for i in s.bank if i["stage"]=="T"})
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            a=s.start("u");self.assertEqual("m6-f40-t-3",a["id"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"-1",k,p)["eligible_evidence"])
            s=Store(path,"F40");a=s.start("u")
            self.assertEqual(new,a["id"])
            self.assertEqual("extrema",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            self.assertEqual([
                {"x1":"-7","y1":"6","x2":"-3","y2":"14","lc":True,"hc":False},
                {"x1":"1","y1":"-3","x2":"4","y2":"-3","lc":True,"hc":True}
            ],a["graph_segments"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"-3;14",k,p)["eligible_evidence"])
            self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F40");a=s.start("u")
            self.assertEqual("m6-f40-t-2",a["id"])
            self.assertEqual(ALL_INDEX[a["id"]]["expression"],a["expression"])
            self.assertIn("Clasifica x=3",a["expression"])
            self.assertNotIn("Extremo local no estricto en x=3",a["expression"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F40_DIVERSE_TRANSFER 3 active, 3 operations, history preserved, recovery verified",flush=True)

    def test_f37_shifted_input_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f37-diverse.sqlite";s=Store(path,"F37")
            old,new="m6-f37-t-1","m6-f37-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"preimage","evaluate","shift_evaluate"},
                             {i["operation"] for i in s.bank if i["stage"]=="T"})
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            a=s.start("u");self.assertEqual("m6-f37-t-3",a["id"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"[2,2]",k,p)["eligible_evidence"])
            s=Store(path,"F37");a=s.start("u")
            self.assertEqual(new,a["id"])
            self.assertEqual("shift_evaluate",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            p,z,k=values(a)
            self.assertEqual(("-3/2","85/4"),(p,z))
            self.assertFalse(s.submit("u",a["attempt_id"],"25/4",k,p)["eligible_evidence"])
            self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F37");a=s.start("u")
            self.assertEqual("m6-f37-t-2",a["id"])
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F37_DIVERSE_TRANSFER 3 active, 3 operations, history preserved, recovery verified",flush=True)

    def test_f39_complete_zeros_transfer_recovery_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f39-diverse.sqlite";s=Store(path,"F39")
            old,new="m6-f39-t-1","m6-f39-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"projection","graph_read"},{i["operation"] for i in s.bank if i["stage"]=="T"})
            self.assertEqual(3,sum(i["stage"]=="T" for i in s.bank))
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            a=s.start("u");self.assertEqual("m6-f39-t-3",a["id"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"[-4,7]",k,p)["eligible_evidence"])
            s=Store(path,"F39");a=s.start("u")
            self.assertEqual(new,a["id"])
            self.assertEqual("graph_read",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            self.assertEqual([
                {"x1":"-8","y1":"0","x2":"-5","y2":"0","lc":True,"hc":False},
                {"x1":"-2","y1":"-1","x2":"1","y2":"5","lc":True,"hc":True},
                {"x1":"2","y1":"0","x2":"2","y2":"0","lc":True,"hc":True}
            ],a["graph_segments"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"0",k,p)["eligible_evidence"])
            self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F39");a=s.start("u")
            self.assertEqual("m6-f39-t-2",a["id"])
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F39_COMPLETE_ZERO_TRANSFER 3 active, interval and isolated zeros, history preserved, recovery verified",flush=True)
