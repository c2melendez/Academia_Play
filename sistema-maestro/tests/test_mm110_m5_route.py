"""M5 shared route/exam engine, independent answer fixtures and recovery."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m5_assess import POOLS,ALL_INDEX
from mm110_m5_store import Store
from mm110_m5_cumulative import Cumulative
from test_mm110_m5_oracle import values
def answer(s,u,a):
    p,q,k=values(a);return s.submit(u,a["attempt_id"],q,k,p)
def complete(stores,u):
    for s in stores.values():
        for _ in range(5):
            a=s.start(u);r=answer(s,u,a);assert r.get("accepted"),r
class M5Route(unittest.TestCase):
    def test_transfer_previews_require_independent_slope_and_line_classification(self):
        from mm110_m5_assess import assess
        forbidden={
            "m5-f32-t-3":("tasa negativa","pendiente es negativa","−13/7"),
            "m5-f33-t-5":("igualdad imposible","no hay corte","−11/2"),
            "m5-f34-t-4":("paralelas distintas","son paralelas","−222"),
            "m5-f34-t-3":("su único punto de cruce","el determinante no nulo garantiza","−7","11/7"),
        }
        for ident,leaks in forbidden.items():
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                self.assertEqual("T",item["stage"])
                preview=item["expression"]+" "+item["prompt"]+" "+" ".join(item["choices"])
                for leaked in leaks:
                    self.assertNotIn(leaked,preview)
                step,solution,key=values(item)
                self.assertEqual(key,item["correct_reason"])
                self.assertTrue(assess(ident,solution,key,step)["accepted"])
                self.assertFalse(assess(ident,solution,(key+1)%3,step)["accepted"])
                self.assertFalse(assess(ident,"garbage",key,step).get("accepted",False))
    def test_f29_transfer_choices_do_not_disclose_point_classification(self):
        item=ALL_INDEX["m5-f29-t-4"]
        self.assertEqual(["0,-19/2","eje y"],item["expected"])
        self.assertEqual(0,item["correct_reason"])
        joined=" ".join(item["choices"])
        for leaked in ("eje vertical","horizontal es cero","vertical es negativa","-19/2"):
            self.assertNotIn(leaked,joined)
        self.assertTrue(all("0" not in c for c in item["choices"]))
        self.assertIn("eje y",item["feedback"])
    def test_each_family_recovery_coverage_exam(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite"
            for f in POOLS:
                s=Store(path,f)
                a=s.start("u","tutor","A");self.assertFalse(answer(s,"u",a)["eligible_evidence"])
                for _ in range(5):
                    a=s.start("u");s=Store(path,f);self.assertEqual(a,s.start("u"))
                    for key in ("expected","stimulus","correct_reason","feedback"):self.assertNotIn(key,a)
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
                self.assertEqual(s.progress("u")["coverage"]["missing"],[])
                a=s.start("u","exam");self.assertEqual(answer(s,"u",a),{"status":"RECORDED"})
                self.assertFalse(s.finish_exam("u",a["attempt_id"])["eligible_evidence"])
                self.assertTrue(s.finish_exam("u",a["attempt_id"])["accepted"])
    def test_balanced_shared_exposure(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite";stores={f:Store(path,f) for f in POOLS};c=Cumulative(stores)
            with self.assertRaises(ValueError):c.start("u")
            complete(stores,"u")
            a=stores["F29"].start("u","exam");used={a["id"]}
            answer(stores["F29"],"u",a);stores["F29"].finish_exam("u",a["attempt_id"])
            self.assertEqual(c.status("u")["balanced_remaining"],2)
            for _ in range(2):
                e=c.start("u");key=e["exam_id"]
                self.assertEqual(Cumulative({f:Store(path,f) for f in POOLS}).active("u"),e)
                with self.assertRaises(ValueError):c.finish("u",key)
                with self.assertRaises(ValueError):stores["F29"].start("u","exam")
                families=set()
                with patch("mm110_m5_cumulative.assess",side_effect=AssertionError("early oracle")):
                    while not e["ready_to_finish"]:
                        a=e["current"];families.add(a["family"]);self.assertNotIn(a["id"],used);used.add(a["id"])
                        self.assertNotIn("expected",a);p,q,k=values(a)
                        v=c.submit("u",key,a["attempt_id"],p,q,k);self.assertEqual(set(v),{"status","exam"})
                        self.assertEqual(v,c.submit("u",key,a["attempt_id"],p,q,k))
                        with self.assertRaises(ValueError):c.submit("u",key,a["attempt_id"],p,"wrong",k)
                        e=v["exam"]
                self.assertEqual(families,set(POOLS))
                v=c.finish("u",key);self.assertEqual(v["score"],7,v);self.assertEqual(v,c.finish("u",key))
                self.assertTrue(all(not x["eligible_evidence"] for x in v["reviews"]))
            self.assertEqual(c.status("u")["balanced_remaining"],0)
            with self.assertRaises(ValueError):c.start("u")
            self.assertIsNone(c.active("other"))
            with self.assertRaises(KeyError):c.finish("other",key)

    def test_f34_contextual_transfer_first_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"context.sqlite";s=Store(path,"F34")
            for _ in range(4):
                self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            a=s.start("u")
            self.assertEqual("m5-f34-t-3",a["id"])
            self.assertNotIn("stimulus",a)
            self.assertNotIn("expected",a)
            self.assertIn("sube 4 km",a["expression"])
            self.assertNotIn("11/7",a["expression"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"1,-1",k,p)["eligible_evidence"])
            self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F34")
            a=s.start("u");self.assertEqual("m5-f34-t-1",a["id"])
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            for ident in ("m5-f34-t-1","m5-f34-t-2"):
                i=ALL_INDEX[ident];p,z=i["expected"]
                self.assertTrue(s.grade(ident,z,i["correct_reason"],p)["accepted"])

    def test_f32_contextual_transfer_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"context.sqlite";s=Store(path,"F32")
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            a=s.start("u");self.assertEqual("m5-f32-t-3",a["id"])
            self.assertIn("10 minutos",a["expression"])
            self.assertNotIn("-13/7",a["expression"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            p,z,k=values(a)
            r=s.submit("u",a["attempt_id"],"13/7",k,p)
            self.assertFalse(r["eligible_evidence"]);self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F32");a=s.start("u");self.assertEqual("m5-f32-t-1",a["id"])
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])

    def test_m5_contextual_transfer_block_recovery(self):
        cases=[
            ("F29","m5-f29-t-3","m5-f29-t-4","si"),
            ("F30","m5-f30-t-3","m5-f30-t-1","18"),
            ("F31","m5-f31-t-3","m5-f31-t-1","-5/2,7/2"),
            ("F33","m5-f33-t-4","m5-f33-t-5","3,8,37"),
            ("F35","m5-f35-t-3","m5-f35-t-1","-1/2"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'context-block.sqlite'
            for family,ident,fallback,bad in cases:
                with self.subTest(family=family):
                    s=Store(path,family)
                    for _ in range(4):self.assertTrue(answer(s,'u',s.start('u'))['accepted'])
                    a=s.start('u');self.assertEqual(ident,a['id'])
                    self.assertFalse({'expected','stimulus','feedback','correct_reason'}&set(a))
                    p,z,k=values(a)
                    self.assertFalse(s.submit('u',a['attempt_id'],bad,k,p)['eligible_evidence'])
                    self.assertEqual('T',s.progress('u')['stage'])
                    s=Store(path,family);a=s.start('u');self.assertEqual(fallback,a['id'])
                    self.assertTrue(answer(s,'u',a)['eligible_evidence'])
                    self.assertEqual('MASTERED',s.progress('u')['mastery'])
                    self.assertEqual('A',s.progress('other')['stage'])

    def test_f33_diverse_transfer_preserves_history_and_recovers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"diverse.sqlite";s=Store(path,"F33")
            old="m5-f33-t-2";new="m5-f33-t-5"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"line_points","line_cuts"},{i["operation"] for i in s.bank if i["stage"]=="T"})
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            a=s.start("u");self.assertEqual("m5-f33-t-4",a["id"])
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"3,8,37",k,p)["eligible_evidence"])
            s=Store(path,"F33");a=s.start("u")
            self.assertEqual(new,a["id"]);self.assertEqual("line_cuts",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            p,z,k=values(a)
            self.assertFalse(s.submit("u",a["attempt_id"],"0;-11/2",k,p)["eligible_evidence"])
            self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F33");a=s.start("u");self.assertEqual("m5-f33-t-3",a["id"])
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F33_DIVERSE_TRANSFER 3 active, 2 operations, historical ID preserved, recovery verified",flush=True)

    def test_f34_three_operations_and_historical_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f34-diverse.sqlite";s=Store(path,"F34")
            old,new="m5-f34-t-2","m5-f34-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"intersection","related_line","relation"},
                             {i["operation"] for i in s.bank if i["stage"]=="T"})
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            for ident,wrong in (("m5-f34-t-3","1,-1"),("m5-f34-t-1","0,1,5")):
                a=s.start("u");self.assertEqual(ident,a["id"])
                p,z,k=values(a)
                self.assertFalse(s.submit("u",a["attempt_id"],wrong,k,p)["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                s=Store(path,"F34")
            a=s.start("u");self.assertEqual(new,a["id"])
            self.assertEqual("relation",a["operation"])
            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F34_DIVERSE_TRANSFER 3 active, 3 operations, history preserved, recovery verified",flush=True)

    def test_f29_three_operations_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f29-diverse.sqlite";s=Store(path,"F29")
            old,new="m5-f29-t-1","m5-f29-t-4"
            self.assertIn(old,s.index)
            self.assertNotIn(old,{i["id"] for i in s.bank})
            self.assertEqual({"locate","reflect","member"},
                             {i["operation"] for i in s.bank if i["stage"]=="T"})
            p,z=s.index[old]["expected"]
            self.assertTrue(s.grade(old,z,s.index[old]["correct_reason"],p)["accepted"])
            for _ in range(4):self.assertTrue(answer(s,"u",s.start("u"))["accepted"])
            for ident,wrong in (("m5-f29-t-3","si"),(new,"III")):
                a=s.start("u");self.assertEqual(ident,a["id"])
                self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                p,z,k=values(a)
                self.assertFalse(s.submit("u",a["attempt_id"],wrong,k,p)["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                s=Store(path,"F29")
            a=s.start("u");self.assertEqual("m5-f29-t-2",a["id"])
            self.assertTrue(answer(s,"u",a)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_F29_DIVERSE_TRANSFER 3 active, 3 operations, history preserved, recovery verified",flush=True)
