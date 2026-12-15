"""Independent explicit answer fixtures for all initial M1 items."""
import sys
import unittest
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m1_activities import ITEMS, INDEX, assess_math, public_item, reduced_form, assess, public_assessment

# Authored independently of the bank's expected field; positive and negative answers.
CASES = (
("m1-f02-a-1",3,2),
("m1-f02-b-2","-5","5"),
("m1-f02-c-3",2,4),
("m1-f02-c-4","0","1"),
("m1-f02-t-5",1,3),
("m1-f02-e-6",None,0),
("m1-f03-a-1","5x^2","5x^4"),
("m1-f03-b-2","3x^2+3x-5","3x^2+3x+5"),
("m1-f03-c-3","3x^2-7x+10","3x^2+3x+4"),
("m1-f03-c-4","6x-1","-2x-1"),
("m1-f03-t-5","4x^2+5x-8","4x^2+5x+8"),
("m1-f03-e-6","2x-2","14x^3+2x-2"),
("m1-f04-a-1","-6x^3","-6x^2"),
("m1-f04-b-2","2x^2+6x","2x^2+3"),
("m1-f04-c-3","2x^2+7x-15","2x^2+13x-15"),
("m1-f04-c-4","x^3-5x+2","x^3-5x-2"),
("m1-f04-t-5","2x^2+5x+2","2x^2+2"),
("m1-f04-e-6","3x^2-10x-8","3x^2-8"),
("m1-f05-a-1","x^2+6x+9","x^2+9"),
("m1-f05-b-2","x^2-49","x^2+49"),
("m1-f05-c-3","4x^2-12x+9","4x^2+9"),
("m1-f05-c-4","x^3-6x^2+12x-8","x^3-8"),
("m1-f05-t-5","20x","10x"),
("m1-f05-e-6","9x^2+12x+4","9x^2+4"),
("m1-f06-a-1",["x","x+3"],["1","x^2+3x"]),
("m1-f06-b-2",["x+4","x-4"],["x+4","x+4"]),
("m1-f06-c-3",["x+3","2x+1"],["2x+3","x+1"]),
("m1-f06-c-4",["x+2","x^2-9"],["x+2","x^2+9"]),
("m1-f06-t-5",["x+3","x+5"],["x+1","x+15"]),
("m1-f06-e-6",["x-3","x^2+3x+9"],["x-3","x^2-3x+9"]),
("m1-f07-a-1",["x+3","0"],["x+2","0"]),
("m1-f07-b-2",["x+3","1"],["x+2","1"]),
("m1-f07-c-3",["x^2+x-1","0"],["x^2-1","0"]),
("m1-f07-c-4",["x^2+1","2"],["x^2","x^2+3"]),
("m1-f07-t-5",["x^2-x+5","-2"],["x^2-x+5","2"]),
("m1-f07-e-6",["2x^2-x+1","-6"],["2x^2-x+1","6"]),
("m1-f02-t-v2",2,4),
("m1-f02-t-v3","3","0"),
("m1-f02-e-v2",0,None),
("m1-f02-e-v3","-4","4"),
("m1-f03-t-v2","2x^3-3x+10","2x^3-3x-2"),
("m1-f03-t-v3","2x^2+2x-5","x^2+2x-5"),
("m1-f03-e-v2","-5x^2+7","-5x^2+5"),
("m1-f03-e-v3","x^2+3x-3","x^2-7x-3"),
("m1-f04-t-v2","3x^2+11x+6","3x^2+6"),
("m1-f04-t-v3","2x^3-3x^2+4x","2x^3+3x^2+4x"),
("m1-f04-e-v2","6x^2-19x+10","6x^2-19x-10"),
("m1-f04-e-v3","x^3-2x^2-x+2","x^3-2x^2+x+2"),
("m1-f05-t-v2","12x+36","36"),
("m1-f05-t-v3","4x^2-9","4x^2+9"),
("m1-f05-e-v2","8x^3+12x^2+6x+1","8x^3+1"),
("m1-f05-e-v3","9x^2-16","9x^2+16"),
("m1-f06-t-v2",["x+5","x+4"],["x+2","x+10"]),
("m1-f06-t-v3",["3x","x-4"],["3x","x+4"]),
("m1-f06-e-v2",["x+2","x^2-2x+4"],["x+2","x^2+2x+4"]),
("m1-f06-e-v3",["2x-3","2x-3"],["2x+3","2x-3"]),
("m1-f07-t-v2",["x^2+1","2"],["x^2+1","-2"]),
("m1-f07-t-v3",["2x^2+1","4"],["2x^2+1","5"]),
("m1-f07-e-v2",["x^2+2x","6"],["x^2-2x","6"]),
("m1-f07-e-v3",["0","x^2+3"],["1","x^2+3"]),
("m1-f02-b-class-rational","sí","no"),
("m1-f02-b-class-negative","no","sí"),
("m1-f02-b-class-hole","no","sí"),
("m1-f07-c-remainder-value",["2x+5","6"],["2x+5","-6"]),
("m1-f07-c-factor-zero",["x^2-2x","0"],["x^2+2x","0"]),
("m1-f07-c-factor-nonzero",["3x-5","6"],["3x-5","0"]),
("m1-f06-c-content-positive",["6","2x^2+3x+5"],["3","4x^2+6x+10"]),
("m1-f06-c-content-negative",["5","-3x^3+5x"],["-5","3x^3-5x"]),
("m1-f06-c-content-one",["1","7x^2-10x+3"],["1","7x^2+10x+3"]),
("m1-f07-c-synthetic-missing",["3x^2+6x+8","17"],["3x^2+6x+8","-17"]),
("m1-f07-c-synthetic-sign",["2x^2+x-1","-6"],["2x^2+x-1","6"]),

("m1-f05-c-repair-cube","x^3+18x^2+108x+216","x^3+216"),
("m1-f06-c-perfect-square",["3x+5","3x+5"],["3x-5","3x+5"]),
("m1-f06-c-sum-cubes",["2x+5","4x^2-10x+25"],["2x+5","4x^2+10x+25"]),
("m1-f06-c-difference-cubes",["3x-4","9x^2+12x+16"],["3x-4","9x^2-12x+16"]),
("m1-f02-e-v4","no","sí"),
("m1-f03-e-v4","-7x+13","3x+1"),
("m1-f04-e-v4","x^3-7x+6","x^3-3x+6"),
("m1-f05-e-v4","27x^3+54x^2+36x+8","27x^3+8"),
("m1-f06-e-v4",["6","-3x^4+5x^2-7"],["3","-6x^4+10x^2-14"]),
("m1-f07-e-v4",["4x^2-12x","0"],["4x^2+12x","0"]),
("m1-f02-e-v5","sí","no"),
("m1-f03-e-v5","5x^4+8x^2-12","5x^4-2x^2-4"),
("m1-f04-e-v5","2x^3+7x^2-x-12","2x^3+7x^2+x-12"),
("m1-f05-e-v5","64x^3-144x^2+108x-27","64x^3-27"),
("m1-f06-e-v5",["1","-14x^3+21x^2-25"],["7","-2x^3+3x^2-25/7"]),
("m1-f07-e-v5",["5x^3+10x^2+20x+38","79"],["5x^3+10x^2+20x+38","-79"]),
("m1-f02-e-v6","no","sí"),
("m1-f03-e-v6","8x^3-7","8x^3+10x-7"),
("m1-f04-e-v6","3x^3+4x^2-3x+2","3x^3+4x^2+3x+2"),
("m1-f05-e-v6","64x^3+240x^2+300x+125","64x^3+125"),
("m1-f06-e-v6",["4x+7","4x+7"],["4x-7","4x-7"]),
("m1-f07-e-v6",["2x^2-x-2","7"],["2x^2-x-2","0"]),
("m1-f02-e-v7","no","sí"),
("m1-f03-e-v7","7x^3-11x^2+11","7x^3-11x^2+1"),
("m1-f04-e-v7","6x^3-11x^2+5x-28","6x^3+11x^2+5x-28"),
("m1-f05-e-v7","125x^3-150x^2+60x-8","125x^3-8"),
("m1-f06-e-v7",["5x-4","3x+7"],["5x+4","3x+7"]),
("m1-f07-e-v7",["4x^2+5x+20","49"],["4x^2+5x+20","0"]),
)

