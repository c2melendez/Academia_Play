"""Independent finite rational checks and actual HTTP isolation for M4 general lab."""
import sys,unittest
from pathlib import Path
from fractions import Fraction
from operator import lt,le,gt,ge
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_lab_inequalities import explore
import test_mm110_course as course_fixture

def payload(**kw):
    return dict({"a":-5,"b":17,"k":6,"relation":"<=","n":23,"d":5,"prediction":"interior"},**kw)

class ModelTests(unittest.TestCase):
    def test_exact_membership_boundaries(self):
        for a in (-7,-3,2,5):
            for b in (-4,0,9):
                for k in (-2,0,7):
                    for rel,compare in (("<",lt),("<=",le),(">",gt),(">=",ge)):
                        r=explore(payload(a=a,b=b,k=k,relation=rel))
                        c=Fraction(-b,a)
                        points=[Fraction(n,3) for n in range(-20,21)]
                        if k>=0:
                            radius=Fraction(k,abs(a))
                            points += [c-radius,c,c+radius]
                        for x in points:
                            def belongs(i):
                                l,h=i["lo"],i["hi"]
                                return (l is None or x>Fraction(l) or x==Fraction(l) and i["lc"]) and (h is None or x<Fraction(h) or x==Fraction(h) and i["hc"])
                            self.assertEqual(compare(abs(a*x+b),k),any(belongs(i) for i in r["intervals"]))
        self.assertEqual("[11/5,23/5]",explore(payload())["solution"])
        self.assertTrue(explore(payload())["point_satisfies"])
        self.assertEqual("(-inf,11/5) union (23/5,inf)",explore(payload(relation=">"))["solution"])
        self.assertFalse(explore(payload(relation=">"))["point_satisfies"])
        self.assertEqual("point",explore(payload(k=0))["region"])
        self.assertEqual("punctured",explore(payload(k=0,relation=">"))["region"])
        self.assertEqual("all",explore(payload(k=-1,relation=">="))["region"])
        self.assertEqual("empty",explore(payload(k=-1,relation="<"))["region"])
        self.assertFalse(explore(payload(prediction="empty"))["prediction_matches"])
    def test_default_and_complement_do_not_reuse_active_assessed_results(self):
        import json
        from mm110_interval_checks import parse
        bank=json.loads((ROOT/"docs/mm110/MM110_M4_F27_BANK.json").read_text(encoding="utf8"))
        for relation in ("<=",">"):
            result=parse(explore(payload(relation=relation))["solution"])
            for item in bank["items"]:
                if item["stage"] in ("C1","C2","T","E") and not item.get("retired_from_new_attempts"):
                    self.assertNotEqual(result,parse(item["expected"][1]),item["id"])
    def test_reject_invalid_fields(self):
        for data in (payload(a=0),payload(a=True),payload(k=25),payload(d=0),payload(n=145),payload(relation="="),payload(prediction=""),payload(extra=1)):
            with self.assertRaises(ValueError):explore(data)

# Reuse HTTP fixture without importing its entire test suite into discovery.
class LabHttpTests(unittest.TestCase):
    setUp=course_fixture.CourseTests.setUp
    req=course_fixture.CourseTests.req
    def test_session_progress_and_exam_boundary(self):
        path="/api/mm110/lab/inequalities"
        self.req(path,payload(),401)
        self.req("/api/mm110/session",{},201)
        before=self.req("/api/mm110/status")
        r=self.req(path,payload())
        self.assertEqual("FORMATIVE_ONLY_NO_CREDIT",r["authority"])
        self.assertEqual(before,self.req("/api/mm110/status"))
        self.req(path,payload(a=0),400)
        token=next(c.value for c in self.jar if c.name=="mm110")
        u=self.server.course.m2.learner_for_token(token)
        self.server.course.f01.start_exam_set(u)
        self.req(path,payload(),403)

