"""Exact M3 formative experiments; independent substitution, filters and HTTP boundary."""
import sys,unittest
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_lab_equations import explore
from mm110_radical_checks import parse
import test_mm110_course as course_fixture

LINEAR=dict(mode="linear",a=11,b=-17,c=3,d=6,k=-5,operation="add",prediction="1")
QUADRATIC=dict(mode="quadratic",a=2,b=8,c=8,prediction="1")
RATIONAL=dict(mode="rational",r=17,s=-13,a=1,b=13,prediction="restricted")
HIGHER=dict(mode="higher",r=0,s=11,prediction="3")
RADICAL=dict(mode="radical",r=-11,s=17,t=5,prediction="1")
ABSOLUTE=dict(mode="absolute",a=7,b=19,k=0,prediction="1")
CONTEXT=dict(mode="context",fixed=17,rate=7,budget=83,prediction="0")

class EquationModels(unittest.TestCase):
    def test_linear_zero_scale_and_classification(self):
        for a,b,c,d in product(range(-3,4),repeat=4):
            count="all" if a==c and b==d else "0" if a==c else "1"
            for op,k in (("add",-3),("scale",-2),("scale",0)):
                r=explore(dict(LINEAR,a=a,b=b,c=c,d=d,operation=op,k=k,prediction=count))
                self.assertTrue(r["prediction_matches"])
                rows=dict(r["rows"])
                self.assertEqual("no" if op=="scale" and k==0 else "sí",rows["Operación reversible"])
                self.assertEqual("no" if op=="scale" and k==0 and count!="all" else "sí",rows["Mismo conjunto"])
                if count=="1":
                    x=Q(r["result"])
                    self.assertEqual(a*x+b,c*x+d)

    def test_quadratic_exact_roots_by_independent_oracle(self):
        from mm110_radical_checks import _add,_mul,_r
        for a,b,c in product(range(-5,6),repeat=3):
            if not a:continue
            D=b*b-4*a*c
            count=str(0 if D<0 else 1 if D==0 else 2)
            r=explore(dict(QUADRATIC,a=a,b=b,c=c,prediction=count))
            self.assertTrue(r["prediction_matches"])
            self.assertEqual(str(D),dict(r["rows"])["Discriminante b²−4ac"])
            if D>=0:
                roots=[parse(z) for z in r["result"].split("; ")]
                self.assertEqual(int(count),len({tuple(sorted(z.items())) for z in roots}))
                for x in roots:
                    self.assertEqual({},_add(_add(_mul(_r(a),_mul(x,x)),_mul(_r(b),x)),_r(c)))

    def test_rational_and_radical_filters(self):
        for r,s,a,b in product(range(-3,4),repeat=4):
            count=("restricted" if -s==b else "0") if a==1 else "0" if Q(s+b,1-a)==r else "1"
            out=explore(dict(RATIONAL,r=r,s=s,a=a,b=b,prediction=count))
            self.assertTrue(out["prediction_matches"])
            if count=="restricted":self.assertEqual("R excepto "+str(r),out["result"])
            if count=="1":
                x=Q(out["result"])
                self.assertNotEqual(r,x)
                self.assertEqual((x-r)*(x-s)/(x-r),a*x+b)
        for r,s,t in product(range(-4,5),repeat=3):
            good={x for x in {r,s} if x>=t}
            out=explore(dict(RADICAL,r=r,s=s,t=t,prediction=str(len(good))))
            self.assertTrue(out["prediction_matches"])
            self.assertEqual(good,{int(x) for x in out["result"].split("; ")} if good else set())

    def test_higher_absolute_context_and_invalid(self):
        from mm110_radical_checks import _mul,_r
        for r,s in product(range(-6,7),repeat=2):
            count=str(sum(0 if u<0 else 1 if u==0 else 2 for u in {r,s}))
            out=explore(dict(HIGHER,r=r,s=s,prediction=count))
            self.assertTrue(out["prediction_matches"])
            if count!="0":
                roots=[parse(x) for x in out["result"].split("; ")]
                self.assertEqual(int(count),len({tuple(sorted(x.items())) for x in roots}))
                for x in roots:self.assertIn(_mul(x,x),[_r(r),_r(s)])
        for a,b,k in product(range(-4,5),repeat=3):
            if not a:continue
            count=str(0 if k<0 else 1 if k==0 else 2)
            out=explore(dict(ABSOLUTE,a=a,b=b,k=k,prediction=count))
            self.assertTrue(out["prediction_matches"])
            if k>=0:
                roots={Q(x) for x in out["result"].split("; ")}
                self.assertEqual(int(count),len(roots))
                self.assertTrue(all(abs(a*x+b)==k for x in roots))
        self.assertEqual("vacío",explore(CONTEXT)["result"])
        self.assertEqual("10",explore(dict(CONTEXT,budget=87,prediction="1"))["result"])
        self.assertFalse(explore(dict(ABSOLUTE,prediction="2"))["prediction_matches"])
        for bad in (dict(LINEAR,operation="divide"),dict(QUADRATIC,a=0),dict(ABSOLUTE,a=0),
                    dict(CONTEXT,rate=0),dict(HIGHER,r=True),dict(RADICAL,r=25),
                    dict(RATIONAL,prediction="x"),dict(HIGHER,extra=1)):
            with self.subTest(bad=bad),self.assertRaises(ValueError):explore(bad)

class EquationLabHttp(unittest.TestCase):
    setUp=course_fixture.CourseTests.setUp
    req=course_fixture.CourseTests.req
    def test_no_credit_session_and_exam_isolation(self):
        path="/api/mm110/lab/equations"
        self.req(path,LINEAR,401)
        self.req("/api/mm110/session",{},201)
        before=self.req("/api/mm110/status")
        for case in (LINEAR,QUADRATIC,RATIONAL,HIGHER,RADICAL,ABSOLUTE,CONTEXT):
            self.assertEqual("FORMATIVE_ONLY_NO_CREDIT",self.req(path,case)["authority"])
        self.assertEqual(before,self.req("/api/mm110/status"))
        self.req(path,dict(QUADRATIC,a=0),400)
        token=next(c.value for c in self.jar if c.name=="mm110")
        u=self.server.course.m2.learner_for_token(token)
        self.server.course.f01.start_exam_set(u)
        self.req(path,LINEAR,403)