class M1BankTests(unittest.TestCase):
    def test_transfer_prompts_do_not_expose_intermediate_results(self):
        leaked={
            "m1-f02-t-5":("disminuye el grado","Los términos cúbicos iguales se cancelan"),
            "m1-f02-t-v2":("no es de cuarto grado","Los coeficientes de x^4 se cancelan"),
            "m1-f02-t-v3":("3x","los productos cruzados son opuestos y se cancelan","obtener 4x"),
            "m1-f07-t-v3":("residuo 4","grado cero"),
            "m1-f03-t-v2":("+6",),
            "m1-f04-t-v2":("11x","2x","9x"),
            "m1-f05-t-v2":("12x","6x","De dónde procede el término lineal","los términos cuadrados comunes se cancelan"),
            "m1-f06-t-v3":("3x",),
        }
        independent={ident:(correct,incorrect) for ident,correct,incorrect in CASES}
        for ident,forbidden in leaked.items():
            with self.subTest(item=ident):
                item=INDEX[ident]
                public=public_item(ident)
                self.assertEqual("T",item["stage"])
                self.assertNotIn("expected",public)
                self.assertNotIn("explanation",public)
                preview=public["reasoning_prompt"]+" "+" ".join(public["choices"])
                for phrase in forbidden:
                    self.assertNotIn(phrase,preview)
                good,bad=independent[ident]
                key=item["correct_reason"]
                self.assertTrue(assess(ident,good,key)["eligible_evidence"])
                self.assertFalse(assess(ident,bad,key)["accepted"])
                self.assertFalse(assess(ident,good,(key+1)%3)["accepted"])
    def test_exam_preview_does_not_supply_computed_answers(self):
        leaked={
            "m1-f04-e-6":("-10x","coeficiente lineal negativo"),
            "m1-f05-e-6":("12x",),
            "m1-f07-e-v3":("cociente es cero",),
            "m1-f04-e-v4":("−2x² y 2x²","desaparece el término cuadrático"),
            "m1-f05-e-v4":("54x²",),
            "m1-f07-e-v4":("P(−3)=0",),
            "m1-f06-e-v6":("56x=2(4x)(7)",),
            "m1-f07-e-v6":("P(−1)=7",),
            "m1-f02-e-v7":("regla reducida x−3",),
            "m1-f03-e-v7":("=11","=1","=-11"),
            "m1-f06-e-v7":("35x","12x","23x"),
            "m1-f07-e-v7":("residuo 49",),
        }
        independent={ident:(correct,incorrect) for ident,correct,incorrect in CASES}
        for ident,forbidden in leaked.items():
            with self.subTest(item=ident):
                item=INDEX[ident];public=public_item(ident)
                preview=public["reasoning_prompt"]+" "+" ".join(public["choices"])
                for phrase in forbidden:self.assertNotIn(phrase,preview)
                good,bad=independent[ident];key=item["correct_reason"]
                result=assess(ident,good,key)
                self.assertEqual({"status":"RECORDED"},public_assessment(result))
                self.assertTrue(result["private_assessment"]["accepted"])
                self.assertFalse(assess(ident,bad,key)["private_assessment"]["accepted"])
                self.assertFalse(assess(ident,good,(key+1)%3)["private_assessment"]["accepted"])

    def test_inventory(self):
        self.assertEqual(len(ITEMS),99)
        self.assertEqual(set(INDEX),{x[0] for x in CASES})
        for family in ("F02","F03","F04","F05","F06","F07"):
            self.assertEqual(Counter(i["stage"] for i in ITEMS if i["family"]==family),
                             Counter({"A":1,"B":4 if family=="F02" else 1,"C":7 if family=="F07" else 8 if family=="F06" else 3 if family=="F05" else 2,"T":3,"E":7}))
    def test_public_fields(self):
        for item in ITEMS:
            with self.subTest(id=item["id"]):
                self.assertEqual(set(public_item(item["id"])),{"id","family","stage","operation","prompt","reasoning_prompt","choices"})
    def test_required_form(self):
        cases=[("m1-f04-c-3","(2x-3)(x+5)"),
               ("m1-f04-c-3","2x^2+10x-3x-15"),
               ("m1-f03-a-1","8x^2-3x^2"),
               ("m1-f05-c-4","(x-2)^3"),
               ("m1-f07-c-4",["x^2+2-1","2"])]
        for item,answer in cases:
            with self.subTest(item=item,answer=answer):
                v=assess_math(item,answer)
                self.assertEqual((v.status,v.reason),("REJECTED","REQUIRED_REDUCED_FORM"))
    def test_alternative_forms(self):
        for item,answer in [("m1-f04-c-3","-15+7x+2x^2"),
                            ("m1-f04-c-3","2*x^2+7*x-15"),
                            ("m1-f06-b-2",["2x-8","1/2x+2"])]:
            with self.subTest(item=item,answer=answer):
                self.assertEqual(assess_math(item,answer).status,"VERIFIED")
    def test_limits_and_invalid(self):
        for item,answer,status in [
            ("m1-f02-a-1",True,"REJECTED"),
            ("m1-f02-b-2","x-x-5","REJECTED"),
            ("m1-f04-c-3","x"*257,"INCONCLUSIVE"),
            ("m1-f07-c-4",["x^2+1"],"REJECTED"),
            ("m1-f06-b-2",["x-4","x+4","1"],"REJECTED")]:
            with self.subTest(item=item,answer=answer):
                self.assertEqual(assess_math(item,answer).status,status)

