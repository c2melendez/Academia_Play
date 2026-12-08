"""Persistent expansion routes: original independent answers, boundary and retries."""
import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_expansion_route import Store,BANK,INDEX,FAMILIES,ACTIVE_BANK,RETIRED,parse_field
from mm110_course_http import Course

ANS={
"P19-C1-A-1":["6+2i","11+10i","2-3i"],
"P19-C1-B-1":["1/2+5i/2"],
"P19-C1-C1-1":["-22-7i"],"P19-C1-C1-2":["12-5i"],
"P19-C1-C2-1":["11/13-23i/13"],"P19-C1-C2-2":["-13/17+18i/17"],
"P19-C1-T-1":["5i"],"P19-C1-T-2":["2+3i"],
"P19-C2-A-1":["2,2,-1,1;2,-2,-1,1"],
"P19-C2-B-1":["-1,2,-1,1;-1,-2,-1,1"],
"P19-C2-C1-1":["1,1,-6,1;1,-1,-6,1"],
"P19-C2-C1-2":["-1,1/2,-10,1;-1,-1/2,-10,1"],
"P19-C2-C2-1":["2,0,0,2","2,0,0,1;3,0,0,1"],
"P19-C2-C2-2":["-3,0,0,2","3,0,0,1;5,0,0,1"],
"P19-C2-T-1":["2,-12,20"],"P19-C2-T-2":["3,12,24"]}
ANS.update(json.loads("{\"P19-C3-A-1\":[\"1,-2,10\"],\"P19-C3-B-1\":[\"-2,0,0,2;0,1,-1,1;0,-1,-1,1\"],\"P19-C3-C1-1\":[\"1,-4,5\",\"1,3\",\"2,1,-1,1;2,-1,-1,1;-3,0,0,1\"],\"P19-C3-C1-2\":[\"1,2,5\",\"1,-4\",\"-1,2,-1,1;-1,-2,-1,1;4,0,0,1\"],\"P19-C3-C2-1\":[\"3,0,0,2;0,2,-1,1;0,-2,-1,1\"],\"P19-C3-C2-2\":[\"1,1,-1,2;1,-1,-1,2\"],\"P19-C3-T-1\":[\"2,-12,34,-56,40\",\"2,0,0,2;1,2,-1,1;1,-2,-1,1\"],\"P19-C3-T-2\":[\"3,6,15,24,12\",\"-1,0,0,2;0,2,-1,1;0,-2,-1,1\"],\"P19-S1-A-1\":[\"3,0,9;1,-1,1\",\"3,2\"],\"P19-S1-B-1\":[\"3,0;2,1\"],\"P19-S1-C1-1\":[\"2,1\"],\"P19-S1-C1-2\":[\"2,-1\"],\"P19-S1-C2-1\":[\"3,0;2,1\"],\"P19-S1-C2-2\":[\"vacío\"],\"P19-S1-T-1\":[\"5,6\"],\"P19-S1-T-2\":[\"7,6\"],\"P19-S2-A-1\":[\"1,0,0,4;0,1,0,2;0,0,1,3\",\"4,2,3\"],\"P19-S2-B-1\":[\"6,1,0;-2,1,1\"],\"P19-S2-C1-1\":[\"1,2,3\"],\"P19-S2-C1-2\":[\"3,2,3\"],\"P19-S2-C2-1\":[\"1,3,0;1,-2,1\"],\"P19-S2-C2-2\":[\"vacío\"],\"P19-S2-T-1\":[\"4,5,3\"],\"P19-S2-T-2\":[\"4,2,4\"],\"P19-S3-A-1\":[\"-1,-1;2,2\"],\"P19-S3-B-1\":[\"1,2\"],\"P19-S3-C1-1\":[\"-1,-3;3,5\"],\"P19-S3-C1-2\":[\"0:1:3,3;0:-1:3,3\"],\"P19-S3-C2-1\":[\"vacío\"],\"P19-S3-C2-2\":[\"-2,1\"],\"P19-S3-T-1\":[\"1,5;5,5\"],\"P19-S3-T-2\":[\"2,3\"],\"P19-S4-A-1\":[\"1,0,0,>=;0,1,0,>;1,1,4,<=\",\"acotado\"],\"P19-S4-B-1\":[\"1,1,2,<;1,1,2,>=\",\"vacío\"],\"P19-S4-C1-1\":[\"-1,1,1,>=;0,1,4,<;1,0,0,>=\",\"acotado\"],\"P19-S4-C1-2\":[\"1,0,-1,<=;-2,1,0,>;0,1,3,<=\",\"no acotado\"],\"P19-S4-C2-1\":[\"1,1,3,<=;1,0,0,>;0,1,0,>=\",\"acotado\"],\"P19-S4-C2-2\":[\"1,-1,2,>;1,-1,2,<=\",\"vacío\"],\"P19-S4-T-1\":[\"1,0,0,>=;0,1,0,>;2,1,8,<=\",\"acotado\"],\"P19-S4-T-2\":[\"1,0,0,>=;0,1,0,>=;1,1,6,>=;0,1,2,<=\",\"no acotado\"]}"))
ANS.update({"P19-S4-C1-3":["sí;no;sí;sí;no"],"P19-S4-C1-4":["no;sí;sí;no;sí"]})
ANS.update({"P19-C1-C1-3":["13","10i"],"P19-S1-C2-3":["-4,0;-3,1"]})
ANS.update({"P19-S2-C1-3":["2,-1,1,3","1,2/3,5/3"],"P19-S2-C1-4":["3,-1,1,4","1,2,3"],"P19-S3-C1-3":["3,8;-1/2,1"],"P19-S3-C1-4":["2,9;-1/2,-1","0:1:2,1;0:-1:2,1"]})
ANS.update({"P19-S3-T-3":["4,6"],"P19-S3-T-4":["3,3"]})
ANS.update({"P19-C1-B-2":["2+3i","1/2+5i/2","no definido"],"P19-S1-C1-3":["4,0"],"P19-S1-C1-4":["3,2"],"P19-S3-C2-3":["2,1","vacío"],"P19-S3-C2-4":["1,3","vacío","-2,1"],"P19-S4-C2-3":["1,0,2,>=;0,1,1,>","no acotado","1,1,3,<=;1,0,0,>;0,1,0,>=","acotado"]})
ANS.update({"P19-C2-A-2":["-16","2,2,-1,1;2,-2,-1,1"],"P19-C3-A-2":["1,-2,10","1-3i","9"],"P19-S1-A-2":["3,0,9;1,-1,1","3,2"],"P19-S2-A-2":["1,1,1,9;0,1,2,8;0,1,3,11","1,1,1,9;0,1,2,8;0,0,1,3","4,2,3"],"P19-S3-A-2":["1,-1,-2","-1,-1;2,2"]})
ANS.update({"P19-C3-C1-3":["1,-4,8","1,-1","0,0","2,2,-1,1;2,-2,-1,1;1,0,0,1"],"P19-C3-C1-4":["1,4,5","1,3","0,0","-2,1,-1,1;-2,-1,-1,1;-3,0,0,1"],"P19-C2-B-2":["-1,2,-1,1;-1,-2,-1,1","0"],"P19-S1-B-2":["3,0;2,1","vacío","1"],"P19-S2-B-2":["1,1,1,7","6,1,0;-2,1,1","vacío"],"P19-S3-B-2":["1,2","vacío"],"P19-S4-B-2":["1,1,2,<;1,1,2,>=","vacío","sí;sí;sí;sí;sí"]})
ANS.update({"P19-S4-C2-4":["1,0,2,>=;0,1,1,>","no acotado","1,1,3,<=;1,0,0,>;0,1,0,>=","acotado","1,-1,3,>;1,-1,3,<=","vacío"],"P19-S4-C2-5":["1,1,0,<;1,1,1,>=","vacío","1,0,-1,>=;0,1,0,>=;1,1,2,<=","acotado","1,0,0,>;-1,1,1,>=","no acotado"]})
ANS.update({"P19-S1-C1-5":["5,8/3"],"P19-S2-C2-3":["vacío"],"P19-S3-C2-5":["5,2","vacío"],"P19-S3-C2-6":["4,33","vacío","-2,1"]})
class ExpansionRouteTests(unittest.TestCase):
    def test_all_originals_and_private_payload(self):
        from mm110_expansion_route import parse
        from mm110_expansion_oracle import verify
        self.assertEqual(set(ANS),set(INDEX))
        for item in BANK:
            with self.subTest(item=item["id"]):
                self.assertEqual(len(item["fields"]),len(ANS[item["id"]]))
                for (op,s),field,value in zip(item["checks"],item["fields"],ANS[item["id"]]):
                    self.assertEqual(("VERIFIED","EXACT_EQUIVALENCE"),verify(op,s,parse_field(value,field)))
    def test_persistent_stages_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite";s=Store(path);u="u"
            with self.assertRaises(ValueError):s.start(u,"P19-C1",False)
            for f in FAMILIES:
                for stage in ("A","B","C1","C2","T"):
                    a=s.start(u,f,True);self.assertEqual(stage,a["stage"])
                    self.assertFalse({"checks","reason","feedback"}&set(a))
                    self.assertEqual(a,Store(path).active(u))
                    self.assertEqual(a,s.start(u,f,True))
                    with self.assertRaises(ValueError):s.submit("other",a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"])
                    reason=INDEX[a["id"]]["reason"]
                    if stage=="A":
                        r=s.submit(u,a["attempt_id"],ANS[a["id"]],(reason+1)%3)
                        self.assertTrue(r["retry_same"]);self.assertFalse(r["eligible_evidence"])
                    if stage=="C1":
                        with patch("mm110_expansion_route.verify",return_value=("INCONCLUSIVE","UNSUPPORTED_OR_LIMIT")):
                            self.assertEqual("INCONCLUSIVE",s.submit(u,a["attempt_id"],ANS[a["id"]],reason)["status"])
                        self.assertEqual(a,s.active(u))
                        r=s.submit(u,a["attempt_id"],ANS[a["id"]],(reason+1)%3)
                        self.assertFalse(r["eligible_evidence"])
                        first=a["id"];a=s.start(u,f,True)
                        self.assertNotEqual(first,a["id"]);reason=INDEX[a["id"]]["reason"]
                    r=s.submit(u,a["attempt_id"],ANS[a["id"]],reason)
                    self.assertTrue(r["accepted"],r)
                    self.assertEqual(stage in ("C1","C2","T"),r["eligible_evidence"])
                    self.assertEqual(r,s.submit(u,a["attempt_id"],ANS[a["id"]],reason))
                    with self.assertRaises(ValueError):s.submit(u,a["attempt_id"],ANS[a["id"]],(reason+1)%3)
                self.assertTrue(Store(path).progress(u,f)["completed"])
                self.assertEqual(3,s.progress(u,f)["autonomous_evidence"])
            self.assertFalse(s.progress("other","P19-C1")["completed"])
            print("MM110_P196_ROUTE seven persistent five-stage routes; no assisted credit; unique retry; replay and isolation",flush=True)
    def test_real_prerequisite_readiness(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Course(Path(tmp)/"db.sqlite");u="local"
            self.assertEqual(["F01","F12","F13","F16"],c.expansion_readiness(u,"P19-C1"))
            self.assertEqual(["F15","F16","P19-C1"],c.expansion_readiness(u,"P19-C2"))
            self.assertEqual(["F06","F07","F45","F46","P19-C1","P19-C2"],c.expansion_readiness(u,"P19-C3"))
            self.assertEqual(["F14","F32","F33","F34"],c.expansion_readiness(u,"P19-S1"))
            self.assertEqual(["F14","F34","P19-S1"],c.expansion_readiness(u,"P19-S2"))
            self.assertEqual(["F15","F16","F33","F34","F44","P19-S1"],c.expansion_readiness(u,"P19-S3"))
            self.assertEqual(["F22","F23","F28","F33","F34","P19-S1"],c.expansion_readiness(u,"P19-S4"))
            # Native HTTP integrated test establishes actual prerequisites separately.
            self.assertIsNone(c.active_module(u))

    def test_new_formats_equivalence_and_negative(self):
        from mm110_expansion_route import parse
        from mm110_expansion_oracle import verify
        cases=[
            ("P19-C3-C2-1",0,"0,-2,-1,1;3,0,0,2;0,2,-1,1","3,0,0,1;0,2,-1,1;0,-2,-1,1"),
            ("P19-S1-C2-1",0,"5,1;-4,-2","3,0;1,1"),
            ("P19-S2-C2-1",0,"2,1,1;2,-4,2","1,3,0;1,-1,1"),
            ("P19-S3-C1-2",0,"0:-1:3,3;0:1:3,3","0:1:3,3"),
            ("P19-S4-C2-1",0,"2,2,6,<=;2,0,0,>;0,2,0,>=","1,1,3,<=;1,0,0,>=;0,1,0,>="),
        ]
        for ident,idx,good,bad in cases:
            i=INDEX[ident];op,s=i["checks"][idx];kind=i["fields"][idx]["format"]
            self.assertEqual("VERIFIED",verify(op,s,parse(good,kind))[0],ident)
            self.assertEqual("REJECTED",verify(op,s,parse(bad,kind))[0],ident)
        for ident in ("P19-S4-C2-1","P19-S4-C2-2","P19-S4-T-2"):
            i=INDEX[ident];op,s=i["checks"][1]
            wrong="no acotado" if ident=="P19-S4-C2-1" else "acotado"
            self.assertEqual("REJECTED",verify(op,s,parse(wrong,"region_class"))[0])

    def test_membership_fixed_points_and_historical_replay(self):
        from mm110_expansion_oracle import verify
        self.assertEqual(56,len(ACTIVE_BANK))
        self.assertEqual(90,len(BANK))
        self.assertEqual({"P19-S4-C1-1","P19-S4-C1-2","P19-C1-C1-2","P19-S1-C2-1","P19-S2-C1-1","P19-S2-C1-2","P19-S3-C1-1","P19-S3-C1-2","P19-S3-T-1","P19-S3-T-2","P19-C1-B-1","P19-S1-C1-1","P19-S1-C1-2","P19-S3-C2-1","P19-S3-C2-2","P19-S4-C2-1","P19-C2-A-1","P19-C3-A-1","P19-S1-A-1","P19-S2-A-1","P19-S3-A-1","P19-C3-C1-1","P19-C3-C1-2","P19-C2-B-1","P19-S1-B-1","P19-S2-B-1","P19-S3-B-1","P19-S4-B-1","P19-S4-C2-2","P19-S4-C2-3","P19-S1-C1-4","P19-S2-C2-2","P19-S3-C2-4","P19-S3-C2-3"},set(RETIRED))
        for ident in ("P19-S4-C1-3","P19-S4-C1-4"):
            i=INDEX[ident];field=i["fields"][0];op,stimulus=i["checks"][0]
            value=ANS[ident][0]
            self.assertEqual("VERIFIED",verify(op,stimulus,parse_field(value,field))[0])
            for j in range(5):
                parts=value.split(";");parts[j]="no" if parts[j]=="sí" else "sí"
                self.assertEqual("REJECTED",verify(op,stimulus,parse_field(";".join(parts),field))[0])
            for invalid in ("sí","sí;sí;sí;sí;sí;sí","sí;no;sí;?;no","-1,1;sí;no;sí;no"):
                with self.assertRaises(ValueError):parse_field(invalid,field)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite";s=Store(path);u="old"
            for stage in ("A","B"):
                a=s.start(u,"P19-S4",True)
                self.assertTrue(s.submit(u,a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"])["accepted"])
            with patch("mm110_expansion_route.ACTIVE_BANK",BANK):
                old=s.start(u,"P19-S4",True)
            self.assertEqual("P19-S4-C1-1",old["id"])
            self.assertEqual(old,Store(path).active(u))
            result=s.submit(u,old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"])
            self.assertTrue(result["accepted"])
            self.assertEqual(result,Store(path).submit(u,old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"]))
            self.assertEqual("C2",s.progress(u,"P19-S4")["stage"])
            for stage in ("A","B"):
                a=s.start("new","P19-S4",True)
                self.assertTrue(s.submit("new",a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"])["accepted"])
            self.assertEqual("P19-S4-C1-3",s.start("new","P19-S4",True)["id"])
        print("MM110_P198_MEMBERSHIP two successors; ten wrong-point mutations rejected; historical reserved attempt and replay preserved",flush=True)

    def test_p199_zero_components_and_unseen_dependent_line(self):
        from collections import Counter
        from mm110_expansion_oracle import verify
        from mm110_expansion_route import STAGES
        self.assertEqual({(f,s):(1 if s in ("A","B") else 2) for f in FAMILIES for s in STAGES},
                         Counter((i["family"],i["stage"]) for i in ACTIVE_BANK))
        item=INDEX["P19-C1-C1-3"]
        for (op,stimulus),field,good,bad in zip(item["checks"],item["fields"],["13+0i","0+10i"],["5","6+10i"]):
            self.assertEqual("VERIFIED",verify(op,stimulus,parse_field(good,field))[0])
            self.assertEqual("REJECTED",verify(op,stimulus,parse_field(bad,field))[0])
        guided=INDEX["P19-S1-B-1"];new=INDEX["P19-S1-C2-3"]
        op,stimulus=new["checks"][0];field=new["fields"][0]
        for value in ("-4,0;-3,1","-1,-1;6,-2"):
            self.assertEqual("VERIFIED",verify(op,stimulus,parse_field(value,field))[0])
        for value in (ANS[guided["id"]][0],"-4,0","vacío","-4,0;1,1"):
            self.assertEqual("REJECTED",verify(op,stimulus,parse_field(value,field))[0])
        # Reproduce an old reserved autonomous item using its original bank
        # ordering; retirement must not invalidate the attempt or its replay.
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite";s=Store(path)
            for u in ("old","new"):
                for stage in ("A","B","C1"):
                    a=s.start(u,"P19-S1",True)
                    self.assertTrue(s.submit(u,a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"])["accepted"])
            with patch("mm110_expansion_route.ACTIVE_BANK",BANK):
                a=s.start("old","P19-S1",True)
            self.assertEqual("P19-S1-C2-1",a["id"])
            self.assertEqual(a,Store(path).active("old"))
            result=s.submit("old",a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"])
            self.assertTrue(result["accepted"])
            self.assertEqual(result,Store(path).submit("old",a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"]))
            fresh=s.start("new","P19-S1",True)
            self.assertEqual("P19-S1-C2-2",fresh["id"])
            self.assertFalse(s.submit("new",fresh["attempt_id"],ANS[fresh["id"]],(INDEX[fresh["id"]]["reason"]+1)%3)["accepted"])
            fresh=s.start("new","P19-S1",True)
            self.assertEqual("P19-S1-C2-3",fresh["id"])
            self.assertTrue(s.submit("new",fresh["attempt_id"],ANS[fresh["id"]],INDEX[fresh["id"]]["reason"])["accepted"])
        print("MM110_P199_DIVERSITY zero components; unseen dependent line; alternate exact bases; retirement/replay; 56 active",flush=True)

    def test_p1911_zero_pivot_and_rational_intersections(self):
        from mm110_expansion_oracle import verify
        for ident,wrong_row,wrong_solution in (
            ("P19-S2-C1-3","0,1,2,4","1,2,3"),
            ("P19-S2-C1-4","0,2,-1,1","4,2,3")):
            i=INDEX[ident]
            for (op,s),field,good,bad in zip(i["checks"],i["fields"],ANS[ident],[wrong_row,wrong_solution]):
                self.assertEqual("VERIFIED",verify(op,s,parse_field(good,field))[0],ident)
                self.assertEqual("REJECTED",verify(op,s,parse_field(bad,field))[0],ident)
            op,s=i["checks"][0];field=i["fields"][0]
            row=ANS[ident][0].split(",")
            row[-1]="0"
            self.assertEqual("REJECTED",verify(op,s,parse_field(",".join(row),field))[0])
            self.assertEqual("VERIFIED",verify(op,s,parse_field(",".join(v+"/1" for v in ANS[ident][0].split(",")),field))[0])
        for ident,idx,good,bad in (
            ("P19-S3-C1-3",0,"-2/4,1;6/2,8","3,8;-1/2,0"),
            ("P19-S3-C1-4",0,"-1/2,-1;4/2,9","2,9"),
            ("P19-S3-C1-4",1,"0:-1:2,1;0:1:2,1","0:1:2,1")):
            i=INDEX[ident];op,s=i["checks"][idx];field=i["fields"][idx]
            self.assertEqual("VERIFIED",verify(op,s,parse_field(good,field))[0],ident)
            self.assertEqual("REJECTED",verify(op,s,parse_field(bad,field))[0],ident)
        for family in ("P19-S2","P19-S3"):
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/"db.sqlite";s=Store(path)
                for u in ("old","new"):
                    for stage in ("A","B"):
                        a=s.start(u,family,True)
                        self.assertTrue(s.submit(u,a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"])["accepted"])
                with patch("mm110_expansion_route.ACTIVE_BANK",BANK):
                    old=s.start("old",family,True)
                self.assertEqual(family+"-C1-1",old["id"])
                self.assertEqual(old,Store(path).active("old"))
                result=s.submit("old",old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"])
                self.assertTrue(result["accepted"])
                self.assertEqual(result,Store(path).submit("old",old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"]))
                new=s.start("new",family,True)
                self.assertEqual(family+"-C1-3",new["id"])
                self.assertFalse(s.submit("new",new["attempt_id"],ANS[new["id"]],(INDEX[new["id"]]["reason"]+1)%3)["accepted"])
                new=s.start("new",family,True)
                self.assertEqual(family+"-C1-4",new["id"])
                self.assertTrue(s.submit("new",new["attempt_id"],ANS[new["id"]],INDEX[new["id"]]["reason"])["accepted"])
        print("MM110_P1911_PIVOT_FRACTIONS zero-pivot row exchanges and rational/radical pair completeness; two families; historical reservations preserved",flush=True)

    def test_p1912_contextual_intersections_exact_interval(self):
        from mm110_expansion_oracle import verify
        from mm110_expansion_route import parse
        for ident,good,wrong in (
            ("P19-S3-T-3","8/2,12/2",("0,2;4,6","0,2","vacío","4,5")),
            ("P19-S3-T-4","3,3",("vacío","3,3;3,3","3,0"))):
            i=INDEX[ident];op,s=i["checks"][0]
            self.assertEqual("VERIFIED",verify(op,s,parse(good,"pairs"))[0])
            for bad in wrong:self.assertEqual("REJECTED",verify(op,s,parse(bad,"pairs"))[0],(ident,bad))
        # Irrational boundary decisions: sqrt(2) lies strictly between 7/5 and 3/2.
        s={"parabola":[1,0,0],"line":[0,1,2],"interval":["7/5","3/2",False,False]}
        self.assertEqual("VERIFIED",verify("intersection_interval",s,parse("0:1:2,2","pairs"))[0])
        self.assertEqual("REJECTED",verify("intersection_interval",s,parse("0:-1:2,2","pairs"))[0])
        s["interval"]=["3/2",2,True,True]
        self.assertEqual("VERIFIED",verify("intersection_interval",s,[])[0])
        # Tangent at a boundary: closed includes, open excludes.
        s={"parabola":[1,-6,12],"line":[0,1,3],"interval":[3,6,False,True]}
        self.assertEqual("VERIFIED",verify("intersection_interval",s,[])[0])
        self.assertEqual("REJECTED",verify("intersection_interval",s,parse("3,3","pairs"))[0])
        # Negative leading coefficient and rational boundary equality.
        s={"parabola":[-1,5,2],"line":[-1,1,2],"interval":[0,4,True,True]}
        self.assertEqual("VERIFIED",verify("intersection_interval",s,parse("4,6;0,2","pairs"))[0])
        s["interval"]=[0,4,False,False]
        self.assertEqual("VERIFIED",verify("intersection_interval",s,[])[0])
        # Existing reservations retain old exact responses, new learners get successor.
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite";store=Store(path);family="P19-S3"
            for u in ("old","new"):
                for stage in ("A","B","C1","C2"):
                    a=store.start(u,family,True)
                    self.assertTrue(store.submit(u,a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"])["accepted"])
            with patch("mm110_expansion_route.ACTIVE_BANK",BANK):
                old=store.start("old",family,True)
            self.assertEqual("P19-S3-T-1",old["id"])
            self.assertEqual(old,Store(path).active("old"))
            old_result=store.submit("old",old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"])
            self.assertTrue(old_result["accepted"])
            self.assertEqual(old_result,Store(path).submit("old",old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"]))
            new=store.start("new",family,True)
            self.assertEqual("P19-S3-T-3",new["id"])
            self.assertFalse(store.submit("new",new["attempt_id"],["0,2;4,6"],INDEX[new["id"]]["reason"])["accepted"])
            new=store.start("new",family,True)
            self.assertEqual("P19-S3-T-4",new["id"])
            self.assertTrue(store.submit("new",new["attempt_id"],ANS[new["id"]],INDEX[new["id"]]["reason"])["accepted"])
        print("MM110_P1912_CONTEXT physical time intervals; exact rational/surd boundary count; tangent; old reservations and replay",flush=True)

    def test_p1914_remaining_design_edges(self):
        from mm110_expansion_oracle import verify
        from mm110_expansion_route import parse
        for ident,idx,good,bad in (
            ("P19-C1-B-2",0,"2+3i","2+i"),
            ("P19-C1-B-2",2,"no definido","definido"),
            ("P19-S1-C1-3",0,"8/2,0","4,1"),
            ("P19-S1-C1-4",0,"6/2,4/2","3,0"),
            ("P19-S3-C2-3",0,"2,1","2,1;2,1"),
            ("P19-S3-C2-3",1,"vacío","1,2"),
            ("P19-S3-C2-4",0,"1,3","1,1"),
            ("P19-S3-C2-4",2,"-2,1","2,1"),
            ("P19-S4-C2-3",0,"-2,0,-4,<=;0,3,3,>","1,0,2,>=;0,1,1,>="),
            ("P19-S4-C2-3",1,"no acotado","acotado"),
            ("P19-S4-C2-3",3,"acotado","no acotado")):
            i=INDEX[ident];op,s=i["checks"][idx];f=i["fields"][idx]
            self.assertEqual("VERIFIED",verify(op,s,parse_field(good,f))[0],ident)
            self.assertEqual("REJECTED",verify(op,s,parse_field(bad,f))[0],ident)
        for divisor,claim in (([0,0],"undefined"),([0,2],"defined"),(["-1/2",0],"defined")):
            self.assertEqual("VERIFIED",verify("complex_defined",divisor,claim)[0])
            self.assertEqual("REJECTED",verify("complex_defined",divisor,"defined" if claim=="undefined" else "undefined")[0])
        with self.assertRaises(KeyError):parse("0","defined")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite";store=Store(path);family="P19-C1"
            for u in ("old","new"):
                a=store.start(u,family,True)
                self.assertTrue(store.submit(u,a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"])["accepted"])
            with patch("mm110_expansion_route.ACTIVE_BANK",BANK):
                old=store.start("old",family,True)
            self.assertEqual("P19-C1-B-1",old["id"])
            self.assertEqual(old,Store(path).active("old"))
            result=store.submit("old",old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"])
            self.assertTrue(result["accepted"]);self.assertFalse(result["eligible_evidence"])
            self.assertEqual(result,Store(path).submit("old",old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"]))
            new=store.start("new",family,True)
            self.assertEqual("P19-C1-B-2",new["id"])
            wrong=ANS[new["id"]].copy();wrong[-1]="definido"
            self.assertTrue(store.submit("new",new["attempt_id"],wrong,INDEX[new["id"]]["reason"])["retry_same"])
            self.assertTrue(store.submit("new",new["attempt_id"],ANS[new["id"]],INDEX[new["id"]]["reason"])["accepted"])
        print("MM110_P1914_EDGES subtraction and zero divisor; fractional systems; tangency and empty intersections; unbounded region; historical guided replay",flush=True)

    def test_p1915_required_guided_construction(self):
        from mm110_expansion_oracle import verify
        for ident,idx,bad in (
            ("P19-C2-A-2",0,"48"),
            ("P19-C3-A-2",1,"-1-3i"),
            ("P19-C3-A-2",2,"-9"),
            ("P19-S1-A-2",0,"2,1,8;1,-1,1"),
            ("P19-S1-A-2",0,"3,0,8;1,-1,1"),
            ("P19-S2-A-2",0,"1,1,1,9;2,3,4,26;1,2,4,20"),
            ("P19-S2-A-2",1,"1,1,1,9;0,1,2,8;0,1,3,11"),
            ("P19-S2-A-2",1,"1,0,0,4;0,1,0,2;0,0,1,3"),
            ("P19-S3-A-2",0,"1,1,-2")):
            i=INDEX[ident];op,s=i["checks"][idx];field=i["fields"][idx]
            self.assertEqual("VERIFIED",verify(op,s,parse_field(ANS[ident][idx],field))[0])
            self.assertEqual("REJECTED",verify(op,s,parse_field(bad,field))[0],(ident,bad))
        # Rationally equivalent encodings of the exact intermediate matrix.
        i=INDEX["P19-S1-A-2"];op,s=i["checks"][0]
        self.assertEqual("VERIFIED",verify(op,s,parse_field("6/2,0,18/2;1,-1,1",i["fields"][0]))[0])
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite";store=Store(path)
            for family in ("P19-C2","P19-C3","P19-S1","P19-S2","P19-S3"):
                old_user="old"+family;new_user="new"+family
                with patch("mm110_expansion_route.ACTIVE_BANK",BANK):
                    old=store.start(old_user,family,True)
                self.assertEqual(family+"-A-1",old["id"])
                self.assertEqual(old,Store(path).active(old_user))
                result=store.submit(old_user,old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"])
                self.assertTrue(result["accepted"]);self.assertFalse(result["eligible_evidence"])
                self.assertEqual(result,Store(path).submit(old_user,old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"]))
                new=store.start(new_user,family,True)
                self.assertEqual(family+"-A-2",new["id"])
                self.assertTrue(store.submit(new_user,new["attempt_id"],ANS[new["id"]],INDEX[new["id"]]["reason"])["accepted"])
                self.assertEqual(0,store.progress(new_user,family)["autonomous_evidence"])
        print("MM110_P1915_GUIDED_PROCEDURE exact discriminant; ordered row operations; difference coefficients; conjugation; old reservations preserved",flush=True)

    def test_p1916_remainder_and_contrasts(self):
        from mm110_expansion_oracle import verify
        from mm110_expansion_route import parse
        for ident,idx,bad in (
            ("P19-C3-C1-3",2,"0,1"),("P19-C3-C1-4",2,"1,0"),
            ("P19-C2-B-2",1,"2"),("P19-S1-B-2",1,"3,0;2,1"),
            ("P19-S2-B-2",0,"0,1,-1,1"),("P19-S2-B-2",2,"6,1,0;-2,1,1"),
            ("P19-S3-B-2",0,"1,2;1,2"),("P19-S3-B-2",1,"1,2"),
            ("P19-S4-B-2",2,"no;no;no;no;no"),("P19-S4-B-2",2,"sí;no;sí;no;sí")):
            i=INDEX[ident];op,s=i["checks"][idx];field=i["fields"][idx]
            self.assertEqual("VERIFIED",verify(op,s,parse_field(ANS[ident][idx],field))[0])
            self.assertEqual("REJECTED",verify(op,s,parse_field(bad,field))[0],(ident,bad))
        # Independent nonzero residual, fractional leading coefficient and
        # zero-leading remainder: avoid an oracle that simply expects zero.
        s={"dividend":[1,-5,14,-5],"divisor":[1,-4,8]}
        self.assertEqual("VERIFIED",verify("division_remainder",s,parse("2,3","coeff2"))[0])
        self.assertEqual("REJECTED",verify("division_remainder",s,parse("0,0","coeff2"))[0])
        s={"dividend":[1,0,0,1],"divisor":[2,0,2]}
        self.assertEqual("VERIFIED",verify("division_remainder",s,parse("-1,1","coeff2"))[0])
        for coeff,n in (([1,0,1],0),([1,2,1],1),([1,0,-1],2)):
            self.assertEqual("VERIFIED",verify("real_root_count",coeff,str(n))[0])
        # A failed autonomous remainder consumes only that original, not mastery;
        # next fresh variant is independent of its factor and roots.
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite";store=Store(path);family="P19-C3"
            for u in ("old","new"):
                for stage in ("A","B"):
                    a=store.start(u,family,True)
                    self.assertTrue(store.submit(u,a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"])["accepted"])
            with patch("mm110_expansion_route.ACTIVE_BANK",BANK):
                old=store.start("old",family,True)
            self.assertEqual("P19-C3-C1-1",old["id"])
            self.assertEqual(old,Store(path).active("old"))
            result=store.submit("old",old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"])
            self.assertTrue(result["accepted"])
            self.assertEqual(result,Store(path).submit("old",old["attempt_id"],ANS[old["id"]],INDEX[old["id"]]["reason"]))
            new=store.start("new",family,True)
            self.assertEqual("P19-C3-C1-3",new["id"])
            wrong=ANS[new["id"]].copy();wrong[2]="0,1"
            self.assertFalse(store.submit("new",new["attempt_id"],wrong,INDEX[new["id"]]["reason"])["accepted"])
            self.assertEqual(0,store.progress("new",family)["autonomous_evidence"])
            new=store.start("new",family,True)
            self.assertEqual("P19-C3-C1-4",new["id"])
            self.assertTrue(store.submit("new",new["attempt_id"],ANS[new["id"]],INDEX[new["id"]]["reason"])["accepted"])
            self.assertEqual(1,store.progress("new",family)["autonomous_evidence"])
        print("MM110_P1916_REMAINDER_CONTRAST exact nonzero/zero residue; R/C; dependent/incompatible; pivots; union/intersection; fresh autonomy and historical replay",flush=True)

    def test_p1916_no_exact_autonomous_stimulus_reuse(self):
        from mm110_expansion_exam import BANK as exam_bank
        # Count exact (operation, stimulus) identities, excluding single scalar
        # checks and classification tokens which can legitimately recur.
        def keys(item):
            return {(op,json.dumps(s,sort_keys=True,ensure_ascii=False)) for op,s in item["checks"]
                    if op not in ("rational_equal","row4_exact","real_root_count","complex_defined","region_class","membership","union_membership")}
        for family in FAMILIES:
            guided=[i for i in ACTIVE_BANK if i["family"]==family and i["stage"] in ("A","B")]
            autonomous=[i for i in ACTIVE_BANK if i["family"]==family and i["stage"] in ("C1","C2","T")]
            exam=[i for i in exam_bank if i["family"]==family]
            for a in autonomous:
                for b in guided+exam:
                    self.assertFalse(keys(a)&keys(b),(a["id"],b["id"]))
        print("MM110_P1916_INDEPENDENCE no exact check-stimulus identity between guided/autonomous/exam in each family; not semantic certification",flush=True)

    def test_p1916_each_region_variant_covers_all_classes(self):
        from mm110_expansion_oracle import verify
        for item in (i for i in ACTIVE_BANK if i["family"]=="P19-S4" and i["stage"]=="C2"):
            classes=[]
            for j,((op,s),f,value) in enumerate(zip(item["checks"],item["fields"],ANS[item["id"]])):
                if op!="region_class":continue
                classes.append(value)
                for alternative in ("vacío","acotado","no acotado"):
                    expected="VERIFIED" if alternative==value else "REJECTED"
                    self.assertEqual(expected,verify(op,s,parse_field(alternative,f))[0])
            self.assertEqual({"vacío","acotado","no acotado"},set(classes))
            self.assertEqual(3,len(classes))
        print("MM110_P1916_REGION_SAMPLING each active C2 variant covers empty, bounded and unbounded; wrong classifications rejected",flush=True)

    def test_p1917_exhaustion_is_not_mastery(self):
        from mm110_expansion_foundations import check
        from test_mm110_expansion_foundations import ANSWERS
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite";store=Store(path)
            for family in FAMILIES:
                for exhausted_stage in ("C1","C2","T"):
                    u=family+exhausted_stage
                    for stage in ("A","B","C1","C2","T"):
                        if stage==exhausted_stage:break
                        a=store.start(u,family,True)
                        self.assertTrue(store.submit(u,a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"])["accepted"])
                    before=store.progress(u,family)
                    self.assertEqual(2,before["remaining_variants"])
                    used=[]
                    for remaining in (1,0):
                        a=store.start(u,family,True);used.append(a["id"])
                        self.assertEqual(a,Store(path).active(u))
                        wrong=(INDEX[a["id"]]["reason"]+1)%3
                        result=store.submit(u,a["attempt_id"],ANS[a["id"]],wrong)
                        self.assertFalse(result["accepted"]);self.assertFalse(result["eligible_evidence"])
                        self.assertEqual(result,Store(path).submit(u,a["attempt_id"],ANS[a["id"]],wrong))
                        self.assertEqual(remaining,store.progress(u,family)["remaining_variants"])
                    self.assertEqual(2,len(set(used)))
                    p=Store(path).progress(u,family)
                    self.assertTrue(p["exhausted"]);self.assertFalse(p["completed"])
                    self.assertEqual(exhausted_stage,p["stage"])
                    self.assertEqual(before["autonomous_evidence"],p["autonomous_evidence"])
                    self.assertIsNone(store.active(u))
                    with self.assertRaises(ValueError):store.start(u,family,True)
                    formative=family+"-1"
                    self.assertTrue(check(formative,ANSWERS[formative])["accepted"])
                    self.assertEqual(p,Store(path).progress(u,family))
        print("MM110_P1917_EXHAUSTION all 21 autonomous stages; two failed variants; replay, formative no credit and durable lock",flush=True)

    def test_p1918_normalized_independence(self):
        from fractions import Fraction as Q
        from mm110_expansion_exam import BANK as exam_bank
        from mm110_expansion_foundations import CASES
        def monic(values):
            a=tuple(map(Q,values));k=next((v for v in a if v),Q(1))
            return tuple(v/k for v in a)
        def rref(rows):
            a=[list(map(Q,row)) for row in rows];i=0
            for j in range(len(a[0])):
                p=next((k for k in range(i,len(a)) if a[k][j]),None)
                if p is None:continue
                a[i],a[p]=a[p],a[i];pivot=a[i][j]
                a[i]=[v/pivot for v in a[i]]
                for k in range(len(a)):
                    if k!=i:
                        scale=a[k][j];a[k]=[v-scale*w for v,w in zip(a[k],a[i])]
                i+=1
                if i==len(a):break
            return tuple(tuple(row) for row in a if any(row))
        def keys(item):
            result=set()
            for op,s in item["checks"]:
                if op in ("quadratic","polynomial"):
                    result.add(("polynomial",monic(s)))
                elif op in ("linear2","linear3","rows2","rows3","row_steps"):
                    result.add(("system",rref(s["rows"] if op=="row_steps" else s)))
                elif op=="complex":
                    operands=[tuple(map(Q,s[k])) for k in ("left","right")]
                    if s["op"] in ("add","mul"):operands.sort()
                    result.add(("complex",s["op"],tuple(operands)))
                elif op in ("intersection","intersection_interval"):
                    result.add(("intersection",tuple(map(Q,s["parabola"])),monic(s["line"])))
                    a,b,c=map(Q,s["parabola"]);u,v,w=map(Q,s["line"])
                    if v:result.add(("difference",monic((a,b+u/v,c-w/v))))
            return result
        # Regression witnesses: the original comparison missed these
        # algebraic identities (different input strings, equivalent structure).
        for a,b in (("P19-S1-C1-4","P19-S1-A-2"),("P19-S2-C2-2","P19-S2-B-2"),("P19-S3-C2-4","P19-S3-B-2")):
            self.assertTrue(keys(INDEX[a])&keys(INDEX[b]),(a,b))
            self.assertIn(a,RETIRED)
        # Include source equations from formative S3, not only persistent A/B.
        formative=[]
        for case in CASES:
            if case["op"] in ("intersection","tangent"):
                a,b,c,m,k=case["data"]
                formative.append({"id":case["id"],"family":case["family"],"stage":"F","checks":[("intersection",{"parabola":[a,b,c],"line":[-m,1,k]})]})
        for family in FAMILIES:
            local=[i for i in ACTIVE_BANK if i["family"]==family]
            other=[i for i in (*exam_bank,*formative) if i["family"]==family]
            autonomous=[i for i in local if i["stage"] in ("C1","C2","T")]
            for a in autonomous:
                for b in local+other:
                    if a["id"]!=b["id"]:
                        self.assertFalse(keys(a)&keys(b),(a["id"],b["id"]))
        print("MM110_P1918_NORMALIZED rational monic polynomial, RREF, commutative complex operands, line/difference fingerprints; active autonomous versus active routes/exam and S3 foundations; not full semantic equivalence",flush=True)

    def test_p1919_guided_diagnostics_do_not_leak_to_autonomy(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"db.sqlite")
            for family in FAMILIES:
                u=family
                for stage in ("A","B","C1"):
                    a=store.start(u,family,True);i=INDEX[a["id"]];values=ANS[a["id"]]
                    wrong=(i["reason"]+1)%3
                    r=store.submit(u,a["attempt_id"],values,wrong)
                    self.assertFalse(r["eligible_evidence"])
                    if stage in ("A","B"):
                        self.assertEqual(["CORRECT"]*len(values),r["guided_rows"])
                        self.assertTrue(r["review_reason"]);self.assertTrue(r["retry_same"])
                        self.assertEqual(a,store.active(u))
                        self.assertEqual(0,store.progress(u,family)["autonomous_evidence"])
                        result=store.submit(u,a["attempt_id"],values,i["reason"])
                        self.assertNotIn("guided_rows",result)
                        self.assertTrue(result["accepted"])
                    else:
                        self.assertNotIn("guided_rows",r);self.assertNotIn("review_reason",r)
                        self.assertFalse(r["accepted"]);self.assertIsNone(store.active(u))
            a=store.start("mixed","P19-S1",True);i=INDEX[a["id"]]
            wrong=["2,1,8;1,-1,1",ANS[a["id"]][1]]
            r=store.submit("mixed",a["attempt_id"],wrong,i["reason"])
            self.assertEqual(["REVIEW","CORRECT"],r["guided_rows"]);self.assertFalse(r["review_reason"])
            self.assertEqual(a,store.active("mixed"))
            malformed=store.submit("mixed",a["attempt_id"],["?",ANS[a["id"]][1]],i["reason"])
            self.assertEqual("FORMAT",malformed["status"]);self.assertNotIn("guided_rows",malformed)
            with patch("mm110_expansion_route.verify",return_value=("INCONCLUSIVE","UNSUPPORTED_OR_LIMIT")):
                uncertain=store.submit("mixed",a["attempt_id"],ANS[a["id"]],i["reason"])
            self.assertEqual("INCONCLUSIVE",uncertain["status"]);self.assertNotIn("guided_rows",uncertain)
            self.assertEqual(a,store.active("mixed"))
        print("MM110_P1919_GUIDED_DIAGNOSTICS 14 guided stages; field-level retry; no autonomy, format or inconclusive diagnostics; no credit",flush=True)
