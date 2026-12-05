"""M6 independent exact fixtures, full initial-bank consistency and fault injection."""
import sys,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m6_assess import POOLS,ALL_INDEX,assess
from mm110_function_checks import verify
from mm110_polynomial_worker import verify_isolated

# Independently stated boundary expectations, not loaded from bank.
CASES=[
("relation","1,2|1,5;2,5","vacio","si","VERIFIED"),
("relation","1,2|1,5;1,6","1,2","no","VERIFIED"),
("relation","1,2|1,5;1,6","1","no","REJECTED"),
("relation_graph","[0,3]#[0,1]|1|0;[1,3]|0|1","ninguno","si","VERIFIED"),
("relation_graph","[0,3]#[0,1)|1|0;(1,3]|0|1","cobertura","no","VERIFIED"),
("relation_graph","[0,3]#[0,2]|1|0;[1,3]|0|1","conflicto","no","VERIFIED"),
("vertical","3,0,1","3","si","REJECTED"),
("evaluate","1,-3,2|-2","1,6,8","15","VERIFIED"),
("shift_evaluate","1,0,1|-1|2","1","2","VERIFIED"),
("preimage","[0,2]|0|4;(2,5]|1|2#4","[0,5]","[0,2]","VERIFIED"),
("restricted_domain","1|2|-2|R","[-2,inf)","(-2,inf)","VERIFIED"),
("restricted_domain","1|2|-2|R","[-2,inf)","[-2,inf)","REJECTED"),
("restricted_domain","0|-1|2|R","vacio","vacio","VERIFIED"),
("discrete_domain","1|0|1|-1,0,1,2","0,1,2","0,2","VERIFIED"),
("projection","(0,3]|0|2","(0,3]","[2,2]","VERIFIED"),
("projection","(0,2)|1|0;[3,3]|0|2","(0,2) union [3,3]","(0,2]","VERIFIED"),
("graph_read","[0,2)|0|0;[2,3]|1|0#0","[0,2)","0","VERIFIED"),
("rate","[0,4]|1|0#1,1","0,0","0","INCONCLUSIVE"),
("extrema","[0,3)|2|1","[0,0];vacio","1;ninguno","VERIFIED"),
("extrema","[0,3)|2|1","[0,0];[3,3]","1;7","REJECTED"),
("local_extremum","[-1,0)|1|0;[0,1]|0|2#0","2","maximo","VERIFIED"),
("local_extremum","[-1,-1]|0|9;[0,1]|1|0#-1","9","ambos","VERIFIED"),
("variation_segments","[0,1)|0|3;[1,2]|-1|2","[0,1);[1,2]","constante;decreciente","VERIFIED"),
("generator_match","1/x","(-inf,0) union (0,inf);(-inf,0) union (0,inf)","reciproca|impar","VERIFIED"),
("generator","raiz","[0,inf);[0,inf)","par","REJECTED"),
("generator_restricted","cuadratica#(-2,1]","(-2,1];[0,4)","ninguna","VERIFIED"),
("generator_restricted","cubica#[-2,2]","[-2,2];[-8,8]","impar","VERIFIED"),
("transform_point","-2,2,1,5,4,3","3","3,-1","VERIFIED"),
("transform_sets","-1,-2,1,3#(0,4]#[-2,1)","[-1,1)","(2,5]","VERIFIED"),
("transform_point","1,0,0,0,1,2","1","1,2","INCONCLUSIVE"),
("piecewise","[0,2]|0|4;(2,5]|3|-2#2#min#L","[0,5]|min|L","4","VERIFIED"),
("piecewise","[0,2]|0|4;(2,5]|3|-2#2#min#L","[0,5]|h|L","4","REJECTED"),
("piecewise","[0,2]|0|4;[2,5]|3|-1#2#min#L","[0,5]|min|L","4","INCONCLUSIVE"),
("discrete_piecewise","[0,4]|2|0#0,2,4#1#piezas#L","0,2,4|piezas|L","fuera","VERIFIED"),
("relation","1|1,2","1"*257,"si","INCONCLUSIVE"),
("evaluate","1,2|3","invalid","7","REJECTED"),
]
class FunctionOracle(unittest.TestCase):
    def test_independent_cases(self):
        for op,stim,p,z,wanted in CASES:
            with self.subTest(op=op,stim=stim,p=p):
                self.assertEqual(verify(op,stim,p,z).status,wanted)
                self.assertEqual(verify_isolated("function",op,stim,p,z).status,wanted)
    def test_p13_3_context_piecewise_fixtures(self):
        cases=[
            ("piecewise","[0,3]|2|0;(3,6]|5|-9#3#L#lempiras","[0,6]|L|lempiras","6","VERIFIED"),
            ("piecewise","[0,3]|2|0;(3,6]|5|-9#4#L#lempiras","[0,6]|L|lempiras","11","VERIFIED"),
            ("piecewise","[0,3]|2|0;(3,6]|5|-9#4#L#lempiras","[0,6]|L|lempiras","20","REJECTED"),
            ("construct_piecewise","[0,3]|2|0;(3,6]|5|-9","[0,6]","0,0,3,6,closed,closed;3,6,6,21,open,closed","VERIFIED"),
            ("piecewise","[0,2)|0|4;[2,5]|3|1#2#h#L","[0,5]|h|L","7","VERIFIED"),
            ("piecewise","[0,2)|0|4;[2,5]|3|1#2#h#L","[0,5]|h|L","4","REJECTED"),
            ("construct_piecewise","[0,2)|0|4;[2,5]|3|1","[0,5]","0,4,2,4,closed,closed;2,7,5,16,closed,closed","REJECTED"),
            ("piecewise","[0,2]|1|1;(4,6]|2|-3#4#s#u","[0,2] union (4,6]|s|u","fuera","VERIFIED"),
            ("piecewise","[0,2]|1|1;(4,6]|2|-3#5#s#u","[0,2] union (4,6]|s|u","7","VERIFIED"),
            ("piecewise","[0,2]|1|1;(4,6]|2|-3#4#s#u","[0,6]|s|u","5","REJECTED"),
            ("discrete_piecewise","[0,2]|3|2;(2,6]|1|6#0,2,4,6#3#piezas#L","0,2,4,6|piezas|L","fuera","VERIFIED"),
            ("discrete_piecewise","[0,2]|3|2;(2,6]|1|6#0,2,4,6#4#piezas#L","0,2,4,6|piezas|L","10","VERIFIED"),
            ("discrete_piecewise","[0,2]|3|2;(2,6]|1|6#0,2,4,6#3#piezas#L","0,2,4,6|piezas|L","9","REJECTED"),
        ]
        for op,stim,p,z,want in cases:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("function",op,stim,p,z).status)

    def test_construct_graph_exact_equivalence(self):
        # Independent fixtures: same projections are not sufficient.
        stim="[0,2)|1|0;[2,4]|-1|6"
        p="[0,4]"
        cases=[
            ("0,0,2,2,closed,open;2,4,4,2,closed,closed","VERIFIED"),
            ("2,4,4,2,closed,closed;0,0,1,1,closed,closed;1,1,2,2,closed,open","VERIFIED"),
            ("0,0,2,2,closed,closed;2,4,4,2,closed,closed","REJECTED"),
            ("0,0,2,2,closed,open;2,4,4,2,open,closed","REJECTED"),
            ("0,2,2,0,closed,open;2,4,4,2,closed,closed","REJECTED"),
            ("0,0,2,2,closed,open;2,4,4,2,closed,closed;2,2,2,4,closed,closed","REJECTED"),
            ("0,0,2,2,closed,open;2,4,4,2,closed,closed;5,5,5,5,closed,closed","REJECTED"),
        ]
        for answer,wanted in cases:
            with self.subTest(answer=answer):
                self.assertEqual(wanted,verify("construct_piecewise",stim,p,answer).status)
                self.assertEqual(wanted,verify_isolated("function","construct_piecewise",stim,p,answer).status)
        # These two distinct functions share BOTH domain and range exactly.
        self.assertEqual("REJECTED",verify_isolated("function","construct_piecewise","[0,1)|0|2;[1,2]|0|3","[0,2]","0,3,1,3,closed,open;1,2,2,2,closed,closed").status)
        self.assertEqual("VERIFIED",verify("construct_piecewise","[1,1]|0|5","[1,1]","1,5,1,5,closed,closed").status)
        self.assertEqual("REJECTED",verify("construct_piecewise","[1,1]|0|5","[1,1]","1,5,1,5,open,closed").status)
        self.assertEqual("REJECTED",verify("construct_piecewise",stim,"[0,2)",cases[0][0]).status)
        self.assertEqual("REJECTED",verify("construct_piecewise","[0,2]|1|0","[0,2]","0,0,2,2,closed,closed;1,3,1,3,closed,closed").status)
        self.assertEqual("INCONCLUSIVE",verify("construct_piecewise",stim,p,";".join(["0,0,1,1,closed,closed"]*13)).status)

    def test_transform_full_graph_exact_and_negative_scales(self):
        stim="-2,-1,2,3#[-2,1)|2|1;[1,3]|0|4"
        p="[-1,4]"
        z="-1,-5,1,-5,closed,closed;1,-3,4,9,open,closed"
        for answer,want in [(z,"VERIFIED"),("1,-3,4,9,open,closed;-1,-5,1,-5,closed,closed","VERIFIED"),("-1,-5,1,-5,closed,closed;1,-3,2,1,open,closed;2,1,4,9,closed,closed","VERIFIED"),("-1,-5,1,-5,closed,closed;1,9,4,-3,open,closed","REJECTED"),("-1,-5,1,-5,closed,open;1,-3,4,9,closed,closed","REJECTED")]:
            self.assertEqual(want,verify("construct_transform",stim,p,answer).status)
            self.assertEqual(want,verify_isolated("function","construct_transform",stim,p,answer).status)
        stim="1/2,2,-1,1#(-4,0]|-1|2;[2,2]|0|-3"
        p="(-3,-1] union [0,0]"
        z="-3,4,-1,2,open,closed;0,-1/2,0,-1/2,closed,closed"
        self.assertEqual("VERIFIED",verify("construct_transform",stim,p,z).status)
        self.assertEqual("REJECTED",verify("construct_transform",stim,p,"-3,4,-1,2,open,closed").status)
        self.assertEqual("INCONCLUSIVE",verify("construct_transform","1,0,0,0#[0,1]|1|0","[0,1]","0,0,1,1,closed,closed").status)

    def test_bank_review_keys_against_independent_oracle(self):
        # Stored keys are review data, not oracle input beyond submitted answers.
        self.assertEqual(len(POOLS),8)
        self.assertEqual(len(ALL_INDEX),149)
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
                if i["subskill"]:
                    skills.setdefault(i["subskill"],set()).add((i["operation"],i["stimulus"]))
            self.assertTrue(all(len(s)>=2 for s in skills.values()))
            self.assertEqual(3,sum(i["stage"]=="E" and not i.get("retired_from_new_attempts") for i in pool))
            self.assertEqual(len(pool),len({(i["operation"],i["stimulus"]) for i in pool}))

    def test_f43_contextual_transfer_exact_independent(self):
        # Position by accumulated movement, not the bank's expected field.
        from fractions import Fraction
        start=Fraction(1)
        stop=start+3*2
        end=stop-2*3
        self.assertEqual((stop,end),(7,1))
        model="[0,2]|3|1;(2,4]|0|7;(4,7]|-2|15"
        good=f"0,{start},2,{stop},closed,closed;2,{stop},4,{stop},open,closed;4,{stop},7,{end},open,closed"
        for domain,submission,wanted in [
            ("[0,7]",good,"VERIFIED"),
            ("[0,7]",good.replace("7,1,open,closed","7,13,open,closed"),"REJECTED"),
            ("[0,7]",good.replace("4,7,7,1","4,0,7,-6"),"REJECTED"),
            ("[0,7)",good,"REJECTED"),
            ("[0,7]",good.replace(";2,7,4,7,open,closed",""),"REJECTED"),
        ]:
            with self.subTest(domain=domain,submission=submission):
                self.assertEqual(wanted,verify("construct_piecewise",model,domain,submission).status)
                self.assertEqual(wanted,verify_isolated("function","construct_piecewise",model,domain,submission).status)

    def test_timeout_and_invalid_worker(self):
        with patch("mm110_polynomial_worker.subprocess.run",side_effect=subprocess.TimeoutExpired("worker",1)):
            self.assertEqual("INCONCLUSIVE",verify_isolated("function","relation","1|1,2","vacio","si").status)
            self.assertEqual({"status":"RETRY"},assess("m6-f36-a-1","si",0,"vacio"))
        with patch("mm110_polynomial_worker.subprocess.run",return_value=subprocess.CompletedProcess([],0,'["VERIFIED","BOGUS"]','')):
            self.assertEqual("INCONCLUSIVE",verify_isolated("function","relation","1|1,2","vacio","si").status)

    def test_f41_restricted_generator_independent_fixtures(self):
        # Independent exact fixtures; endpoints, gaps, family and parity matter.
        cases=[
            ("x^2#[-3,2)","[-3,2);[0,9]","cuadratica|ninguna","VERIFIED"),
            ("x^3#(-3,3]","(-3,3];(-27,27]","cubica|impar","REJECTED"),
            ("abs(x)#[-5,-2] union [2,5]","[-5,-2] union [2,5];[0,5]","valor_absoluto|par","REJECTED"),
            ("sqrt(x)#(1,16]","(1,16];(1,4]","raiz|ninguna","VERIFIED"),
            ("sqrt(x)#(1,16]","(1,16];[1,4]","raiz|ninguna","REJECTED"),
            ("sqrt(x)#[0,2]","[0,2];[0,1]","raiz|ninguna","INCONCLUSIVE"),
            ("sqrt(x)#[-1,4]","[-1,4];[0,2]","raiz|ninguna","INCONCLUSIVE"),
            ("1/x#[-4,-2] union [2,4]","[-4,-2] union [2,4];[-1/2,-1/4] union [1/4,1/2]","reciproca|impar","VERIFIED"),
            ("1/x#[-4,-2] union [2,4]","[-4,-2] union [2,4];[-1/2,1/2]","reciproca|impar","REJECTED"),
            ("1/x#[-2,2]","[-2,2];[-1,1]","reciproca|impar","INCONCLUSIVE"),
            ("x#[-6,1)","[-6,1);[-6,1)","cuadratica|ninguna","REJECTED"),
        ]
        for stim,p,z,want in cases:
            self.assertEqual(want,verify("generator_match",stim,p,z).status)
            self.assertEqual(want,verify_isolated("function","generator_match",stim,p,z).status)
        self.assertEqual("VERIFIED",verify("generator_restricted","cubica#[-4,-1] union [1,4]","[-4,-1] union [1,4];[-64,-1] union [1,64]","impar").status)

    def test_p08_full_graph_transfer_exact_fixtures(self):
        cases=[
            ["construct_transform","2,-2,1,-1#[-4,-2)|1|0;[0,2]|0|3","[0,1] union (2,3]","0,5,1,5,closed,closed;2,-5,3,-9,open,closed","VERIFIED"],
            ["construct_transform","2,-2,1,-1#[-4,-2)|1|0;[0,2]|0|3","[0,1] union (2,3]","0,5,1,5,closed,closed;2,-5,3,-9,closed,closed","REJECTED"],
            ["construct_transform","-1,2,-2,4#[0,4)|-1|2;[6,6]|0|1","[-2,0) union [1,1]","-2,2,0,6,closed,open;1,3,1,3,closed,closed","VERIFIED"],
            ["construct_transform","-1,2,-2,4#[0,4)|-1|2;[6,6]|0|1","[-2,0) union [1,1]","-2,2,0,6,closed,open","REJECTED"],
            ["construct_piecewise","[-4,-1)|2|1;[-1,2]|0|4;[4,4]|0|-2","[-4,2] union [4,4]","-4,-7,-1,-1,closed,open;-1,4,2,4,closed,closed;4,-2,4,-2,closed,closed","VERIFIED"],
            ["construct_piecewise","[-4,-1)|2|1;[-1,2]|0|4;[4,4]|0|-2","[-4,2] union [4,4]","-4,-7,-1,-1,closed,closed;-1,4,2,4,closed,closed;4,-2,4,-2,closed,closed","REJECTED"],
            ["construct_piecewise","[-3,0)|-1|2;(0,3]|1|-2;[0,0]|0|6","[-3,3]","-3,5,0,2,closed,open;0,-2,3,1,open,closed;0,6,0,6,closed,closed","VERIFIED"],
            ["construct_piecewise","[-3,0)|-1|2;(0,3]|1|-2;[0,0]|0|6","[-3,3]","-3,5,0,2,closed,open;0,-2,3,1,closed,closed","REJECTED"],
        ]
        for op,stim,p,z,want in cases:
            self.assertEqual(want,verify(op,stim,p,z).status)
            self.assertEqual(want,verify_isolated("function",op,stim,p,z).status)

    def test_p07_independent_graph_replacements(self):
        for op,stim,p,z,want in [
            ["preimage","[-1,5]|3|-2#7","[-1,5]","[3,3]","VERIFIED"],
            ["preimage","[-1,5]|3|-2#7","[-1,5]","[-1,5]","REJECTED"],
            ["local_extremum","[-3,1)|-2|3;[1,4]|1|0#1","1","minimo","VERIFIED"],
            ["local_extremum","[-3,1)|-2|3;[1,4]|1|0#1","1","ninguno","REJECTED"],
        ]:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("function",op,stim,p,z).status)

    def test_p07_discrete_domain_model_independence(self):
        for z,want in [("-2,0,5","VERIFIED"),("-2,0,2,5","REJECTED"),("0,5","REJECTED")]:
            with self.subTest(z=z):
                self.assertEqual(want,verify("discrete_domain","3|6|2|-3,-2,0,2,5","-2,0,2,5",z).status)
                self.assertEqual(want,verify_isolated("function","discrete_domain","3|6|2|-3,-2,0,2,5","-2,0,2,5",z).status)

    def test_m6_contextual_transfer_exact_negative_cases(self):
        cases=[
            ("relation_graph","[1,8]#[1,4]|2|-1;[4,8]|0|7","ninguno","si","conflicto","no"),
            ("preimage","[0,2]|2|1;(2,6]|0|5#5","[0,6]","[2,6]","[0,2]","[2,2]"),
            ("discrete_domain","2|-5|4|0,2,3,4,6","3,4,6","3,6","2,3,4,6","3,4,6"),
            ("projection","[-3,-1)|-2|1;[2,4]|0|-4","[-3,-1) union [2,4]","[-4,-4] union (3,7]","[-3,4]","[-4,7]"),
            ("rate","[1,4]|-2|12;(4,9]|1|0#2,8","6,0","0","6,8","-1"),
            ("generator_restricted","cuadratica#[-6,-3) union (3,6]","[-6,-3) union (3,6];(9,36]","par","[-6,-3) union (3,6];[0,36]","ninguna"),
            ("construct_transform","-2,-1,3,1#[-3,0)|2|1;[2,2]|0|-4","[1,1] union (3,6]","1,9,1,9,closed,closed;3,-1,6,11,open,closed","[1,6]","1,9,1,9,closed,closed;3,-1,6,11,closed,closed"),
        ]
        for op,stim,p,z,badp,badz in cases:
            with self.subTest(op=op):
                for step,sol,want in ((p,z,'VERIFIED'),(badp,z,'REJECTED'),(p,badz,'REJECTED')):
                    self.assertEqual(want,verify(op,stim,step,sol).status)
                    self.assertEqual(want,verify_isolated('function',op,stim,step,sol).status)

    def test_f40_absolute_extrema_transfer(self):
        from fractions import Fraction as Q
        from mm110_function_checks import rules,image,preimages
        from mm110_interval_checks import parse
        model="[-7,-3)|2|20;[1,4]|0|-3"
        rr=rules(model)
        self.assertEqual(image(rr),parse("[-3,-3] union [6,14)"))
        self.assertEqual(preimages(rr,Q(-3)),parse("[1,4]"))
        self.assertEqual(preimages(rr,Q(14)),())
        for p,z,want in [
            ("[1,4];vacio","-3;ninguno","VERIFIED"),
            ("[1,2] union (2,4];vacio","-3;ninguno","VERIFIED"),
            ("[1,4];[-3,-3]","-3;14","REJECTED"),
            ("[1,1];vacio","-3;ninguno","REJECTED"),
            ("[1,4);vacio","-3;ninguno","REJECTED"),
            ("[1,4];vacio","1;ninguno","REJECTED"),
            ("[1,4];vacio","-3;14","REJECTED"),
            ("[1,4];[4,4]","-3;-3","REJECTED"),
        ]:
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify("extrema",model,p,z).status)
                self.assertEqual(want,verify_isolated("function","extrema",model,p,z).status)

    def test_f37_shifted_rational_input_transfer(self):
        from fractions import Fraction as Q
        a,h=Q(-7,3),Q(5,6)
        x=a+h
        def f(t):return 7-5*t+3*t*t
        self.assertEqual(x,Q(-3,2))
        self.assertEqual(f(x),Q(85,4))
        self.assertNotEqual(f(x),f(a)+h)
        self.assertNotEqual(f(x),f(a)+f(h))
        model="7,-5,3|-7/3|5/6"
        for p,z,want in [
            ("-3/2","85/4","VERIFIED"),
            ("-9/6","170/8","VERIFIED"),
            ("-7/3","85/4","REJECTED"),
            ("3/2","85/4","REJECTED"),
            ("-3/2",str(f(a)+h),"REJECTED"),
            ("-3/2",str(f(a)+f(h)),"REJECTED"),
            ("-3/2","25/4","REJECTED"),
            ("-3/2","85/2","REJECTED"),
        ]:
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify("shift_evaluate",model,p,z).status)
                self.assertEqual(want,verify_isolated("function","shift_evaluate",model,p,z).status)

    def test_f39_complete_zeros_and_vertical_intercept_transfer(self):
        from fractions import Fraction as Q
        from mm110_function_checks import rules,preimages,values
        from mm110_interval_checks import parse
        model="[-8,-5)|0|0;[-2,1]|2|3;[2,2]|0|0"
        rr=rules(model)
        zero=Q(-3,2)
        self.assertEqual(2*zero+3,0)
        self.assertEqual(2*Q(0)+3,3)
        correct="[-8,-5) union [-3/2,-3/2] union [2,2]"
        self.assertEqual(preimages(rr,Q(0)),parse(correct))
        self.assertEqual(values(rr,Q(0)),{Q(3)})
        self.assertFalse(values(rr,Q(-5)))
        for p,z,want in [
            (correct,"3","VERIFIED"),
            ("[2,2] union [-6,-5) union [-8,-6] union [-6/4,-6/4]","6/2","VERIFIED"),
            ("[-8,-5] union [-3/2,-3/2] union [2,2]","3","REJECTED"),
            ("[-8,-8] union [-3/2,-3/2] union [2,2]","3","REJECTED"),
            ("[-8,-5) union [2,2]","3","REJECTED"),
            ("[-8,-5) union [-3/2,-3/2]","3","REJECTED"),
            (correct,"0","REJECTED"),
            (correct,"fuera","REJECTED"),
        ]:
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify("graph_read",model+"#0",p,z).status)
                self.assertEqual(want,verify_isolated("function","graph_read",model+"#0",p,z).status)
