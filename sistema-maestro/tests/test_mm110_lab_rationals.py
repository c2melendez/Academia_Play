"""General M2 lab: independent exact contrasts, bounded inputs and native HTTP isolation."""
import sys,unittest
from fractions import Fraction as Q
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_lab_rationals import explore,root_parts
from mm110_radical_checks import parse
import test_mm110_course as course_fixture

CANCEL=dict(mode="cancel",r=17,s=-13,t=19,operation="reduce",point="17",prediction="17;19")
SUM=dict(mode="sum",r=17,s=-13,m=2,n=3,a=5,b=7,operation="subtract",point="3",prediction="-13;17")
COMPLEX=dict(mode="complex",r=17,a=5,b=-7,point="24",prediction="17;24")
ROOT_CASE=dict(mode="root",n=-432,index=3,prediction="-6;2")
DOMAIN=dict(mode="domain",a=-7,b=19,index=2,point="3",prediction="no")
CONJUGATE=dict(mode="conjugate",a=7,b=4,n=27,prediction="-11")

class RationalModels(unittest.TestCase):
    def test_cancel_original_domain_even_with_coincident_roots(self):
        for r,s,t in ((17,-13,19),(1,1,1),(-3,2,-3),(0,4,2)):
            for op,excluded in (("reduce",{r,t}),("multiply",{s,t}),("divide",{r,s,t})):
                for x in (-3,0,1,2,4,17,19):
                    with self.subTest(r=r,s=s,t=t,op=op,x=x):
                        out=explore(dict(CANCEL,r=r,s=s,t=t,operation=op,point=str(x),prediction=";".join(map(str,excluded))))
                        self.assertTrue(out["prediction_matches"])
                        self.assertEqual(excluded,{int(v) for v in out["excluded"]})
                        self.assertEqual(x not in excluded,out["defined"])
                        if x not in excluded:
                            expected={"reduce":lambda:Q(x-s,x-t),"multiply":lambda:Q(x-r,x-t),"divide":lambda:Q(x-t,x-s)}[op]()
                            self.assertEqual(expected,Q(out["value"]))
        self.assertFalse(explore(dict(CANCEL,prediction="19"))["prediction_matches"])

    def test_lcd_repeated_roots_zero_and_complex_divisor(self):
        for r,s in ((17,-13),(17,17),(-2,0)):
            for m in (1,2,3):
                for n in (1,2,3):
                    for a,b in ((5,-7),(1,1),(0,0)):
                        for op in ("add","subtract"):
                            x=3
                            out=explore(dict(SUM,r=r,s=s,m=m,n=n,a=a,b=b,operation=op,point=str(x),prediction=";".join(map(str,{r,s}))))
                            self.assertTrue(out["prediction_matches"])
                            self.assertEqual(Q(a,(x-r)**m)+(1 if op=="add" else -1)*Q(b,(x-s)**n),Q(out["value"]))
        zero=explore(dict(SUM,r=17,s=17,m=2,n=2,a=5,b=5,point="17",prediction="17"))
        self.assertEqual(("0",False,["17"]),(zero["result"],zero["defined"],zero["excluded"]))
        self.assertIn(["Multiplicidades del MCD","17: 2"],zero["rows"])
        for r,a,b in ((17,5,-7),(11,0,0),(11,5,5),(0,0,4)):
            for x in (0,3,6,11,17,24):
                excluded={r,r-b}
                out=explore(dict(COMPLEX,r=r,a=a,b=b,point=str(x),prediction=";".join(map(str,excluded))))
                self.assertEqual(x not in excluded,out["defined"])
                self.assertTrue(out["prediction_matches"])
                if x not in excluded:self.assertEqual((1+Q(a,x-r))/(1+Q(b,x-r)),Q(out["value"]))

    def test_radicals_domain_and_conjugate_exact_identity(self):
        for n in range(-1728,1729):
            for index in (2,3):
                parts=root_parts(n,index)
                if n<0 and index==2:
                    self.assertIsNone(parts)
                    continue
                a,b=parts
                self.assertEqual(n,a**index*b)
                self.assertTrue(all(b%(k**index) for k in range(2,43) if k**index<=b))
                if index==2:self.assertGreaterEqual(a,0)
        self.assertEqual("-6*cbrt(2)",explore(ROOT_CASE)["result"])
        self.assertTrue(explore(ROOT_CASE)["prediction_matches"])
        self.assertEqual("no real",explore(dict(ROOT_CASE,index=2,prediction="no real"))["result"])
        for a,b in ((0,0),(0,-1),(7,-19),(-7,19)):
            for index in (2,3):
                for x in ("-3","0","19/7","3"):
                    yes=index==3 or a*Q(x)+b>=0
                    out=explore(dict(DOMAIN,a=a,b=b,index=index,point=x,prediction="yes" if yes else "no"))
                    self.assertEqual(yes,out["defined"])
                    self.assertTrue(out["prediction_matches"])
        self.assertEqual("x ≤ 19/7",explore(DOMAIN)["result"])
        for a in range(-24,25):
            if not a:continue
            for b in range(-24,25):
                x=Q(-b,a)
                for index in (2,3):
                    out=explore(dict(DOMAIN,a=a,b=b,index=index,point=str(x),prediction="yes"))
                    self.assertTrue(out["prediction_matches"] and out["defined"])
                    self.assertEqual("radicando 0",out["value"])
        for n,b,a in ((27,4,7),(9,-3,7),(9,3,7),(0,0,0),(12,-2,0),(14,-3,-5),(2,0,7)):
            from math import isqrt
            k=isqrt(n);d=b+k if k*k==n else b*b-n
            out=explore(dict(CONJUGATE,n=n,b=b,a=a,prediction=str(d) if d else "no definido"))
            self.assertTrue(out["prediction_matches"])
            if not d:self.assertEqual("no definido",out["result"])
            else:self.assertEqual(parse(str(a)),parse("("+out["result"]+")*("+str(b)+"+sqrt("+str(n)+"))"))

    def test_invalid_inputs(self):
        for bad in (dict(CANCEL,r=True),dict(CANCEL,point="1/145"),dict(CANCEL,prediction="1/0"),
                    dict(CANCEL,operation="unknown"),dict(SUM,m=4),dict(SUM,extra=1),
                    dict(ROOT_CASE,index=4),dict(ROOT_CASE,prediction="bad"),dict(DOMAIN,prediction="maybe"),
                    dict(CONJUGATE,n=-1),dict(CONJUGATE,prediction="1/0")):
            with self.subTest(bad=bad),self.assertRaises(ValueError):explore(bad)

class RationalLabHttp(unittest.TestCase):
    setUp=course_fixture.CourseTests.setUp
    req=course_fixture.CourseTests.req
    def test_no_credit_session_and_exam_isolation(self):
        path="/api/mm110/lab/rationals"
        self.req(path,CANCEL,401)
        self.req("/api/mm110/session",{},201)
        before=self.req("/api/mm110/status")
        for case in (CANCEL,SUM,COMPLEX,ROOT_CASE,DOMAIN,CONJUGATE):
            self.assertEqual("FORMATIVE_ONLY_NO_CREDIT",self.req(path,case)["authority"])
        self.assertEqual(before,self.req("/api/mm110/status"))
        self.req(path,dict(SUM,m=4),400)
        token=next(c.value for c in self.jar if c.name=="mm110")
        u=self.server.course.m2.learner_for_token(token)
        self.server.course.f01.start_exam_set(u)
        self.req(path,CANCEL,403)
