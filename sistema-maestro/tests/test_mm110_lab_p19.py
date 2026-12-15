"""Exact P19 experimental models and native HTTP access; no assessment credit."""
import sys,unittest
from itertools import product
from fractions import Fraction as Q
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_lab_p19 import explore
import test_mm110_course as course_fixture

def case(mode,p,pred):
    return dict(mode=mode,parameters=p,prediction=pred)

COMPLEX=case("complex",dict(a=3,b=-2,c=1,d=2,operation="div"),"-1/5;-8/5")
QUAD=case("quadratic",dict(a=2,b=-4,c=10),"0")
FACTOR=case("factor",dict(a=2,b=3,r=2,m=2),"4;3")
LINEAR2=case("linear2",dict(rows=[[2,1,7],[1,-1,2]]),"unique")
LINEAR3=case("linear3",dict(rows=[[1,1,1,6],[2,-1,1,3],[1,2,-1,2]]),"unique")
INTER=case("intersection",dict(a=1,b=0,c=-4,u=-1,v=1,w=2),"2")
REGION=case("region",dict(rows=[[1,0,0,">="],[0,1,0,">"],[1,1,5,"<="]],point=[2,3]),"bounded;yes")

class P19Models(unittest.TestCase):
    def check(self,mode,p,pred):
        r=explore(case(mode,p,pred))
        self.assertTrue(r["prediction_matches"],(mode,p,pred,r))
        self.assertEqual("FORMATIVE_ONLY_NO_CREDIT",r["authority"])
        return r

    def test_complex_operations_and_zero_divisor(self):
        for a,b,c,d in product(range(-2,3),repeat=4):
            for op in ("add","sub","mul","div"):
                if op=="add":v=(a+c,b+d)
                elif op=="sub":v=(a-c,b-d)
                elif op=="mul":v=(a*c-b*d,a*d+b*c)
                elif c or d:v=(Q(a*c+b*d,c*c+d*d),Q(b*c-a*d,c*c+d*d))
                else:v=None
                r=self.check("complex",dict(a=a,b=b,c=c,d=d,operation=op),"no definido" if v is None else ";".join(map(str,v)))
                if v is None:self.assertEqual("no definido",r["result"])
                else:self.assertEqual(tuple(v),tuple(Q(dict(r["rows"])[k]) for k in ("Parte real","Parte imaginaria")))
        self.assertFalse(explore(dict(COMPLEX,prediction="1/5;8/5"))["prediction_matches"])

    def test_quadratics_and_multiplicities(self):
        for a,b,c in product(range(-4,5),repeat=3):
            if not a:continue
            D=b*b-4*a*c
            r=self.check("quadratic",dict(a=a,b=b,c=c),str(0 if D<0 else 1 if D==0 else 2))
            rows=dict(r["rows"])
            self.assertEqual(str(D),rows["Discriminante"])
            self.assertEqual("1" if D==0 else "2",rows["Raíces distintas en C"])
        self.assertEqual("1-2*i; 1+2*i",explore(QUAD)["result"])
        for a,b,r in product(range(-2,3),repeat=3):
            for m in range(3):
                k=len({(a,b),(a,-b)}|({(r,0)} if m else set()))
                out=self.check("factor",dict(a=a,b=b,r=r,m=m),f"{m+2};{k}")
                self.assertEqual(str(m+2),dict(out["rows"])["Grado"])
        self.assertEqual("2 (m=4)",self.check("factor",dict(a=2,b=0,r=2,m=2),"4;1")["result"])

    def test_linear_exact_points_dependency_and_inconsistency(self):
        for a,b,c,d,h,k in product(range(-1,2),repeat=6):
            rows=[[a,b,c],[d,h,k]];det=a*h-b*d
            if det:category="unique"
            elif (not a and not b and c) or (not d and not h and k) or a*k!=c*d or b*k!=c*h:category="empty"
            else:category="infinite"
            out=self.check("linear2",dict(rows=rows),category)
            if det:
                want=(Q(c*h-b*k,det),Q(a*k-c*d,det))
                self.assertEqual("("+", ".join(map(str,want))+")",dict(out["rows"])["Punto particular"])
        self.assertEqual("(1, 2, 3)",dict(explore(LINEAR3)["rows"])["Punto particular"])
        for rows,pred in (([[1,1,1,6],[1,1,1,6],[0,0,0,0]],"infinite"),([[1,1,1,6],[1,1,1,7],[0,0,0,0]],"empty"),([[0,1,0,2],[1,0,0,1],[0,0,1,3]],"unique")):
            self.check("linear3",dict(rows=rows),pred)

    def test_intersection_and_strict_regions(self):
        for a,b,c,u,v,w in product(range(-1,2),repeat=6):
            if not a or not (u or v):continue
            D=(v*b+u)**2-4*v*a*(v*c-w)
            self.check("intersection",dict(a=a,b=b,c=c,u=u,v=v,w=w),str(1 if not v else 0 if D<0 else 1 if D==0 else 2))
        self.assertEqual("(-2, 0); (3, 5)",explore(INTER)["result"])
        for low,high in product((">",">="),("<","<=")):
            rows=[[1,0,2,low],[1,0,2,high]]
            self.check("region",dict(rows=rows,point=[2,0]),"unbounded;yes" if low==">=" and high=="<=" else "empty;no")
        out=self.check("region",dict(rows=REGION["parameters"]["rows"],point=[5,0]),"bounded;no")
        self.assertFalse(out["region"]["belongs"])

    def test_invalid_fields_and_limits(self):
        for bad in (case("complex",dict(a=True,b=0,c=0,d=0,operation="add"),"0;0"),
                    case("quadratic",dict(a=0,b=1,c=2),"1"),
                    case("factor",dict(a=0,b=0,r=1,m=3),"5;2"),
                    case("linear2",dict(rows=[[1,2,3]]),"unique"),
                    case("intersection",dict(a=1,b=0,c=0,u=0,v=0,w=1),"0"),
                    case("region",dict(rows=[[1,0,0,"="],[0,1,0,">"]],point=[0,0]),"empty;no"),
                    case("complex",dict(a=13,b=0,c=1,d=0,operation="mul"),"13;0"),
                    dict(COMPLEX,extra=1)):
            with self.subTest(bad=bad),self.assertRaises(ValueError):explore(bad)