def make_test(item,correct,wrong):
    def test(self):
        self.assertEqual(assess_math(item,correct).status,"VERIFIED")
        self.assertEqual(assess_math(item,INDEX[item]["expected"]).status,"VERIFIED")
        self.assertEqual(assess_math(item,wrong).status,"REJECTED")
    return test

for item,correct,wrong in CASES:
    setattr(M1BankTests,"test_"+item.replace("-","_"),make_test(item,correct,wrong))

class M1ReasoningTests(unittest.TestCase):
    def test_all_items_reasoning(self):
        # Independently specified correct option indices for the current 60 items.
        keys=(0,1,2,0,1,2,0,1,2,0,1,2,0,1,2,0,1,2,0,1,2,0,1,2,0,1,2,0,1,2,0,1,2,0,1,2,1,0,0,1,2,1,0,2,0,2,1,0,2,1,1,2,1,0,2,0,0,2,1,0,0,1,2,0,1,2,0,1,2,0,1,0,0,1,2,1,2,0,1,2,0,0,1,2,0,1,2,1,2,0,1,2,0)
        keys=keys+(1,0,2,0,0,1)
        self.assertEqual(len(keys),len(CASES))
        for (item,correct,wrong),key in zip(CASES,keys):
            with self.subTest(item=item):
                data=INDEX[item]
                self.assertEqual(data["correct_reason"],key)
                self.assertEqual(len(set(data["choices"])),3)
                good=assess(item,correct,key)
                bad_reason=assess(item,correct,(key+1)%3)
                bad_math=assess(item,wrong,key)
                if data["stage"]=="E":
                    for result in (good,bad_reason,bad_math):
                        self.assertEqual(public_assessment(result),{"status":"RECORDED"})
                    self.assertTrue(good["private_assessment"]["accepted"])
                    self.assertFalse(bad_reason["private_assessment"]["accepted"])
                    self.assertFalse(bad_math["private_assessment"]["accepted"])
                else:
                    self.assertTrue(good["accepted"])
                    self.assertFalse(bad_reason["accepted"])
                    self.assertFalse(bad_math["accepted"])
                    self.assertEqual(good["eligible_evidence"],data["stage"] in ("C","T"))
                    self.assertFalse(assess(item,correct,key,True)["eligible_evidence"])
    def test_reasoning_input(self):
        for reason in (True,None,"0",-1,3):
            with self.assertRaises(ValueError):
                assess("m1-f02-a-1",3,reason)
        with self.assertRaises(ValueError):
            assess("m1-f02-e-6",None,2,True)
    def test_retry_and_invalid_do_not_reveal_solution(self):
        self.assertEqual(assess("m1-f04-c-3","x"*257,2),{"status":"RETRY"})
        self.assertEqual(assess("m1-f02-a-1",True,0),{"status":"INVALID_INPUT"})

