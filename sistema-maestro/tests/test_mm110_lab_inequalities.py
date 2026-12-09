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
