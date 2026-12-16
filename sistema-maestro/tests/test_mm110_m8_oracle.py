"""M8 independent exact boundary fixtures and all bank keys against isolated worker."""
import sys,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m8_assess import POOLS,ALL_INDEX,assess
from mm110_composition_checks import verify
from mm110_polynomial_worker import verify_isolated
CASES=[
("chain","2*x+1|x^2|3","9,7","19,49","VERIFIED"),
("chain","2*x+1|x^2|3","9,7","49,19","REJECTED"),
("table_chain","1,2;2,3|1,4;2,1|1","4,2","fuera,1","VERIFIED"),
("compose","x^2+3|2*x-1","4*x^2-4*x+4","2*x^2+5","VERIFIED"),
("decompose","(2*x-1)^2+3|R","x^2+3|2*x-1|R|R","4*x^2-4*x+4|R","VERIFIED"),
("decompose","(2*x-1)^2+3|R","x^2+3|2*x-1|R|[0,3]","4*x^2-4*x+4|R","REJECTED"),
("affine_domain","-2,1|[0,5]|[-3,1)","(0,2]","(0,2]","VERIFIED"),
("affine_domain","0,4|[1,2]|[0,3]","vacio","vacio","VERIFIED"),
("sqrt_domain","1,1|3|R","[-1,inf)","[-1,8) union (8,inf)","VERIFIED"),
("sqrt_domain","1,1|3|R","[-1,inf)","[-1,inf)","REJECTED"),
("sqrt_domain","1,1|-3|R","[-1,inf)","[-1,inf)","VERIFIED"),
("reciprocal_domain","0|R|[-1,1]","(-inf,-1] union [1,inf)","(-inf,-1] union [1,inf)","VERIFIED"),
("reciprocal_domain","0|R|[0,0]","vacio","vacio","VERIFIED"),
("quad_domain","1,0,0|R|[1,4]","[-2,-1] union [1,2]","[-2,-1] union [1,2]","VERIFIED"),
("quad_domain","1,0,0|R|[2,4]","[-2,-1] union [1,2]","[-2,-1] union [1,2]","INCONCLUSIVE"),
("table_domain","2,3|1,2;2,3","1,2","1","VERIFIED"),
("inject_quad","1,2,0|[0,4]","1,3","no","VERIFIED"),
("inject_quad","1,2,0|[2,4]","vacio","si","VERIFIED"),
("inject_quad","1,0,0|[-4,-3] union [1,2]","vacio","si","VERIFIED"),
("inject_quad","1,0,0|[-3,-2) union [2,2]","vacio","si","VERIFIED"),
("inject_quad","1,0,0|[-3,-2] union [2,2]","-2,2","no","VERIFIED"),
("inject_affine","0,8|[1,1]","0","si","VERIFIED"),
("inject_mobius","3,6,1,2|(-inf,-2) union (-2,inf)","0","no","VERIFIED"),
("inverse_pairs","-2,5;1,0;3,4","5,-2;0,1;4,3","si","VERIFIED"),
("inverse_pairs","1,2;3,2","2,1;2,3","si","REJECTED"),
("inverse_sets","-2,1|(0,3]","[-5,1)","(0,3]","VERIFIED"),
("inverse_matrix","2,1,1,-3|(-inf,3) union (3,inf)","3,1,1,-2","3,1,1,-2|(-inf,2) union (2,inf)","VERIFIED"),
("inverse_matrix","2,1,1,-3|(-inf,3) union (3,inf)","3,1,1,-2","3,1,1,-2|R","REJECTED"),
("inverse_matrix","1,2,1,0|[-4,-1]","0,-2,-1,1","0,-2,-1,1|[-1,1/2]","VERIFIED"),
("inverse_quad","2,1,3|(-inf,1]","2,1,3","-|1|3|2|[3,inf)","VERIFIED"),
("inverse_quad","2,1,3|(-inf,1]","2,1,3","+|1|3|2|[3,inf)","REJECTED"),
("verify_inverse","3,-4,0,1|1,4,0,3|R|R","3,0,0,3|3,0,0,3","si","VERIFIED"),
("verify_inverse","3,-4,0,1|1,4,0,3|R|[0,inf)","3,0,0,3|3,0,0,3","si","REJECTED"),
("verify_branch","1,0,0|[-2,0]|+|[0,4]","x-h>=0","rama","VERIFIED"),
("calibrate","2,10,3,-6|[0,20]|150|C,L","6*x+24|[24,144]|C|L","fuera","VERIFIED"),
("recover_quad","1,2,0|[0,4]|1|s,m","(x-2)^2|[0,4]|s|m","[1,1] union [3,3]","VERIFIED"),
("recover_quad","1,2,0|[0,4]|1|s,m","(x-2)^2|[0,4]|s|m","[1,1]","REJECTED"),
("recover_discrete","2,1|0,2,4|3|piezas,L","2*x+1|1,5,9|piezas|L","vacio","VERIFIED"),
("compose","x^8|x^2","x^16","x^16","INCONCLUSIVE"),
]
class CompositionOracle(unittest.TestCase):
    def test_injectivity_distinguishes_malformed_from_incorrect(self):
        cases = (
            ("inject_table", "1,2;3,2", "2", "no"),
            ("inject_quad", "1,2,0|[2,4]", "vacio", "si"),
            ("inject_affine", "0,8|[1,1]", "0", "si"),
            ("inject_mobius", "3,6,1,2|(-inf,-2) union (-2,inf)", "0", "no"),
        )
        for op, stimulus, step, decision in cases:
            with self.subTest(operation=op):
                opposite = "no" if decision == "si" else "si"
                self.assertEqual("EXACT_COMPOSITION", verify(op, stimulus, step, decision).reason)
                self.assertEqual("COMPOSITION_MISMATCH", verify(op, stimulus, step, opposite).reason)
                for malformed in ("@@@", "quizá", ""):
                    self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(op, stimulus, step, malformed).reason)
        injective = "1,2,0|[2,4]"
        noninjective = "1,2,0|[0,4]"
        self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify("inject_quad", injective, "@@@", "si").reason)
        self.assertEqual("COMPOSITION_MISMATCH", verify("inject_quad", injective, "2,3", "si").reason)
        self.assertEqual("COMPOSITION_MISMATCH", verify("inject_quad", noninjective, "vacio", "no").reason)

    def test_p1411_contextual_transfer_independent_fixtures(self):
        cases=[
            ("m8-f52-t-3","table_chain","2,7;7,11;11,4|2,11;11,9;4,2|2","11,7","4,fuera","7,11","4,0"),
            ("m8-f53-t-3","decompose","(3*x-2)^2+5|(1,4]","x^2+5|3*x-2|R|(1,4]","(3*x-2)^2+5|(1,4]","x^2+5|3*x-2|R|[1,4]","(3*x-2)^2+5|[1,4]"),
            ("m8-f54-t-3","quad_domain","2,4,1|[2,6]|[3,19)","(1,3] union [5,7)","[2,3] union [5,6]","[5,7)","[5,6]"),
            ("m8-f55-t-3","inject_quad","1,6,2|[1,2] union [7,9]","vacio","si","1,9","no"),
            ("m8-f56-t-5","construct_inverse","[-4,-1)|-3|2;[2,4]|2|-9;[6,6]|0|1","[-5,-1] union [1,1] union (5,14]|[-4,-1) union [2,4] union [6,6]","-5,2,-1,4,closed,closed;1,6,1,6,closed,closed;5,-1,14,-4,open,closed","[-5,-1] union [1,1] union [5,14]|[-4,-1) union [2,4] union [6,6]","-5,2,-1,4,closed,closed;1,6,1,6,closed,closed;5,-1,14,-4,closed,closed"),
            ("m8-f57-t-3","inverse_matrix","5,-7,0,2|(-2,4]","2,7,0,5","2,7,0,5|(-17/2,13/2]","5,-7,0,2","2,7,0,5|[-17/2,13/2]"),
            ("m8-f58-t-3","verify_branch","-2,5,20|[2,5)|-|(2,20)","x-h<=0","dominio","x-h>=0","si"),
            ("m8-f59-t-3","recover_quad","-2,4,30|[1,7]|22|m,m2","30-2*(x-4)^2|[12,30]|m|m2","[2,2] union [6,6]","30-2*(x-4)^2|[12,30)|m|m2","[6,6]"),
        ]
        for ident,op,stim,p,z,wrong_p,wrong_z in cases:
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                self.assertEqual((op,stim,[p,z]),(item["operation"],item["stimulus"],item["expected"]))
                for step,solution,status in ((p,z,"VERIFIED"),(wrong_p,z,"REJECTED"),(p,wrong_z,"REJECTED")):
                    self.assertEqual(status,verify(op,stim,step,solution).status)
                    self.assertEqual(status,verify_isolated("composition",op,stim,step,solution).status)
    def test_p152_diversity_independent_fixtures(self):
        cases=[
            ("m8-f58-t-4","verify_inverse","7,4,2,3|3,-4,-2,7|[0,2]|[4/3,18/7]","13,0,0,13|13,0,0,13","si","13,0,0,13|13,1,0,13","dominio"),
        ]
        for ident,op,stim,p,z,wrong_p,wrong_z in cases:
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                self.assertEqual((op,stim,[p,z]),(item["operation"],item["stimulus"],item["expected"]))
                for step,solution,status in ((p,z,"VERIFIED"),(wrong_p,z,"REJECTED"),(p,wrong_z,"REJECTED")):
                    self.assertEqual(status,verify(op,stim,step,solution).status)
                    self.assertEqual(status,verify_isolated("composition",op,stim,step,solution).status)
    def test_independent_boundaries(self):
        for op,stim,p,z,wanted in CASES:
            with self.subTest(op=op,stim=stim,p=p,z=z):
                self.assertEqual(wanted,verify(op,stim,p,z).status)
                self.assertEqual(wanted,verify_isolated("composition",op,stim,p,z).status)
    def test_inverse_full_graph_exact(self):
        s="[-3,-1)|2|1;[0,2]|-1|4";p="[-5,-1) union [2,4]|[-3,-1) union [0,2]"
        for z,want in [
            ("-5,-3,-1,-1,closed,open;2,2,4,0,closed,closed","VERIFIED"),
            ("2,2,4,0,closed,closed;-5,-3,-3,-2,closed,closed;-3,-2,-1,-1,closed,open","VERIFIED"),
            ("-5,-1,-1,-3,closed,open;2,2,4,0,closed,closed","REJECTED"),
            ("-5,-3,-1,-1,closed,closed;2,2,4,0,closed,closed","REJECTED")]:
            self.assertEqual(want,verify("construct_inverse",s,p,z).status)
            self.assertEqual(want,verify_isolated("composition","construct_inverse",s,p,z).status)
        self.assertEqual("INCONCLUSIVE",verify("construct_inverse","[0,2]|0|1","[1,1]|[0,2]","1,0,1,2,closed,closed").status)
        self.assertEqual("INCONCLUSIVE",verify("construct_inverse","[0,1]|1|0;[2,3]|1|-2","[0,1]|[0,1] union [2,3]","0,0,1,1,closed,closed").status)
    def test_bank_and_negative_submissions(self):
        self.assertEqual(144,len(ALL_INDEX));self.assertEqual(8,len(POOLS))
        for f,pool in POOLS.items():
            skills={}
            for i in pool:
                p,z=i["expected"]
                with self.subTest(id=i["id"]):
                    v=assess(i["id"],z,0,p)
                    self.assertTrue(v.get("accepted"),v)
                    if i.get("coverage_only"):self.assertFalse(v["eligible_evidence"])
                    self.assertFalse(assess(i["id"],z,1,p).get("accepted",False))
                    self.assertFalse(assess(i["id"],"invalid",0,p).get("accepted",False))
                if i["subskill"]:skills.setdefault(i["subskill"],set()).add((i["operation"],i["stimulus"]))
            self.assertTrue(all(len(x)>=2 for x in skills.values()))
            self.assertEqual(3,sum(i["stage"]=="E" and not i.get("retired_from_new_attempts") for i in pool))
            self.assertEqual(len(pool),len({(i["operation"],i["stimulus"]) for i in pool}))
        self.assertEqual(30,len({(f,i["subskill"]) for f,pool in POOLS.items() for i in pool if i["subskill"]}))
    def test_fault_injection(self):
        with patch("mm110_polynomial_worker.subprocess.run",side_effect=subprocess.TimeoutExpired("worker",1)):
            self.assertEqual("INCONCLUSIVE",verify_isolated("composition","chain","x+1|x^2|2","4,3","5,9").status)
            self.assertEqual({"status":"RETRY"},assess("m8-f52-a-1","9,25",0,"4,5"))
        with patch("mm110_polynomial_worker.subprocess.run",return_value=subprocess.CompletedProcess([],0,'["VERIFIED","BOGUS"]','')):
            self.assertEqual("INCONCLUSIVE",verify_isolated("composition","chain","x+1|x^2|2","4,3","5,9").status)

    def test_p07_residual_independent_transfer_fixtures(self):
        cases=[
            ["chain","3*x+1|x-5|4","-1,13","-2,8","VERIFIED"],
            ["chain","3*x+1|x-5|4","-1,13","8,-2","REJECTED"],
            ["inverse_matrix","-4,9,0,1|[1,3]","1,-9,0,-4","1,-9,0,-4|[-3,5]","VERIFIED"],
            ["inverse_matrix","-4,9,0,1|[1,3]","1,-9,0,-4","1,-9,0,-4|[1,3]","REJECTED"],
        ]
        for op,stim,p,z,want in cases:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("composition",op,stim,p,z).status)

    def test_calibration_format_is_independent_of_the_physical_domain(self):
        step = "6*x+24|[24,144]|C|L"
        for measured, expected, wrong in (("60", "6", "fuera"), ("150", "fuera", "21")):
            with self.subTest(measured=measured):
                stimulus = f"2,10,3,-6|[0,20]|{measured}|C,L"
                self.assertEqual("EXACT_COMPOSITION", verify("calibrate", stimulus, step, expected).reason)
                self.assertEqual("COMPOSITION_MISMATCH", verify("calibrate", stimulus, step, wrong).reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify("calibrate", stimulus, step, "@@@").reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(
                    "calibrate", stimulus, "x+24|[24,144]|C|L", "@@@",
                ).reason)

    def test_p08_full_curve_transfer_exact_fixtures(self):
        cases=[
            ["construct_inverse","[-5,-2)|-2|1;[1,3]|1|-4","[-3,-1] union (5,11]|[-5,-2) union [1,3]","-3,1,-1,3,closed,closed;5,-2,11,-5,open,closed","VERIFIED"],
            ["construct_inverse","[-5,-2)|-2|1;[1,3]|1|-4","[-3,-1] union (5,11]|[-5,-2) union [1,3]","-3,1,-1,3,closed,closed;5,-2,11,-5,closed,closed","REJECTED"],
            ["construct_inverse","(-3,1]|2|7;[5,5]|0|-4","[-4,-4] union (1,9]|(-3,1] union [5,5]","-4,5,-4,5,closed,closed;1,-3,9,1,open,closed","VERIFIED"],
            ["construct_inverse","(-3,1]|2|7;[5,5]|0|-4","[-4,-4] union (1,9]|(-3,1] union [5,5]","1,-3,9,1,open,closed","REJECTED"],
        ]
        for op,stim,p,z,want in cases:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("composition",op,stim,p,z).status)

    def test_p07_cross_family_input_replacement_fixtures(self):
        for op,stim,p,z,want in [
            ["inject_mobius","4,-3,2,5|(-inf,-5/2) union (-5/2,inf)","26","si","VERIFIED"],
            ["inject_mobius","4,-3,2,5|(-inf,-5/2) union (-5/2,inf)","26","no","REJECTED"],
            ["verify_inverse","-1,9,0,1|-1,9,0,1|[1,4)|(5,8]","1,0,0,1|1,0,0,1","si","VERIFIED"],
            ["verify_inverse","-1,9,0,1|-1,9,0,1|[1,4)|(5,8]","1,0,0,1|1,0,0,1","dominio","REJECTED"],
            ["verify_inverse","3,4,2,-5|-5,-4,-2,3|(-inf,5/2) union (5/2,inf)|(-inf,3/2) union (3/2,inf)","-23,0,0,-23|-23,0,0,-23","si","VERIFIED"],
            ["verify_inverse","3,4,2,-5|-5,-4,-2,3|(-inf,5/2) union (5/2,inf)|(-inf,3/2) union (3/2,inf)","-23,0,0,-23|-23,0,0,-23","algebra","REJECTED"],
            ["verify_inverse","2,3,1,0|0,3,1,-2|[1,3]|(3,5]","3,0,0,3|3,0,0,3","dominio","VERIFIED"],
            ["verify_inverse","2,3,1,0|0,3,1,-2|[1,3]|(3,5]","3,0,0,3|3,0,0,3","si","REJECTED"],
        ]:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("composition",op,stim,p,z).status)

    def test_p07_residual_model_candidates(self):
        for op,stim,p,z,want in [
            ["verify_inverse","6,11,0,1|1,-11,0,6|R|R","6,0,0,6|6,0,0,6","si","VERIFIED"],
            ["verify_inverse","6,11,0,1|1,-11,0,6|R|R","6,0,0,6|6,0,0,6","dominio","REJECTED"],
            ["recover_discrete","7,2|1,3,5|23|piezas,L","7*x+2|9,23,37|piezas|L","3","VERIFIED"],
            ["recover_discrete","7,2|1,3,5|23|piezas,L","7*x+2|9,23,37|piezas|L","2","REJECTED"],
        ]:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("composition",op,stim,p,z).status)

    def test_p07_quadratic_recovery_independent_model(self):
        for z,want in [("[4,4] union [6,6]","VERIFIED"),("[6,6]","REJECTED"),("[4,6]","REJECTED")]:
            with self.subTest(z=z):
                p="3*(x-5)^2+2|[2,14]|s|m"
                self.assertEqual(want,verify("recover_quad","3,5,2|[3,7]|5|s,m",p,z).status)
                self.assertEqual(want,verify_isolated("composition","recover_quad","3,5,2|[3,7]|5|s,m",p,z).status)

    def test_f57_mobius_disconnected_inverse_domain(self):
        from fractions import Fraction as Q
        def forward(x):return (3*x+5)/(x-2)
        def backward(y):return (2*y+5)/(y-3)
        self.assertEqual(tuple(forward(Q(x)) for x in (-4,0,3,6)),(Q(7,6),Q(-5,2),Q(14),Q(23,4)))
        for x in map(Q,(-4,-2,-1,4,5,6)):
            self.assertEqual(backward(forward(x)),x)
        for y in (Q(-2),Q(0),Q(7,6),Q(23,4),Q(10),Q(13)):
            self.assertEqual(forward(backward(y)),y)
        self.assertEqual(backward(Q(2)),Q(-9))
        model="3,5,1,-2|[-4,0) union (3,6]"
        p="2,5,1,-3"
        z="2,5,1,-3|(-5/2,7/6] union [23/4,14)"
        for step,answer,want in ((p,z,"VERIFIED"),("-4,-10,-2,6","-4,-10,-2,6|(-5/2,7/6] union [23/4,14)","VERIFIED"),
            (p,"2,5,1,-3|(-inf,3) union (3,inf)","REJECTED"),
            (p,"2,5,1,-3|(-5/2,14)","REJECTED"),
            (p,"2,5,1,-3|[-5/2,7/6] union [23/4,14)","REJECTED"),
            (p,"2,5,1,-3|(-5/2,7/6] union (23/4,14]","REJECTED"),
            (p,"2,5,1,-3|(-5/2,7/6]","REJECTED"),
            ("3,5,1,-2",z,"REJECTED")):
            with self.subTest(step=step,answer=answer):
                self.assertEqual(want,verify("inverse_matrix",model,step,answer).status)
                self.assertEqual(want,verify_isolated("composition","inverse_matrix",model,step,answer).status)

    def test_f54_reciprocal_preimage_with_isolated_endpoint(self):
        from fractions import Fraction as Q
        # Independent exact branch inequalities, before any interval parser.
        def g(x):return 1/(x-5)
        self.assertEqual(g(Q(3)),Q(-1,2))
        self.assertEqual(g(Q(8)),Q(1,3))
        for x in (Q(-100),Q(1),Q(5,2),Q(8),Q(9)):
            self.assertTrue(Q(-1,2)<g(x)<=Q(1,3))
        for x in (Q(3),Q(4),Q(6),Q(15,2)):
            self.assertFalse(Q(-1,2)<g(x)<=Q(1,3))
        with self.assertRaises(ZeroDivisionError):g(Q(5))
        model="5|[1,8]|(-1/2,1/3]"
        p="(-inf,3) union [8,inf)"
        z="[1,3) union [8,8]"
        for step,answer,want in ((p,z,"VERIFIED"),("[8,inf) union (-inf,3)","[8,8] union [1,3)","VERIFIED"),
            (p,"[1,3)","REJECTED"),(p,"[1,3] union [8,8]","REJECTED"),
            (p,"[1,3) union (8,inf)","REJECTED"),(p,"[1,8]","REJECTED"),
            ("(-inf,3] union [8,inf)",z,"REJECTED"),("(-inf,3) union [5,inf)",z,"REJECTED")):
            with self.subTest(step=step,answer=answer):
                self.assertEqual(want,verify("reciprocal_domain",model,step,answer).status)
                self.assertEqual(want,verify_isolated("composition","reciprocal_domain",model,step,answer).status)

    def test_f55_transfer_withholds_completed_identity(self):
        item=ALL_INDEX["m8-f55-t-4"]
        reason=item["choices"][item["correct_reason"]]
        self.assertNotIn("(ad−bc)(u−v)",reason)
        self.assertNotIn("obliga a u=v",reason)
        self.assertIn("pueden ser distintas",reason)
        self.assertIn("−22",item["feedback"])
        self.assertTrue(assess(item["id"],"si",0,"-22").get("accepted"))
        self.assertFalse(assess(item["id"],"no",0,"-22").get("accepted",False))
        self.assertFalse(assess(item["id"],"si",1,"-22").get("accepted",False))

    def test_f55_mobius_injectivity_across_pole(self):
        from fractions import Fraction as Q
        a,b,c,d=map(Q,(5,-4,2,-6))
        det=a*d-b*c
        self.assertEqual(Q(-22),det)
        def f(x):return (a*x+b)/(c*x+d)
        left=list(map(Q,(-2,-1,0,1)))
        right=[Q(7,2),Q(4),Q(5),Q(7)]
        for u in left+right:
            for v in left+right:
                self.assertEqual(f(u)-f(v),det*(u-v)/((c*u+d)*(c*v+d)))
                self.assertEqual(u==v,f(u)==f(v))
        self.assertTrue(all(f(x)<Q(5,2) for x in left))
        self.assertTrue(all(f(x)>Q(5,2) for x in right))
        with self.assertRaises(ZeroDivisionError):f(Q(3))
        model="5,-4,2,-6|[-2,1] union (3,7]"
        for step,answer,want in (("-22","si","VERIFIED"),("-44/2","si","VERIFIED"),
            ("-22","no","REJECTED"),("22","si","REJECTED"),("0","si","REJECTED"),
            ("-30","si","REJECTED"),("-38","si","REJECTED"),("8","si","REJECTED")):
            with self.subTest(step=step,answer=answer):
                self.assertEqual(want,verify("inject_mobius",model,step,answer).status)
                self.assertEqual(want,verify_isolated("composition","inject_mobius",model,step,answer).status)

    def test_f52_asymmetric_initial_domain(self):
        from fractions import Fraction as Q
        f={-3:6,6:0,0:4};g={6:-2,-2:0,4:6}
        self.assertNotIn(-3,g)
        self.assertEqual(g[f[-3]],-2)
        self.assertEqual({6},set(f)&set(g))
        model="-3,6;6,0;0,4|6,-2;-2,0;4,6|-3"
        for step,answer,want in (
            ("fuera,6","fuera,-2","VERIFIED"),
            ("fuera,12/2","fuera,-4/2","VERIFIED"),
            ("0,6","fuera,-2","REJECTED"),("fuera,0","fuera,-2","REJECTED"),
            ("fuera,6","0,-2","REJECTED"),("fuera,6","fuera,0","REJECTED"),
            ("fuera,6","fuera,4","REJECTED"),("6,6","fuera,-2","REJECTED")):
            with self.subTest(step=step,answer=answer):
                self.assertEqual(want,verify("table_chain",model,step,answer).status)
                self.assertEqual(want,verify_isolated("composition","table_chain",model,step,answer).status)

    def test_f53_disconnected_domain_multiple_decompositions(self):
        from fractions import Fraction as Q
        from math import comb
        from mm110_interval_checks import parse
        from mm110_function_checks import includes
        coefficients=[Q(comb(4,j)*5**(4-j)*(-2)**j+(3 if j==0 else 0)) for j in range(5)]
        self.assertEqual(coefficients,list(map(Q,(628,-1000,600,-160,16))))
        domain="[-1,1) union (3,5]"
        outer="[-5,-1) union (3,7]"
        for x in (Q(-2),Q(-1),Q(0),Q(1),Q(2),Q(3),Q(4),Q(5),Q(6),Q(1,2)):
            u=5-2*x
            self.assertEqual(sum(v*x**j for j,v in enumerate(coefficients)),u**4+3)
            self.assertEqual(includes(parse(domain),x),includes(parse(outer),u))
        model="(5-2*x)^4+3|"+domain
        p="x^4+3|5-2*x|"+outer+"|R"
        z=model
        alternate="x^2+3|(5-2*x)^2|R|"+domain
        for step,answer,want in ((p,z,"VERIFIED"),(alternate,z,"VERIFIED"),
            (p,"16*x^4-160*x^3+600*x^2-1000*x+628|"+domain,"VERIFIED"),
            ("x^4+3|5-2*x|R|R",z,"REJECTED"),
            ("x^4+3|5-2*x|[-5,-1] union (3,7]|R",z,"REJECTED"),
            ("x^4+3|5-2*x|[-5,7]|R",z,"REJECTED"),
            ("x^4+3|5-2*x|"+outer+"|[0,5]",z,"REJECTED"),
            ("x^4+2|5-2*x|"+outer+"|R",z,"REJECTED"),
            (p,"(5-2*x)^4+3|[-1,5]","REJECTED")):
            with self.subTest(step=step,answer=answer):
                self.assertEqual(want,verify("decompose",model,step,answer).status)
                self.assertEqual(want,verify_isolated("composition","decompose",model,step,answer).status)

    def test_f56_transfer_recovers_inverse_correspondence_without_giving_the_map(self):
        cases = (
            ("m8-f56-t-3", "[-3,-1] union (5,11]|[-5,-2) union [1,3]",
             "-3,1,-1,3,closed,closed;5,-2,11,-5,open,closed"),
            ("m8-f56-t-4", "[-4,-4] union (1,9]|(-3,1] union [5,5]",
             "-4,5,-4,5,closed,closed;1,-3,9,1,open,closed"),
            ("m8-f56-t-5", "[-5,-1] union [1,1] union (5,14]|[-4,-1) union [2,4] union [6,6]",
             "-5,2,-1,4,closed,closed;1,6,1,6,closed,closed;5,-1,14,-4,open,closed"),
        )
        for ident,proof,result in cases:
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                key=item["correct_reason"]
                self.assertFalse(item.get("retired_from_new_attempts",False))
                self.assertEqual([proof,result],item["expected"])
                self.assertNotIn("Intercambiar abscisa y ordenada",item["choices"][key])
                self.assertIn("Intercambiar abscisa y ordenada",item["feedback"])
                self.assertTrue(assess(ident,result,key,proof)["accepted"])
                self.assertFalse(assess(ident,result,(key+1)%3,proof)["accepted"])
                self.assertFalse(assess(ident,result.replace("open,closed","closed,closed"),key,proof)["accepted"])
        self.assertIn("Intercambiar abscisa y ordenada",ALL_INDEX["m8-f56-c2-graph-1"]["choices"][0])

    def test_f58_transfer_requires_recovering_the_radical_identity(self):
        for ident,proof,result,wrong in (
            ("m8-f58-t-2","x-h>=0","si","dominio"),
            ("m8-f58-t-3","x-h<=0","dominio","si"),
        ):
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                key=item["correct_reason"]
                self.assertEqual([proof,result],item["expected"])
                self.assertNotIn("sqrt(u²)=|u|",item["choices"][key])
                self.assertIn("sqrt(u²)=|u|",item["feedback"])
                self.assertTrue(assess(ident,result,key,proof)["accepted"])
                self.assertFalse(assess(ident,wrong,key,proof)["accepted"])
                self.assertFalse(assess(ident,result,(key+1)%3,proof)["accepted"])
        self.assertIn("sqrt(u²)=|u|",ALL_INDEX["m8-f58-c2-5"]["choices"][0])

    def test_f58_wrong_branch_despite_exact_disconnected_image(self):
        from fractions import Fraction as Q
        def f(t):return 2*(t-7)**2+1
        self.assertEqual([3,9,19,51],[f(t) for t in (8,9,10,12)])
        self.assertEqual(Q(1),(Q(f(8))-1)/2)
        self.assertEqual(6,7-1)
        self.assertEqual(f(6),f(8))
        self.assertNotEqual(6,8)
        model="2,7,1|[8,9] union (10,12]|-|[3,9] union (19,51]"
        cases=[
            (model,"x-h<=0","rama","VERIFIED"),
            (model,"x-h<=0","si","REJECTED"),
            (model,"x-h<=0","dominio","REJECTED"),
            (model,"x-h>=0","rama","REJECTED"),
            (model.replace("|-|","|+|"),"x-h>=0","si","VERIFIED"),
            (model.replace("|-|","|+|"),"x-h>=0","rama","REJECTED"),
            (model.replace("|-|","|+|").replace("(19,51]","[19,51]"),"x-h>=0","dominio","VERIFIED"),
            (model.replace("|-|","|+|").replace("(19,51]","[19,51]"),"x-h>=0","si","REJECTED"),
        ]
        for stim,step,z,want in cases:
            with self.subTest(stim=stim,step=step,z=z):
                self.assertEqual(want,verify("verify_branch",stim,step,z).status)
                self.assertEqual(want,verify_isolated("composition","verify_branch",stim,step,z).status)

    def test_f59_unique_reading_not_global_injectivity(self):
        from fractions import Fraction as Q
        def f(t):return 2*(t-4)**2+5
        def physical(t):return 1<=t<=3 or 5<t<=8
        self.assertEqual([23,7,7,37],[f(t) for t in (1,3,5,8)])
        roots=[Q(4)-1,Q(4)+1]
        self.assertTrue(all(f(t)==7 for t in roots))
        self.assertEqual([Q(3)],[t for t in roots if physical(t)])
        self.assertEqual(13,f(2));self.assertEqual(13,f(6))
        self.assertTrue(physical(2) and physical(6))
        model="2,4,5|[1,3] union (5,8]|7|s,m"
        p="2*(x-4)^2+5|[7,37]|s|m"
        z="[3,3]"
        for stim,step,answer,want in (
            (model,p,z,"VERIFIED"),
            (model,"2*x^2-16*x+37|[7,23] union (7,37]|s|m",z,"VERIFIED"),
            (model,p,"[3,3] union [5,5]","REJECTED"),
            (model,p,"[5,5]","REJECTED"),
            (model,p,"vacio","REJECTED"),
            (model,p,"[3,5]","REJECTED"),
            (model,p.replace("[7,37]","(7,37]"),z,"REJECTED"),
            (model,p.replace("[7,37]","[5,37]"),z,"REJECTED"),
            (model,p.replace("|s|m","|m|s"),z,"REJECTED"),
            (model.replace("|7|","|13|"),p,"[2,2] union [6,6]","VERIFIED"),
            (model.replace("|7|","|5|"),p,"vacio","VERIFIED"),
        ):
            with self.subTest(stim=stim,step=step,answer=answer):
                self.assertEqual(want,verify("recover_quad",stim,step,answer).status)
                self.assertEqual(want,verify_isolated("composition","recover_quad",stim,step,answer).status)