class ClassificationBoundaryTests(unittest.TestCase):
    def test_classification_is_not_parser_rejection(self):
        from mm110_polynomial_worker import verify_isolated
        for expression,claim,status in [
            ("1/(x-2)","no","VERIFIED"),
            ("x/x","sí","REJECTED"),
            ("(x^2-49)/(x-7)","no","VERIFIED"),
            ("(2x^2+10x)/(x+5)","sí","REJECTED"),
            ("(x^2+3x-18)/(x+6)","no","VERIFIED"),
            ("1/(x^2+1)","no","INCONCLUSIVE"),
            ("1/(x-x)","no","INCONCLUSIVE"),
            ("(x+2)/(x+2)+3","no","VERIFIED"),
            ("x^17","no","INCONCLUSIVE"),
            ("sqrt(x)","no","INCONCLUSIVE"),
            ("x+","no","INCONCLUSIVE"),
            ("x^2","maybe","REJECTED"),
            ("-3/5","sí","VERIFIED"),
        ]:
            with self.subTest(expression=expression):
                self.assertEqual(verify_isolated("classification",expression,claim).status,status)

    def test_numeric_content_boundary(self):
        from mm110_polynomial_worker import verify_isolated
        for expression, factor, quotient, status in [
            ("12x^2+18x+30","6","2x^2+3x+5","VERIFIED"),
            ("12x^2+18x+30","3","4x^2+6x+10","REJECTED"),
            ("12x^2+18x+30","x","1","REJECTED"),
            ("0","1","0","REJECTED"),
            ("1/2x+1","1","1/2x+1","REJECTED"),
            ("x^17","1","x^17","INCONCLUSIVE"),
        ]:
            with self.subTest(expression=expression,factor=factor):
                self.assertEqual(verify_isolated("constant_factor",expression,factor,quotient).status,status)