class P19LabHttp(unittest.TestCase):
    setUp=course_fixture.CourseTests.setUp
    req=course_fixture.CourseTests.req
    def test_session_no_credit_and_active_boundary(self):
        path="/api/mm110/lab/p19"
        self.req(path,COMPLEX,401)
        self.req("/api/mm110/session",{},201)
        before=self.req("/api/mm110/status")
        for c in (COMPLEX,QUAD,FACTOR,LINEAR2,LINEAR3,INTER,REGION):
            r=self.req(path,c)
            self.assertTrue(r["prediction_matches"])
            self.assertEqual("FORMATIVE_ONLY_NO_CREDIT",r["authority"])
        self.req(path,case("quadratic",dict(a=0,b=1,c=2),"1"),400)
        for slug in ("complejos","sistemas"):
            with self.opener.open(self.url+"/laboratorio-"+slug) as res:
                self.assertEqual(200,res.status)
                self.assertIn(b'data-lab-authority="FORMATIVE_ONLY_NO_CREDIT"',res.read())
        self.assertEqual(before,self.req("/api/mm110/status"))
        token=next(c.value for c in self.jar if c.name=="mm110")
        u=self.server.course.m2.learner_for_token(token)
        self.server.course.f01.start_exam_set(u)
        self.req(path,COMPLEX,403)
        with self.opener.open(self.url+"/laboratorio-sistemas") as res:
            self.assertEqual(self.url+"/",res.geturl())
