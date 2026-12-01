"""F28 oracle regression: independently calculated outcomes, not answer keys."""
import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_polynomial_worker import verify_isolated

def spec(cs,domain="[0,50]",kind="integer",unit="unidades",connective="AND"):
    return json.dumps(dict(constraints=cs,domain=domain,kind=kind,unit=unit,connective=connective),ensure_ascii=False)

class ContextInequalityTests(unittest.TestCase):
    def verify(self,original,proof,answer,status="VERIFIED",reason=None):
        v=verify_isolated("context_inequality",original,proof,answer)
        self.assertEqual(v.status,status,v.reason)
        if reason:self.assertEqual(v.reason,reason)
    def test_budget_and_strict_integer_bound(self):
        for relation,answer in [("<=","0:8"),("<","0:7")]:
            s=spec(["13+7x"+relation+"69"])
            self.verify(s,s,answer)
        s=spec(["13+7x<69"])
        self.verify(s,s,"0:8","REJECTED","CONTEXT_SOLUTION_MISMATCH")
        self.verify(s,s,"0:7;8:8","REJECTED","CONTEXT_SOLUTION_MISMATCH")
    def test_exact_fractional_bounds_and_empty(self):
        for cs,domain,answer in [
            (["3x>7","2x<=13"],"[0,20]","3:6"),
            (["x>=-7/2","x<-1"],"[-10,10]","-3:-2"),
            (["x>1","x<2"],"[0,5]","vacio"),
            (["x<=10"],"(0,3)","1:2"),
            (["x>=3"],"[3,3]","3:3")]:
            s=spec(cs,domain)
            self.verify(s,s,answer)
    def test_continuous_tolerance_and_units(self):
        s=spec(["abs(x-7)<3/4"],"[0,20]","real","m")
        self.verify(s,s,"(25/4,31/4)")
        self.verify(s,s,"[25/4,31/4]","REJECTED","CONTEXT_SOLUTION_MISMATCH")
        self.verify(s,spec(["abs(x-7)<3/4"],"[0,20]","real","cm"),"(25/4,31/4)","REJECTED","CONTEXT_UNIT_MISMATCH")
        self.verify(s,spec(["abs(7-x)<3/4"],"[0,20]","real","m"),"(25/4,31/4)")
    def test_model_and_domain_not_inferred_from_answer(self):
        s=spec(["13+7x<=69"])
        self.verify(s,spec(["x<=8"]),"0:8","REJECTED","CONTEXT_MODEL_MISMATCH")
        self.verify(s,spec(["13+7x<=69"],"[0,8]"),"0:8","REJECTED","CONTEXT_DOMAIN_MISMATCH")
        self.verify(s,spec(["13+7x<=69"],kind="real"),"[0,8]","REJECTED","CONTEXT_DOMAIN_MISMATCH")
        self.verify(s,s,"0:7.9","REJECTED")
    def test_union_and_holes(self):
        s=spec(["x<3","x>5"],"[0,8]",connective="OR")
        self.verify(s,s,"0:2;6:8")
        self.verify(s,s,"0:8","REJECTED")
        t=spec(["x<3/2","x>3/2"],"[0,3]",connective="OR")
        self.verify(t,t,"0:3")
    def test_fail_closed(self):
        s=spec(["x^2<4"])
        self.verify(s,s,"0:1","INCONCLUSIVE")
        s=spec(["x>0"],"[0,inf)")
        self.verify(s,s,"0:9","INCONCLUSIVE")
        s=spec(["x<5"])
        self.verify(s,"{}","0:4","REJECTED")
        self.verify(s,s,"9:0","REJECTED")