class ExtendedModelTests(unittest.TestCase):
    def test_compound_direct_substitution(self):
        from mm110_interval_checks import parse
        for a,c in ((7,-5),(-3,2),(0,0),(0,3)):
            for rel,cmp in (("<",lt),("<=",le),(">",gt),(">=",ge)):
                for rel2,cmp2 in (("<",lt),(">=",ge)):
                    for op in ("and","or"):
                        for n in range(-12,13):
                            x=Fraction(n,3);v,w=cmp(a*x-19,0),cmp2(c*x+23,0)
                            expected=v and w if op=="and" else v or w
                            data=dict(mode="compound",a=a,b=-19,c=c,e=23,relation=rel,relation2=rel2,connector=op,n=n,d=3,prediction="yes")
                            result=explore(data)
                            self.assertEqual("yes" if expected else "no",result["actual"])
                            self.assertEqual(expected,any((i.lo is None or x>i.lo or x==i.lo and i.lc) and (i.hi is None or x<i.hi or x==i.hi and i.hc) for i in parse(result["solution"])))
    def test_sign_and_original_domain(self):
        from mm110_interval_checks import parse
        for r,s,t in ((7,-9,-3),(2,-4,2),(2,2,2),(1,-1,-1)):
            for m in (1,2):
                for q in (0,1,2):
                    for sign in (-1,1):
                        for rel,cmp in (("<",lt),("<=",le),(">",gt),(">=",ge)):
                            for n in range(-10,11):
                                x=Fraction(n,1)
                                data=dict(mode="sign",r=r,s=s,t=t,m=m,q=q,leading=sign,relation=rel,n=n,d=1,prediction="yes")
                                result=explore(data)
                                undefined=q and x==t
                                expected=False if undefined else cmp(sign*(x-r)**m*(x-s)/((x-t)**q if q else 1),0)
                                self.assertEqual("undefined" if undefined else "yes" if expected else "no",result["actual"])
                                self.assertEqual(expected,any((i.lo is None or x>i.lo or x==i.lo and i.lc) and (i.hi is None or x<i.hi or x==i.hi and i.hc) for i in parse(result["solution"])))
        data=dict(mode="sign",r=7,s=-9,t=7,m=2,q=1,leading=1,relation=">=",n=7,d=1,prediction="undefined")
        self.assertTrue(explore(data)["prediction_matches"])
        self.assertEqual("undefined",explore(data)["actual"])
        for bad in (dict(data,q=3),dict(data,m=True),dict(data,extra=1),dict(data,d=0)):
            with self.assertRaises(ValueError):explore(bad)

class ContextModelTests(unittest.TestCase):
    def test_real_and_integer_projection(self):
        from mm110_interval_checks import parse
        default=dict(mode="context",rate=11,base=2,lower=48,upper=53,cap=9,lower_rel=">",upper_rel="<",connector="and",kind="real",n=9,d=2,prediction="yes")
        r=explore(default)
        self.assertEqual("(46/11,51/11)",r["solution"])
        self.assertTrue(r["prediction_matches"])
        self.assertEqual(0,r["integer_count"])
        self.assertEqual("vacio",explore(dict(default,kind="integer"))["solution"])
        for rate,base,lower,upper,cap in ((11,2,48,53,9),(5,1,16,21,8),(3,0,7,2,4),(2,4,4,4,0)):
            for lr,cmp in ((">",gt),(">=",ge)):
                for ur,cmp2 in (("<",lt),("<=",le)):
                    for connector in ("and","or"):
                        for kind in ("real","integer"):
                            for n in range(-2,29):
                                x=Fraction(n,3);v=base+rate*x
                                a,b=cmp(v,lower),cmp2(v,upper)
                                expected=0<=x<=cap and (a and b if connector=="and" else a or b) and (kind=="real" or x.denominator==1)
                                data=dict(default,rate=rate,base=base,lower=lower,upper=upper,cap=cap,lower_rel=lr,upper_rel=ur,connector=connector,kind=kind,n=n,d=3)
                                result=explore(data)
                                self.assertEqual("yes" if expected else "no",result["actual"])
                                parts=[i for i in result["intervals"] if (i["lo"] is None or x>Fraction(i["lo"]) or x==Fraction(i["lo"]) and i["lc"]) and (i["hi"] is None or x<Fraction(i["hi"]) or x==Fraction(i["hi"]) and i["hc"])]
                                self.assertEqual(expected,bool(parts))
        points=explore(dict(default,lower=24,upper=57,lower_rel=">=",upper_rel="<=",kind="integer"))
        self.assertEqual("{2, 3, 4, 5}",points["solution"])
        self.assertEqual(4,points["integer_count"])
        self.assertTrue(all(i["lo"]==i["hi"] and i["lc"] and i["hc"] for i in points["intervals"]))
        for bad in (dict(default,rate=0),dict(default,cap=25),dict(default,kind="anything"),dict(default,prediction="undefined"),dict(default,base=True)):
            with self.assertRaises(ValueError):explore(bad)
    def test_sign_table_and_critical_types(self):
        base=dict(mode="sign",r=7,s=-9,t=7,m=2,q=1,leading=1,relation=">=",n=7,d=1,prediction="undefined")
        r=explore(base)
        self.assertEqual([{"x":"-9","kind":"cero admisible"},{"x":"7","kind":"hueco"}],r["critical_points"])
        self.assertEqual(["+","−","+"],[i["sign"] for i in r["sign_cells"]])
        self.assertEqual("polo",explore(dict(base,t=-3))["critical_points"][1]["kind"])