class F56InverseRelationTests(unittest.TestCase):
    def test_exact_relation_and_witness(self):
        from mm110_composition_checks import verify_inverse_relation as verify_relation
        s="[-4,-2]|2|11;(1,4]|-1|9"
        p="[3,8)|[-4,-2] union (1,4]|no|-5/2,3,6"
        z="3,-4,7,-2,closed,closed;5,4,8,1,closed,open"
        a,b=z.split(";")
        cases=(
            (s,p,z,"VERIFIED"),
            (s,p,b+";"+a,"VERIFIED"),
            (s,p,"3,-4,5,-3,closed,closed;5,-3,7,-2,open,closed;"+b,"VERIFIED"),
            (s,p,z+";6,-5/2,6,-5/2,closed,closed","VERIFIED"),
            (s,p.replace("-5/2,3,6","-3,4,5"),z,"VERIFIED"),
            (s,p.replace("-5/2,3,6","2,-2,7"),z,"VERIFIED"),
            (s,p,a,"REJECTED"),
            (s,p,b,"REJECTED"),
            (s,p,z.replace("8,1,closed,open","8,1,closed,closed"),"REJECTED"),
            (s,p,z.replace("3,-4,7,-2,closed,closed","3,-4,7,-2,closed,open"),"REJECTED"),
            (s,p,z+";6,0,6,0,closed,closed","REJECTED"),
            (s,p,"3,4,7,2,closed,closed;"+b,"REJECTED"),
            (s,p.replace("[3,8)","[3,8]"),z,"REJECTED"),
            (s,p.replace("(1,4]","[1,4]"),z,"REJECTED"),
            (s,p.replace("|no|","|si|"),z,"REJECTED"),
            (s,p.replace("-5/2,3,6","-5/2,-5/2,6"),z,"REJECTED"),
            (s,p.replace("-5/2,3,6","-3/2,1,8"),z,"REJECTED"),
            (s,p.replace("-5/2,3,6","-5/2,3,7"),z,"REJECTED"),
            (s,p,z.replace("closed,open","closed,invalid"),"REJECTED"),
            (s,p.replace("-5/2,3,6","-5/2,3,6/0"),z,"REJECTED"),
            (s,p,z+";"+";".join([a]*11),"INCONCLUSIVE"),
            ("[0,2]|0|1",p,z,"INCONCLUSIVE"),
            ("[-4,-2]|2|11;(1,4]|-1|20",p,z,"INCONCLUSIVE"),
            ("[0,1]|1|0;(2,3]|1|-1",p,z,"INCONCLUSIVE"),
            ("[0,inf)|1|0",p,z,"INCONCLUSIVE"),
        )
        for stim,step,sol,want in cases:
            with self.subTest(stim=stim,step=step,sol=sol):
                self.assertEqual(want,verify_relation(stim,step,sol).status)
                direct=verify("construct_inverse_relation",stim,step,sol)
                self.assertEqual(want,direct.status)
                self.assertEqual(direct,verify_isolated("composition","construct_inverse_relation",stim,step,sol))
        self.assertEqual("INCONCLUSIVE",verify("construct_inverse",s,p,z).status)
        self.assertEqual("INCONCLUSIVE",verify("construct_inverse_relation","[0,2]|1|0;[1,3]|1|1",p,z).status)
        self.assertEqual("INVALID_FORMAT_OR_DOMAIN",verify("construct_inverse_relation",s,p.replace("no","???"),z).reason)
        self.assertEqual("COMPOSITION_MISMATCH",verify("construct_inverse_relation",s,p.replace("no","sí"),z).reason)

    def test_exact_approval_and_item(self):
        import json,hashlib
        root=Path(__file__).resolve().parents[1]/"docs/mm110"
        approval=json.loads((root/"MM110_REVISION_F56_INVERSE_RELATION.json").read_text())
        digest=hashlib.sha256((root/"MM110_F56_INVERSE_RELATION_DESIGN_PROPOSED.md").read_bytes()).hexdigest()
        self.assertEqual("77a2acac9d18562f89e18b12ea6750e94b572940357ec49f024f0d9e80add96c",digest)
        self.assertEqual(digest,approval["approval"]["approved_revision_id"])
        self.assertEqual("HUMAN_APPROVED",approval["approval_status"])
        item=ALL_INDEX["m8-f56-t-6"]
        self.assertEqual(("T","construct_inverse_relation"),(item["stage"],item["operation"]))
        self.assertEqual("[-4,-2]|2|11;(1,4]|-1|9",item["stimulus"])
        self.assertEqual(1,sum(i["operation"]=="construct_inverse_relation" for i in ALL_INDEX.values()))

    def test_inverse_relation_retry_and_witness(self):
        import tempfile
        from mm110_m8_store import Store
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite"
            s=Store(path,"F56")
            for n in range(7):
                a=s.start("u")
                i=ALL_INDEX[a["id"]]
                p,z=i["expected"]
                k=a["choices"].index(i["choices"][i["correct_reason"]])
                if n>=4:self.assertEqual("m8-f56-t-"+str((5,3,4)[n-4]),a["id"])
                r=s.submit("u",a["attempt_id"],z,k if n<4 else (k+1)%len(a["choices"]),p)
                self.assertEqual(n<4,r["accepted"])
            a=s.start("u")
            self.assertEqual("m8-f56-t-6",a["id"])
            self.assertEqual(2,len(a["source_segments"]))
            i=ALL_INDEX[a["id"]]
            p,z=i["expected"]
            k=a["choices"].index(i["choices"][i["correct_reason"]])
            before=s.progress("u")
            self.assertEqual({"status":"INVALID_INPUT"},s.submit("u",a["attempt_id"],z,k,p.replace("-5/2,3,6","-5/2,@@,6")))
            s=Store(path,"F56")
            self.assertEqual(before,s.progress("u"))
            self.assertEqual(a,s.active("u"))
            r=s.submit("u",a["attempt_id"],";".join(reversed(z.split(";"))),k,p.replace("-5/2,3,6","-3,4,5"))
            self.assertTrue(r["accepted"] and r["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual(3,s.progress("u")["exam_available"])
