"""Bounded algebra models: independent exact fixtures and native HTTP boundary."""
import sys, unittest
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_lab_algebra import explore
import test_mm110_course as course_fixture

DIST=dict(mode="distribution",a=["-3/2"],b=["5","-2"],direction="expand",prediction=["-15/2","3"])
SUM=dict(mode="sum",a=["5/3","-7","9"],b=["-2/3","7","-9"],operation="add",prediction=["1"])
PRODUCT=dict(mode="product",a=["5","-3/2"],b=["7/3","4"],point="2",prediction=["35/3","33/2","-6"])
FACTOR=dict(mode="factor",a=PRODUCT["a"],b=PRODUCT["b"],target=PRODUCT["prediction"],point="2",prediction="yes")
DIVISION=dict(mode="division",a=PRODUCT["a"],b=PRODUCT["b"],target=PRODUCT["prediction"],remainder=["0"],prediction="yes")

class AlgebraModels(unittest.TestCase):
    def test_f01_distribution_and_inverse_boundaries(self):
        r=explore(DIST)
        self.assertEqual("3*x-15/2",r["result"])
        self.assertEqual("-3/2*(-2*x+5) = 3*x-15/2",r["distribution_identity"])
        self.assertTrue(r["prediction_matches"])
        for k in (Fraction(-7,12),Fraction(-3,2),Fraction(0),Fraction(1,12),Fraction(47)):
            for c,d in ((Fraction(0),Fraction(0)),(Fraction(1,12),Fraction(-1,12)),(Fraction(5),Fraction(-2))):
                given=list(map(str,(c,d)))
                expand=dict(DIST,a=[str(k)],b=given,prediction=list(map(str,(k*c,k*d))))
                self.assertTrue(explore(expand)["prediction_matches"])
                if k:
                    recover=dict(DIST,a=[str(k)],b=given,direction="recover",prediction=list(map(str,(c/k,d/k))))
                    self.assertTrue(explore(recover)["prediction_matches"])
                else:
                    with self.assertRaises(ValueError):explore(dict(DIST,a=["0"],direction="recover"))
        self.assertFalse(explore(dict(DIST,prediction=["-15/2","-3"]))["prediction_matches"])
        self.assertTrue(explore(dict(DIST,a=["47"],b=["1/12"],direction="recover",prediction=["1/564"]))["prediction_matches"])
        self.assertTrue(explore(dict(DIST,a=["47"],b=["1/144"],direction="recover",prediction=["1/6768"]))["prediction_matches"])
        self.assertTrue(explore(dict(DIST,a=["48"],b=["2304","-2304"],direction="recover",prediction=["48","-48"]))["prediction_matches"])
        for value in ("2305","1/145","1/5"):
            with self.assertRaises(ValueError):explore(dict(DIST,b=[value],direction="recover"))
        for bad in (dict(DIST,a=["1","1"]),dict(DIST,b=["1","2","3"]),dict(DIST,direction="other"),
                    dict(DIST,prediction=["1/6913"]),dict(DIST,extra=1)):
            with self.assertRaises(ValueError):explore(bad)

    def test_grouping_zero_and_sign(self):
        r=explore(SUM)
        self.assertEqual(("1",0,True),(r["result"],r["degree"],r["prediction_matches"]))
        self.assertEqual([[2,"9","-9","0"],[1,"-7","7","0"],[0,"5/3","-2/3","1"]],r["rows"])
        r=explore(dict(SUM,b=SUM["a"],operation="subtract",prediction=["0"]))
        self.assertEqual(("0",None,True),(r["result"],r["degree"],r["prediction_matches"]))
        self.assertFalse(explore(dict(SUM,prediction=["0"]))["prediction_matches"])

    def test_products_and_area_exact(self):
        r=explore(PRODUCT)
        self.assertEqual("-6*x^2+33/2*x+35/3",r["result"])
        self.assertTrue(r["prediction_matches"])
        self.assertEqual([["-6*x^2","-7/2*x"],["20*x","35/3"]],r["product_grid"]["cells"])
        self.assertEqual(dict(x="2",a="2",b="31/3",product="62/3",physical_area=True),r["sample"])
        self.assertFalse(explore(dict(PRODUCT,point="4"))["sample"]["physical_area"])
        for a in (-3,-1,0,2,5):
            for b in (-4,0,3):
                for c in (-2,0,4):
                    for d in (-5,0,2):
                        with self.subTest(a=a,b=b,c=c,d=d):
                            r=explore(dict(PRODUCT,a=[str(a),str(b)],b=[str(c),str(d)],point="1/2",
                                           prediction=[str(a*c),str(a*d+b*c),str(b*d)]))
                            self.assertTrue(r["prediction_matches"])
                            self.assertEqual((a+Fraction(b,2))*(c+Fraction(d,2)),Fraction(r["sample"]["product"]))

    def test_factor_and_division_boundaries(self):
        self.assertTrue(explore(FACTOR)["identity_matches"])
        self.assertFalse(explore(dict(FACTOR,target=["0","1"]))["identity_matches"])
        self.assertTrue(explore(dict(FACTOR,target=["0","1"],prediction="no"))["prediction_matches"])
        self.assertTrue(explore(DIVISION)["prediction_matches"])
        r=explore(dict(DIVISION,target=["35/3","35/2","-6"],remainder=["0","1"],prediction="no"))
        self.assertTrue(r["identity_matches"])
        self.assertFalse(r["remainder_degree_valid"])
        self.assertTrue(r["prediction_matches"])
        self.assertFalse(explore(dict(DIVISION,remainder=["1"]))["identity_matches"])

    def test_dividend_degree_matches_admitted_product(self):
        case=dict(DIVISION,a=["1","0","1"],b=["1","0","0","0","1"],
                  target=["1","0","1","0","1","0","1"],remainder=["0"])
        r=explore(case)
        self.assertEqual("x^6+x^4+x^2+1",r["result"])
        self.assertTrue(r["prediction_matches"])
        self.assertTrue(r["remainder_degree_valid"])
        self.assertFalse(explore(dict(case,target=["1","0","1","0","1"]))["identity_matches"])

    def test_invalid_model_fields(self):
        for bad in (dict(PRODUCT,a=["1/0"]),dict(PRODUCT,a=["1/5"]),dict(PRODUCT,a=["49"]),
                    dict(PRODUCT,prediction="yes"),dict(PRODUCT,extra=1),dict(DIVISION,a=["0"]),
                    dict(FACTOR,target=["0"]),dict(PRODUCT,point=True),dict(PRODUCT,a=["1"]*4)):
            with self.assertRaises(ValueError):explore(bad)

class AlgebraHttp(unittest.TestCase):
    setUp=course_fixture.CourseTests.setUp
    req=course_fixture.CourseTests.req
    def test_no_credit_session_and_exam_isolation(self):
        path="/api/mm110/lab/algebra"
        self.req(path,SUM,401)
        self.req("/api/mm110/session",{},201)
        before=self.req("/api/mm110/status")
        for case in (DIST,SUM,PRODUCT,FACTOR,DIVISION):
            self.assertEqual("FORMATIVE_ONLY_NO_CREDIT",self.req(path,case)["authority"])
        self.assertEqual(before,self.req("/api/mm110/status"))
        self.req(path,dict(DIVISION,a=["0"]),400)
        token=next(c.value for c in self.jar if c.name=="mm110")
        u=self.server.course.m2.learner_for_token(token)
        self.server.course.f01.start_exam_set(u)
        self.req(path,SUM,403)
        self.req(path,DIST,403)
