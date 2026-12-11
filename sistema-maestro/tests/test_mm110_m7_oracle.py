"""Independent M7 boundary fixtures and bank checks against isolated oracle."""
import sys,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m7_assess import POOLS,ALL_INDEX,assess
from mm110_polygraph_checks import verify
from mm110_polynomial_worker import verify_isolated

CASES=[
("vertex","2*x^2-12*x+10","2*(x-3)^2-8","3,-8|3|[-8,inf)","VERIFIED"),
("vertex","2*x^2-12*x+10","2*x^2-12*x+10","3,-8|3|[-8,inf)","REJECTED"),
("quad_interval","x^2|(-2,2]","0,0","[0,4]","VERIFIED"),
("quad_interval","x^2|(-2,2)","0,0","[0,4]","REJECTED"),
("quad_zeros","x^2-3","12","-sqrt(3);sqrt(3)","VERIFIED"),
("quad_zeros","x^2+1","-4","vacio","VERIFIED"),
("end","-2*x^5+x","5,-2","+-|4","VERIFIED"),
("end","-2*x^5+x","5,-2","+-|5","REJECTED"),
("constant","x-x","indefinido","0","VERIFIED"),
("multiplicity","(x+2)^2*(x-1)^3|x+2;x+2;x-1;x-1;x-1","(x+2)^2*(x-1)^3","-2:2;1:3","VERIFIED"),
("multiplicity","x^2+1|x^2+1","x^2+1","vacio","VERIFIED"),
("multiplicity","x^3-2|x^3-2","x^3-2","vacio","INCONCLUSIVE"),
("candidates","2*x^2-5*x+2","-2,-1,-1/2,1/2,1,2","1/2,2","VERIFIED"),
("residue","x^2-4|2","0","si","VERIFIED"),
("poly_sign","x;x-2;x-2","0:1;2:2","(0,2) union (2,inf)|(-inf,0)","VERIFIED"),
("poly_sign","x;x-2;x-2","0:1;2:2","(0,inf)|(-inf,0)","REJECTED"),
("ivt","x^2-4|-3,3","5,5","no","VERIFIED"),
("rational_structure","x-1;x-1|x-1;x+2","(-inf,-2) union (-2,1) union (1,inf)","1,0|-2|vacio|-1/2","VERIFIED"),
("rational_structure","x-1;x-1|x-1;x+2","(-inf,-2) union (-2,inf)","1,0|-2|vacio|-1/2","REJECTED"),
("asymptote","x^2+1|x-1","x+1|2","x+1|1:-+","VERIFIED"),
("asymptote","2x^2+3x+7|x-5","2x+13|72","2x+13|5:-+","VERIFIED"),
("asymptote","2x^2+3x+7|x-5","2x+13|72","2x+13|5:+-","REJECTED"),
("asymptote","1|x;x","0|1","0|0:-+","REJECTED"),
("asymptote","x;x;x|x-1","x^2+x+1|1","ninguna|1:-+","VERIFIED"),
("rational_sign","x-2|x-2;x+1","(-inf,-1) union (-1,2) union (2,inf)","(-1,2) union (2,inf)|(-inf,-1)","VERIFIED"),
("crossing","x|x-1;x+1","0|x","[0,0]","VERIFIED"),
("crossing","x-2|x-2;x+1","0|x-2","[2,2]","REJECTED"),
("crossing","x^2+1|x-2;x+2;x+3","0|x^2+1","vacio","VERIFIED"),
("cost","60|3|1,10,20|piezas|L/pieza","(60+3*x)/x|1,10,20|piezas|L/pieza","20,6","VERIFIED"),
("area","-x^2+6*x|[0,2)|m|m2","-x^2+6*x|[0,2)|m|m2","ninguno","VERIFIED"),
("area","-x^2+6*x|[0,2)|m|m2","-x^2+6*x|[0,2)|m|m2","2,8","REJECTED"),
("end","x^9","9,1","-+|8","INCONCLUSIVE"),
]
class PolyGraphOracle(unittest.TestCase):
    def test_p1410_contextual_transfer_independent_fixtures(self):
        # Independently derived exact answers and two plausible mathematical errors per task.
        cases=[
            ("m7-f44-t-5","construct_quadratic","-3*x^2+12*x+4","R|(-inf,16]","-3,2,16","R|[16,inf)","3,2,16"),
            ("m7-f45-t-3","end","(x^2+2)^3-x^6-6*x^4-15*x^2+1","2,-3","--|1","6,1","++|1"),
            ("m7-f46-t-3","candidates","6*x^3-7*x^2-3*x","-3,-3/2,-1,-1/2,-1/3,-1/6,0,1/6,1/3,1/2,1,3/2,3","-1/3,0,3/2","-3,-3/2,-1,-1/2,-1/3,-1/6,1/6,1/3,1/2,1,3/2,3","0,3/2"),
            ("m7-f47-t-6","construct_poly","-3,2,5,1,90","+-|(-inf,-3) union (-3,5)|(5,inf)","-2,-3,2,5,1","-+|(-inf,-3) union (-3,5)|(5,inf)","2,-3,2,5,1"),
            ("m7-f48-t-3","rational_structure","x-7;x-7;x+5|x-7;x+2;x+2","(-inf,-2) union (-2,7) union (7,inf)","7,0|-2|-5|-35/4","(-inf,-2) union (-2,inf)","7,1|-2|-5|-35/4"),
            ("m7-f49-t-3","asymptote","3*x^2-4*x+11|x+3","3*x-13|50","3*x-13|-3:-+","3*x-13|49","3*x-13|-3:+-"),
            ("m7-f50-t-6","construct_rational","-2,-4,3,2","(-inf,2) union (2,3) union (3,inf)|12|+-|(-4,2) union (2,3)|(-inf,-4) union (3,inf)","-2,-4,3,2","(-inf,2) union (2,3) union (3,inf)|0|+-|(-4,2) union (2,3)|(-inf,-4) union (3,inf)","2,-4,3,2"),
            ("m7-f51-t-3","cost","84|5|4,6,12,21|piezas|L/pieza","(84+5*x)/x|4,6,12,21|piezas|L/pieza","21,9","(84+5*x)/x|4,6,12|piezas|L/pieza","12,12"),
        ]
        for ident,op,stim,p,z,wrong_p,wrong_z in cases:
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                self.assertEqual((op,stim,[p,z]),(item["operation"],item["stimulus"],item["expected"]))
                for step,solution,status in ((p,z,"VERIFIED"),(wrong_p,z,"REJECTED"),(p,wrong_z,"REJECTED")):
                    self.assertEqual(status,verify(op,stim,step,solution).status)
                    self.assertEqual(status,verify_isolated("polygraph",op,stim,step,solution).status)
    def test_independent_boundaries(self):
        for op,stim,p,z,wanted in CASES:
            with self.subTest(op=op,stim=stim,p=p,z=z):
                self.assertEqual(wanted,verify(op,stim,p,z).status)
                self.assertEqual(wanted,verify_isolated("polygraph",op,stim,p,z).status)
    def test_f46_exhaustive_candidates_and_real_distinction(self):
        cases=[
            ("4*x^3-x","0,-1,1,-1/2,1/2,-1/4,1/4","0,-1/2,1/2"),
            ("9*x^2-6*x+1","-1,1,-1/3,1/3,-1/9,1/9","1/3"),
            ("3*x^2-7","-1,1,-7,7,-1/3,1/3,-7/3,7/3","vacio"),
            ("2*x^2+5","-1,1,-5,5,-1/2,1/2,-5/2,5/2","vacio"),
            # Rational coefficient normalization and nonzero common factor.
            ("3/2*x^2-3/2","-1,1","-1,1"),
            ("6*x^2","0","0"),
        ]
        for stim,p,z in cases:
            with self.subTest(stim=stim):
                for step,sol,want in ((p,z,"VERIFIED"),(p+",99",z,"REJECTED"),(p,"99","REJECTED")):
                    self.assertEqual(want,verify("candidates",stim,step,sol).status)
                    self.assertEqual(want,verify_isolated("polygraph","candidates",stim,step,sol).status)

    def test_construct_quadratic_rejects_same_vertex_wrong_width(self):
        stim="3*x^2+12*x+7"
        for p,z,want in [
            ("R|[-5,inf)","3,-2,-5","VERIFIED"),
            ("R|[-5,inf)","6,-2,-5","REJECTED"),
            ("R|[-5,inf)","-3,-2,-5","REJECTED"),
            ("R|[-5,inf)","0,-2,-5","REJECTED"),
            ("R|(-5,inf)","3,-2,-5","REJECTED"),
            ("[-2,inf)|[-5,inf)","3,-2,-5","REJECTED"),
            ("R|(-inf,3]","-1/2,1,3","REJECTED"),
        ]:
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify("construct_quadratic",stim,p,z).status)
                self.assertEqual(want,verify_isolated("polygraph","construct_quadratic",stim,p,z).status)
        self.assertEqual("VERIFIED",verify("construct_quadratic","-1/2*x^2+x+5/2","R|(-inf,3]","-1/2,1,3").status)

    def test_exact_poly_rational_construction(self):
        for ident,wrong in [("m7-f47-c2-graph-1","2,-2,1,3,2"),("m7-f47-c2-graph-2","1/2,-3,1,2,3"),("m7-f50-c2-graph-1","3,4,-1,2"),("m7-f50-c2-graph-2","-2,1,-2,4")]:
            i=ALL_INDEX[ident];p,z=i["expected"]
            self.assertEqual("VERIFIED",verify(i["operation"],i["stimulus"],p,z).status)
            self.assertEqual("VERIFIED",verify_isolated("polygraph",i["operation"],i["stimulus"],p,z).status)
            self.assertEqual("REJECTED",verify(i["operation"],i["stimulus"],p,wrong).status)
        i=ALL_INDEX["m7-f50-c2-graph-1"];p,z=i["expected"]
        self.assertEqual("REJECTED",verify(i["operation"],i["stimulus"],p.replace("(-inf,-1) union (-1,2) union (2,inf)","(-inf,2) union (2,inf)",1),z).status)
        self.assertEqual("REJECTED",verify(i["operation"],i["stimulus"],p.replace("|5|+-|","|5|-+|"),z).status)

    def test_bank_and_negative_submissions(self):
        self.assertEqual(139,len(ALL_INDEX));self.assertEqual(8,len(POOLS))
        for f,pool in POOLS.items():
            skills={}
            for i in pool:
                p,z=i["expected"]
                with self.subTest(id=i["id"]):
                    v=assess(i["id"],z,0,p)
                    self.assertTrue(v.get("accepted"),v)
                    if i.get("coverage_only"):
                        self.assertFalse(v["eligible_evidence"])
                    self.assertFalse(assess(i["id"],z,1,p).get("accepted",False))
                    self.assertFalse(assess(i["id"],"invalid",0,p).get("accepted",False))
                if i["subskill"]:skills.setdefault(i["subskill"],set()).add((i["operation"],i["stimulus"]))
            self.assertEqual(4 if f in ("F44","F47","F50") else 3,len(skills));self.assertTrue(all(len(x)>=2 for x in skills.values()))
            self.assertEqual(3,sum(i["stage"]=="E" and not i.get("retired_from_new_attempts") for i in pool))
            self.assertEqual(len(pool),len({(i["operation"],i["stimulus"]) for i in pool}))
    def test_fault_injection(self):
        with patch("mm110_polynomial_worker.subprocess.run",side_effect=subprocess.TimeoutExpired("worker",1)):
            self.assertEqual("INCONCLUSIVE",verify_isolated("polygraph","end","x^2","2,1","++|1").status)
            self.assertEqual({"status":"RETRY"},assess("m7-f44-a-1","2,-3|2|[-3,inf)",0,"(x-2)^2-3"))
        with patch("mm110_polynomial_worker.subprocess.run",return_value=subprocess.CompletedProcess([],0,'["VERIFIED","BOGUS"]','')):
            self.assertEqual("INCONCLUSIVE",verify_isolated("polygraph","end","x^2","2,1","++|1").status)

    def test_independent_cross_family_replacement_fixtures(self):
        cases=[
            ("multiplicity","-3*(x+6)^3*(x-2)^2|-3;x+6;x+6;x+6;x-2;x-2","-3*(x+6)^3*(x-2)^2","-6:3;2:2","VERIFIED"),
            ("multiplicity","-3*(x+6)^3*(x-2)^2|-3;x+6;x+6;x+6;x-2;x-2","-3*(x+6)^3*(x-2)^2","-6:2;2:3","REJECTED"),
            ("construct_poly","-4,1,2,2,-32","+-|(-inf,-4)|(-4,2) union (2,inf)","-2,-4,1,2,2","VERIFIED"),
            ("construct_poly","-4,1,2,2,-32","+-|(-inf,-4)|(-4,2) union (2,inf)","-1,-4,1,2,2","REJECTED"),
            ("construct_poly","-4,1,2,2,-32","+-|(-inf,-4)|(-4,inf)","-2,-4,1,2,2","REJECTED"),
            ("crossing","x-5;x+2;x-1|x-5;x-3;x+1","1|3*x^2-14*x-5","[-1/3,-1/3]","VERIFIED"),
            ("crossing","x-5;x+2;x-1|x-5;x-3;x+1","1|3*x^2-14*x-5","[-1/3,-1/3] union [5,5]","REJECTED"),
            ("crossing","x-5;x+2;x-1|x-5;x-3;x+1","1|3*x^2-14*x-5","vacio","REJECTED"),
        ]
        for op,stim,p,z,want in cases:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("polygraph",op,stim,p,z).status)

    def test_p07_residual_independent_transfer_fixtures(self):
        cases=[
            ["poly_sign","-1;x+5;x+5;x-2","-5:2;2:1","(-inf,-5) union (-5,2)|(2,inf)","VERIFIED"],
            ["poly_sign","-1;x+5;x+5;x-2","-5:2;2:1","(-inf,2)|(2,inf)","REJECTED"],
            ["ivt","x^2-9|-4,4","7,7","no","VERIFIED"],
            ["ivt","x^2-9|-4,4","7,7","si","REJECTED"],
            ["rational_structure","x+4;x+4|x+4;x-6","(-inf,-4) union (-4,6) union (6,inf)","-4,0|6|vacio|-2/3","VERIFIED"],
            ["rational_structure","x+4;x+4|x+4;x-6","(-inf,6) union (6,inf)","-4,0|6|vacio|-2/3","REJECTED"],
            ["area","-x^2+18*x|(9,12]|m|m2","-x^2+18*x|(9,12]|m|m2","ninguno","VERIFIED"],
            ["area","-x^2+18*x|(9,12]|m|m2","-x^2+18*x|(9,12]|m|m2","9,81","REJECTED"],
        ]
        for op,stim,p,z,want in cases:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("polygraph",op,stim,p,z).status)

    def test_p08_full_curve_transfer_exact_fixtures(self):
        cases=[
            ["construct_quadratic","3*x^2+18*x+20","R|[-7,inf)","3,-3,-7","VERIFIED"],
            ["construct_quadratic","3*x^2+18*x+20","R|[-7,inf)","6,-3,-7","REJECTED"],
            ["construct_quadratic","-2*x^2+20*x-43","R|(-inf,7]","-2,5,7","VERIFIED"],
            ["construct_quadratic","-2*x^2+20*x-43","R|(-inf,7]","2,5,7","REJECTED"],
            ["construct_poly","-6,2,1,1,-108","-+|(1,inf)|(-inf,-6) union (-6,1)","3,-6,2,1,1","VERIFIED"],
            ["construct_poly","-6,2,1,1,-108","-+|(1,inf)|(-inf,-6) union (-6,1)","3,-6,1,1,2","REJECTED"],
            ["construct_poly","-1,3,4,1,8","--|(-1,4)|(-inf,-1) union (4,inf)","-2,-1,3,4,1","VERIFIED"],
            ["construct_poly","-1,3,4,1,8","--|(-1,4)|(-inf,-1) union (4,inf)","2,-1,3,4,1","REJECTED"],
            ["construct_rational","2,-3,5,1","(-inf,1) union (1,5) union (5,inf)|-2|-+|(-inf,-3) union (5,inf)|(-3,1) union (1,5)","2,-3,5,1","VERIFIED"],
            ["construct_rational","2,-3,5,1","(-inf,1) union (1,5) union (5,inf)|-2|-+|(-inf,-3) union (5,inf)|(-3,1) union (1,5)","2,-3,1,5","REJECTED"],
            ["construct_rational","-3,6,-4,-1","(-inf,-4) union (-4,-1) union (-1,inf)|7|-+|(-4,-1) union (-1,6)|(-inf,-4) union (6,inf)","-3,6,-4,-1","VERIFIED"],
            ["construct_rational","-3,6,-4,-1","(-inf,-4) union (-4,-1) union (-1,inf)|7|-+|(-4,-1) union (-1,6)|(-inf,-4) union (6,inf)","3,6,-4,-1","REJECTED"],
        ]
        for op,stim,p,z,want in cases:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("polygraph",op,stim,p,z).status)

    def test_f46_fractional_candidate_residue_transfer(self):
        from fractions import Fraction as Q
        from mm110_polygraph_checks import poly,division
        x=Q(3,2)
        self.assertEqual(4*x**3-7*x**2-3*x+6,Q(-3,4))
        model="4*x^3-7*x^2-3*x+6"
        quotient,remainder=division(poly(model),poly("x-3/2"))
        self.assertEqual(quotient,poly("4*x^2-x-9/2"))
        self.assertEqual(remainder,poly("-3/4"))
        for p,z,want in (
            ("-3/4","no","VERIFIED"),
            ("-6/8","no","VERIFIED"),
            ("-3/4","si","REJECTED"),
            ("0","si","REJECTED"),
            ("0","no","REJECTED"),
            ("3/4","no","REJECTED"),
            ("-3","no","REJECTED"),
            ("-9/2","no","REJECTED"),
        ):
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify("residue",model+"|3/2",p,z).status)
                self.assertEqual(want,verify_isolated("polygraph","residue",model+"|3/2",p,z).status)

    def test_f45_constant_after_cancellation_transfer(self):
        from fractions import Fraction as Q
        from mm110_polygraph_checks import poly
        model="(x+5/2)^2-x^2-5*x-19/2"
        for x in (Q(-9,2),Q(0),Q(7,3)):
            self.assertEqual((x+Q(5,2))**2-x*x-5*x-Q(19,2),Q(-13,4))
        self.assertEqual(poly(model),{0:Q(-13,4)})
        for p,z,want in (("0","-13/4","VERIFIED"),("0","-26/8","VERIFIED"),
                         ("2","-13/4","REJECTED"),("indefinido","-13/4","REJECTED"),
                         ("0","0","REJECTED"),("0","13/4","REJECTED"),
                         ("1","-13/4","REJECTED"),("0","25/4","REJECTED")):
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify("constant",model,p,z).status)
                self.assertEqual(want,verify_isolated("polygraph","constant",model,p,z).status)

    def test_f51_disconnected_domain_attained_maximum(self):
        from fractions import Fraction as Q
        # Complete-square identity, with exact comparison of interval boundaries.
        def area(x):return x*(22-x)
        self.assertEqual(area(Q(9)),Q(117))
        self.assertEqual(area(Q(13)),Q(117))
        self.assertEqual(area(Q(11)),Q(121))
        for x in (Q(3),Q(17,2),Q(27,2),Q(17)):
            self.assertEqual(area(x),121-(x-11)**2)
            self.assertLess(area(x),117)
        model="-x^2+22*x|[3,9) union [13,17]|m|m2"
        for p,z,want in ((model,"13,117","VERIFIED"),
                         ("x*(22-x)|[3,9) union [13,17]|m|m2","13,117","VERIFIED"),
                         (model,"9,117","REJECTED"),(model,"11,121","REJECTED"),
                         (model,"ninguno","REJECTED"),(model,"17,85","REJECTED"),
                         (model.replace("[3,9)","[3,9]"),"13,117","REJECTED"),
                         (model.replace("|m|m2","|m2|m"),"13,117","REJECTED")):
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify("area",model,p,z).status)
                self.assertEqual(want,verify_isolated("polygraph","area",model,p,z).status)

    def test_f48_two_removable_exclusions_transfer(self):
        from fractions import Fraction as Q
        # Independent reduced expression: excluded inputs remain unavailable.
        def reduced(x):return (x+6)*(x-9)/(x+3)
        self.assertEqual(reduced(Q(0)),Q(-18))
        self.assertEqual(reduced(Q(4)),Q(-50,7))
        self.assertEqual(reduced(Q(-6)),0)
        self.assertEqual(reduced(Q(9)),0)
        self.assertNotEqual((Q(-3)+6)*(Q(-3)-9),0)
        model="x;x-4;x+6;x-9|x;x-4;x+3"
        p="(-inf,-3) union (-3,0) union (0,4) union (4,inf)"
        z="0,-18;4,-50/7|-3|-6,9|fuera"
        for step,answer,want in ((p,z,"VERIFIED"),(p,"4,-50/7;0,-18|-3|9,-6|fuera","VERIFIED"),
            ("(-inf,-3) union (-3,inf)",z,"REJECTED"),
            (p,"0,-18|-3|-6,9|fuera","REJECTED"),
            (p,"0,-18;4,-50/7|-3,4|-6,9|fuera","REJECTED"),
            (p,"0,-18;4,50/7|-3|-6,9|fuera","REJECTED"),
            (p,"0,-18;4,-50/7|-3|-6,0,4,9|fuera","REJECTED"),
            (p,"0,-18;4,-50/7|-3|-6,9|-18","REJECTED")):
            with self.subTest(step=step,answer=answer):
                self.assertEqual(want,verify("rational_structure",model,step,answer).status)
                self.assertEqual(want,verify_isolated("polygraph","rational_structure",model,step,answer).status)

    def test_f49_mixed_poles_and_cancelled_factor_transfer(self):
        from fractions import Fraction as Q
        # Independent factored identity and local coefficients, not bank keys.
        def num(x):return 2*(x-7)*(x+1)*(x-4)*(x-8)
        def den(x):return (x-7)*(x-2)**2*(x+5)
        def rem(x):return -24*x**3+240*x*x-480*x-168
        for x in map(Q,(-9,-5,-1,0,2,4,7,8,11)):
            self.assertEqual(num(x),2*den(x)+rem(x))
        self.assertEqual(Q(2)*(-5+1)*(-5-4)*(-5-8)/(-5-2)**2,Q(-936,49))
        self.assertEqual(Q(2)*(2+1)*(2-4)*(2-8)/(2+5),Q(72,7))
        self.assertEqual(Q(2)*(7+1)*(7-4)*(7-8)/((7-2)**2*(7+5)),Q(-4,25))
        model="2;x-7;x+1;x-4;x-8|x-7;x-2;x-2;x+5"
        p="2|-24*x^3+240*x^2-480*x-168"
        z="2|-5:+-;2:++"
        for step,answer,want in ((p,z,"VERIFIED"),("2|-24*(x-7)*(x^2-3*x-1)","2|2:++;-5:+-","VERIFIED"),
            ("2|-24*x^2+72*x+24",z,"REJECTED"),("2|0",z,"REJECTED"),
            (p,"0|-5:+-;2:++","REJECTED"),(p,"2|-5:-+;2:++","REJECTED"),
            (p,"2|-5:+-;2:-+","REJECTED"),(p,"2|-5:+-;2:++;7:-+","REJECTED")):
            with self.subTest(step=step,answer=answer):
                self.assertEqual(want,verify("asymptote",model,step,answer).status)
                self.assertEqual(want,verify_isolated("polygraph","asymptote",model,step,answer).status)

    def test_f50_crossing_two_admissible_roots_one_excluded(self):
        from fractions import Fraction as Q
        # Independent factored identity and original-domain checks.
        def num(x):return (x-8)*(x+2)*(x-2)*(x-3)
        def den(x):return (x-8)*(x+3)*(x-1)*(x-4)
        for x in map(Q,(-5,-3,0,1,2,3,4,7,8,10)):
            self.assertEqual(num(x)-den(x),-x*(x-7)*(x-8))
        for x in (Q(0),Q(7)):
            self.assertNotEqual(den(x),0)
            self.assertEqual(num(x)/den(x),1)
        self.assertEqual(den(Q(8)),0)
        self.assertEqual(num(Q(8)),0)
        # Cancel the common factor before evaluating the finite hole height.
        # The original remainder has a root at 8 solely due to cancellation.
        x=Q(8)
        reduced_num=(x+2)*(x-2)*(x-3)
        reduced_den=(x+3)*(x-1)*(x-4)
        self.assertEqual((Q(300),Q(308)),(reduced_num,reduced_den))
        self.assertEqual(Q(75,77),reduced_num/reduced_den)
        self.assertEqual(Q(-8),reduced_num-reduced_den)
        self.assertNotEqual(Q(1),reduced_num/reduced_den)
        model="x-8;x+2;x-2;x-3|x-8;x+3;x-1;x-4"
        p="1|-x^3+15*x^2-56*x"
        z="[0,0] union [7,7]"
        for step,answer,want in ((p,z,"VERIFIED"),("1|-x*(x-7)*(x-8)","[7,7] union [0,0]","VERIFIED"),
            (p,"[0,0] union [7,7] union [8,8]","REJECTED"),(p,"[7,7]","REJECTED"),
            (p,"vacio","REJECTED"),(p,"[0,7]","REJECTED"),
            ("1|-x^2+7*x",z,"REJECTED"),("0|-x^3+15*x^2-56*x",z,"REJECTED")):
            with self.subTest(step=step,answer=answer):
                self.assertEqual(want,verify("crossing",model,step,answer).status)
                self.assertEqual(want,verify_isolated("polygraph","crossing",model,step,answer).status)

        for step, answer in (("0|-x^3+15*x^2-56*x", "@@@"), ("0|@@@", z)):
            with self.subTest(step=step, answer=answer):
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify("crossing", model, step, answer).reason)
