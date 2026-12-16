"""Reserved bank: independent mathematical fixtures, first-exposure controls."""
import sys
import tempfile
import unittest
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m1_activities import INDEX, RESERVED, RESERVED_INDEX, assess_reserved, public_item
from mm110_m1_store import Store

# Independent answer / incorrect answer / canonical conceptual option.
FIXTURES = {
"F02": [(3,5,1),(None,0,2),("-2","2",0),("0","1",2),(0,None,1),(1,3,0)],
"F03": [("2x^3+5x^2+6","2x^3+5x^2+8x+6",2),("x^2-3x+2","1/2x^2-3x+2",0),("-x^3+3x^2+5","-x^3-7x^2-3",1),("3x^2-5x-5","3x^2+5x-9",2),("5x^2+6x+5","5x^2-2x+5",0),("5x^3+5x-3","5x^3+5x+19",1)],
"F04": [("-6x^4+2x^3-8x^2","-6x^4-2x^3-8x^2",2),("3x^3-6x^2+9x","3x^2-6x+9",1),("2x^2-11x-21","2x^2-17x-21",0),("x^3+4x^2+x-6","x^3+4x^2+3x-6",2),("2x^2+13x+20","2x^2+20",1),("3x^2+17x-6","3x^2+19x-6",0)],
"F05": [("16x^2-8x+1","16x^2+1",1),("x^2-81","x^2+81",2),("x^3+12x^2+48x+64","x^3+64",0),("27x^3-27x^2+9x-1","27x^3-1",1),("28x","14x",2),("6x+9","9",0)],
"F06": [(["5x","x+3"],["5x","x-3"],1),(["3x-5","3x+5"],["3x-5","3x-5"],2),(["3x+1","2x+3"],["3x+3","2x+1"],0),(["x+5","x^2+4"],["x+5","x^2-4"],1),(["x+4","x+7"],["x+2","x+14"],2),(["2x","x+5"],["2x","x-5"],0)],
"F07": [(["x^2+x-6","7"],["x^2+x-6","-7"],1),(["2x^2-x","-5"],["2x^2-x","5"],2),(["x^2+1","5"],["x^2","x^2+7"],0),(["0","3x^2+2"],["1","3x^2+2"],1),(["2x^2+x+2","2"],["2x^2+x+2","-2"],2),(["x^2","x+5"],["x^2+1","-x^2-x+5"],0)]
}

RECOVERY_FIXTURES = {
    "m1-f03-reserve-t-4": ("x^2-3x+13","x^2-3x-5",0),
    "m1-f02-reserve-c1-3": ("no","sí",0),
    "m1-f02-reserve-t-3": ("sí","no",1),
    "m1-f06-reserve-c1-3": (["12","-2x^3+3x^2-5"],["6","-4x^3+6x^2-10"],1),
    "m1-f06-reserve-t-3": (["6","3x^2-7x+5"],["3","6x^2-14x+10"],0),
    "m1-f07-reserve-c1-3": (["4x^2+8x+13","28"],["4x^2+8x+13","-28"],1),
    "m1-f07-reserve-t-3": (["2x^2-4x","0"],["2x^2+4x","0"],2),
    "m1-f05-reserve-c1-3": ("25x^2+20x+4","25x^2+4",0),
    "m1-f06-reserve-c2-3": (["4x-5","4x-5"],["4x+5","4x-5"],1),
    "m1-f06-reserve-c1-4": (["3x+2","9x^2-6x+4"],["3x+2","9x^2+6x+4"],2),
    "m1-f06-reserve-c1-5": (["4x-5","16x^2+20x+25"],["4x-5","16x^2-20x+25"],0),
    "m1-f04-reserve-t-5": ("2x^3+5x^2-76x+96","2x^3+5x^2-64x+96",0),
    "m1-f05-reserve-t-5": ("108x^2+16","16",0),
    "m1-f06-reserve-t-9": (["5x-4","7x+3"],["5x+4","7x-3"],0),
    "m1-f07-reserve-t-11": (["3/2x^2+2x-7/4","13/2"],["3/2x^2+2x-7/4","0"],0),
    "m1-f02-reserve-c1-8": ("no","sí",0),
    "m1-f02-reserve-t-8": ("no","sí",0),
    "m1-f02-reserve-c1-7": ("no","sí",0),
    "m1-f02-reserve-t-7": ("no","sí",0),
    "m1-f02-reserve-t-6": ("no","sí",0),
    "m1-f05-reserve-c1-7": ("27x^3+108x^2+144x+64","27x^3+64",1),
    "m1-f06-reserve-c1-9": (["7","3x^3+5x^2+7"],["1","21x^3+35x^2+49"],0),
    "m1-f06-reserve-c1-10": (["1","15x^3+22x-35"],["5","3x^3+22/5x-7"],1),
    "m1-f06-reserve-t-8": (["1","8x^3-14x+15"],["2","4x^3-7x+15/2"],2),
    "m1-f07-reserve-c1-7": (["2x^2-x-1","0"],["2x^2+x-1","0"],0),
    "m1-f07-reserve-c1-8": (["3x+8","11"],["3x+8","0"],1),
    "m1-f07-reserve-t-10": (["2x^2-7x+19","-45"],["2x^2-7x+19","0"],2),
    "m1-f02-reserve-t-5": ("no","sí",0),
    "m1-f02-reserve-c1-6": ("sí","no",1),
    "m1-f05-reserve-t-4": ("8x^3+60x^2+150x+125","8x^3+125",2),
    "m1-f06-reserve-t-5": (["6x+7","6x+7"],["6x-7","6x-7"],0),
    "m1-f06-reserve-t-6": (["6x+5","36x^2-30x+25"],["6x+5","36x^2+30x+25"],1),
    "m1-f06-reserve-t-7": (["7x-2","49x^2+14x+4"],["7x-2","49x^2-14x+4"],2),
    "m1-f07-reserve-t-7": (["2x^2+7x+14","46"],["2x^2+7x+14","-46"],0),
    "m1-f07-reserve-t-8": (["2x^3-4x^2+8x-21","51"],["2x^3-4x^2+8x-21","-51"],1),
    "m1-f07-reserve-t-9": (["3x^2-14x+57","-220"],["3x^2-14x+57","220"],2),
    "m1-f02-reserve-c2-3": ("5","11",0),
    "m1-f03-reserve-c1-3": ("x^3-5x+5","x^3+9x+5",1),
    "m1-f03-reserve-c2-3": ("4x^4-2x^2+8","4x^4+2x^2-2",2),
    "m1-f03-reserve-t-3": ("7x+7","10x^4+7x+7",0),
    "m1-f04-reserve-c1-3": ("4x^4-6x^3+2x^2","4x^4-9x^3+2x^2",1),
    "m1-f04-reserve-c2-3": ("x^3+2x^2-5x+12","x^3+2x^2+5x+12",2),
    "m1-f04-reserve-t-3": ("4x^2+17x-15","4x^2+23x-15",0),
    "m1-f05-reserve-c2-3": ("8x^3-60x^2+150x-125","8x^3-60x^2-150x-125",1),
    "m1-f05-reserve-t-3": ("16x+64","64",2),
    "m1-f07-reserve-c2-3": (["2x^2+1","-5x+6"],["2x^2+1","5x+6"],0),
    "m1-f02-reserve-c1-4": (None,0,0),
    "m1-f02-reserve-c2-4": ("0","2",1),
    "m1-f02-reserve-c1-5": ("no","sí",2),
    "m1-f02-reserve-t-4": ("sí","no",0),
    "m1-f04-reserve-c1-4": ("-6x^5+12x^3-15x^2","-6x^5+4x-5",1),
    "m1-f04-reserve-c2-4": ("-6x^2+19x-10","-6x^2-11x-10",2),
    "m1-f04-reserve-t-4": ("6x^2+25x+14","6x^2+14",0),
    "m1-f05-reserve-c1-4": ("4x^2+28x+49","4x^2+49",1),
    "m1-f05-reserve-c1-5": ("25x^2-9","25x^2+9",2),
    "m1-f05-reserve-c2-4": ("8x^3+36x^2+54x+27","8x^3+27",0),
    "m1-f05-reserve-c1-6": ("49x^2-28x+4","49x^2+4",1),
    "m1-f06-reserve-c1-6": (["4x-7","4x+7"],["4x-7","4x-7"],2),
    "m1-f06-reserve-c2-4": (["3x+1","4x-5"],["3x-1","4x+5"],0),
    "m1-f06-reserve-c2-5": (["x-3","2x^2+5"],["x+3","2x^2+5"],1),
    "m1-f06-reserve-t-4": (["x-5","x+4"],["x+5","x-4"],2),
    "m1-f06-reserve-c2-6": (["5x+6","5x+6"],["5x-6","5x-6"],0),
    "m1-f06-reserve-c1-7": (["2x+7","4x^2-14x+49"],["2x+7","4x^2+14x+49"],1),
    "m1-f06-reserve-c1-8": (["5x-6","25x^2+30x+36"],["5x-6","25x^2-30x+36"],2),
    "m1-f07-reserve-c1-4": (["3x^2+4x+13","22"],["3x^2+4x+13","-22"],0),
    "m1-f07-reserve-c1-5": (["2x^2+x+1","-4"],["2x^2+x+1","4"],1),
    "m1-f07-reserve-c2-4": (["0","5x-4"],["1","5x-4"],2),
    "m1-f07-reserve-t-4": (["3x^2+x+5","-4"],["3x^2+x+5","4"],0),
    "m1-f07-reserve-t-5": (["2x^2+3","2x+1"],["2x^2+3","-2x+1"],1),
    "m1-f07-reserve-c1-6": (["5x^2-5x+7","-8"],["5x^2-5x+7","8"],2),
    "m1-f07-reserve-t-6": (["3x^2+9x","0"],["3x^2-9x","0"],0),
}

def key_for(item):
    if item["id"] in RECOVERY_FIXTURES:
        correct,wrong,canonical=RECOVERY_FIXTURES[item["id"]]
        return correct,wrong,item["choices"].index(RESERVED_INDEX[item["id"]]["choices"][canonical])
    slot=RESERVED_INDEX[item["id"]]["slot"]
    n=int(item["id"].rsplit("-",1)[1])-1
    if n not in (0,1):
        raise AssertionError("Missing independent reserved fixture: "+item["id"])
    correct,wrong,canonical=FIXTURES[item["family"]][("C1","C2","T").index(slot)*2+n]
    return correct,wrong,item["choices"].index(RESERVED_INDEX[item["id"]]["choices"][canonical])

class ReservedTests(unittest.TestCase):
    def test_reserved_transfer_previews_do_not_supply_solved_intermediates(self):
        from mm110_m1_activities import reserved_public_item
        # Contract: the student must still calculate the value or factor,
        # not read it from the pre-submit reasoning options.
        leaks={
            "m1-f02-reserve-t-1":("queda 5","constante no nula","grado cero"),
            "m1-f02-reserve-t-2":("reducción del grado","Se cancelan los términos cúbicos y cuadráticos"),
            "m1-f03-reserve-t-1":("aumenta el coeficiente lineal","Se resta el coeficiente negativo -4"),
            "m1-f03-reserve-t-3":("Se cancelan por tener coeficientes opuestos",),
            "m1-f05-reserve-t-1":("Los cuadrados de x y las constantes",),
            "m1-f05-reserve-t-5":("Los términos cuadráticos mixtos y las constantes",),
            "m1-f06-reserve-t-6":("término mixto negativo",),
            "m1-f02-reserve-t-7":("−5","−10"),
            "m1-f02-reserve-t-8":("−19/7","19/7"),
            "m1-f04-reserve-t-1":("8x","5x"),
            "m1-f04-reserve-t-4":("21x","4x"),
            "m1-f05-reserve-t-3":("8x","queda un término lineal","Los términos mixtos del cuadrado mayor permanecen"),
            "m1-f06-reserve-t-2":("2x",),
            "m1-f06-reserve-t-3":("−7 y 5",),
            "m1-f06-reserve-t-4":("−5 y 4","5 y −4","−2 y 10"),
            "m1-f06-reserve-t-5":("6x",),
            "m1-f06-reserve-t-7":("7x−2","término mixto positivo"),
            "m1-f06-reserve-t-8":("15 no es divisible","MCD total es 1"),
            "m1-f06-reserve-t-9":("15x","28x","−420"),
            "m1-f07-reserve-t-2":("residuo lineal","grado uno"),
            "m1-f07-reserve-t-3":("P(−2)=0",),
            "m1-f07-reserve-t-4":("(x−1)(3x²","−4"),
            "m1-f07-reserve-t-5":("2x+1",),
            "m1-f07-reserve-t-6":("P(3)=0",),
            "m1-f07-reserve-t-8":("2,0,0,−5,9",),
            "m1-f07-reserve-t-9":("−4, porque",),
            "m1-f07-reserve-t-10":("−45",),
            "m1-f07-reserve-t-11":("x−1/2","4(x−1/2)","por 4"),
        }
        self.assertEqual(28,len(leaks))
        for item_id,forbidden in leaks.items():
            with self.subTest(item=item_id):
                item=RESERVED_INDEX[item_id]
                self.assertEqual("T",item["slot"])
                preview=reserved_public_item(item_id)
                self.assertNotIn("expected",preview)
                self.assertNotIn("explanation",preview)
                text=preview["reasoning_prompt"]+" "+" ".join(preview["choices"])
                for snippet in forbidden:
                    self.assertNotIn(snippet,text)
                right,wrong,key=key_for(item)
                self.assertEqual(item["expected"],right)
                self.assertEqual(item["correct_reason"],key)
                self.assertTrue(assess_reserved(item_id,right,key)["accepted"])
                self.assertFalse(assess_reserved(item_id,wrong,key).get("accepted",False))
                self.assertFalse(assess_reserved(item_id,right,(key+1)%3).get("accepted",False))
    def test_f02_unassisted_reasoning_keeps_computations_private(self):
        from mm110_m1_activities import reserved_public_item
        from mm110_m1_store import active_reserved
        leaks={
            "c1-2":("no tiene grado cero","no queda ningún coeficiente"),
            "c1-3":("x=4","denominador se anula"),
            "c1-4":("se anulan todos","queda un término constante"),
            "c1-5":("no se admite","1/x³"),
            "c1-8":("11/3","3x+11"),
            "c2-1":("-6x","4x"),
            "c2-2":("es cero","no aparezca"),
            "c2-3":("8x","3x"),
            "c2-4":("cero","no aparece"),
            "t-3":("no lo impide",),
            "t-6":("x=0","1/x⁴","indefinido"),
        }
        active=active_reserved("F02")
        self.assertEqual(18,len(active))
        for item in active:
            ident=item["id"]
            with self.subTest(item=ident):
                preview=reserved_public_item(ident)
                self.assertFalse({"expected","explanation","correct_reason"} & preview.keys())
                text=" ".join([preview["reasoning_prompt"],*preview["choices"]]).casefold()
                for part in leaks.get(ident.removeprefix("m1-f02-reserve-"),()):
                    self.assertNotIn(part,text)
                good,bad,key=key_for(item)
                result=assess_reserved(ident,good,key)
                self.assertTrue(result["eligible_evidence"])
                self.assertEqual(item["explanation"],result["feedback"])
                self.assertFalse(assess_reserved(ident,bad,key)["accepted"])
                self.assertFalse(assess_reserved(ident,good,(key+1)%3)["accepted"])

    def test_independent_reserves_do_not_disclose_computed_terms(self):
        from mm110_m1_store import active_reserved
        from mm110_m1_activities import reserved_public_item
        # Only reasoning is screened, never strip the mathematical stimulus.
        leaks={
            "F03":{"c1-1":"desaparece","c1-3":"3/4","c2-2":"se resta 5","c2-3":"cero","t-2":"8 y -11"},
            "F04":{"c1-1":"cúbico es positivo","c1-3":"−6","c2-1":"-14x","c2-3":"−8x","c2-4":"15x"},
            "F05":{"c1-1":"-8x","c1-4":"28x","c1-5":"15x","c1-6":"−28x","c1-7":"3(3x)","c2-1":"3 y 3",
                   "c2-2":"positivo, negativo","c2-3":"lineal es positivo","c2-4":"36x"},
            "F06":{"c1-1":"5x","c1-3":"12","c1-6":"4x","c1-7":"negativo, para","c1-8":"+30x",
                   "c1-9":"divisor 7","c1-10":"mcd total es 1","c2-1":"9x","c2-2":"x+5","c2-3":"4x",
                   "c2-4":"−15x","c2-5":"x−3","c2-6":"5x"},
            "F07":{"c1-1":"x=-1","c1-3":"4, 0","c1-4":"p(2)","c1-5":"−3","c1-6":"5, 0",
                   "c1-7":"p(−3)=0","c1-8":"=11","c2-2":"no hay cociente","c2-3":"residuo lineal","c2-4":"cociente es cero"},
        }
        seen=set()
        for family,examples in leaks.items():
            for item in active_reserved(family):
                ident=item["id"]
                slot=ident.split("reserve-")[1]
                if slot not in examples:continue
                seen.add((family,slot))
                with self.subTest(item=ident):
                    a=reserved_public_item(ident)
                    self.assertEqual(item["prompt"],a["prompt"])
                    self.assertEqual(3,len(set(a["choices"])))
                    self.assertFalse({"expected","explanation","correct_reason"} & a.keys())
                    self.assertNotIn(examples[slot]," ".join([a["reasoning_prompt"],*a["choices"]]).casefold())
                    good,bad,k=key_for(item)
                    self.assertTrue(assess_reserved(ident,good,k)["eligible_evidence"])
                    self.assertFalse(assess_reserved(ident,bad,k)["accepted"])
                    for other in {0,1,2}-{k}:
                        self.assertFalse(assess_reserved(ident,good,other)["accepted"])
        self.assertEqual(42,len(seen))

    def test_inventory_and_isolation(self):
        self.assertEqual(len(RESERVED),107)
        self.assertEqual(len(RESERVED_INDEX),107)
        self.assertFalse(set(INDEX)&set(RESERVED_INDEX))
        for family in FIXTURES:
            self.assertEqual(Counter(i["slot"] for i in RESERVED if i["family"]==family),{"F02":{"C1":8,"C2":4,"T":8},"F03":{"C1":3,"C2":3,"T":4},"F04":{"C1":4,"C2":4,"T":5},"F05":{"C1":7,"C2":4,"T":5},"F06":{"C1":10,"C2":6,"T":9},"F07":{"C1":8,"C2":4,"T":11}}[family])
        for item in RESERVED:
            with self.assertRaises(KeyError):
                public_item(item["id"])

    def test_fixture_lookup_covers_every_registered_item(self):
        base={f"m1-{family.lower()}-reserve-{slot}-{n}"
              for family in FIXTURES for slot in ("c1","c2","t") for n in (1,2)}
        self.assertFalse(base & set(RECOVERY_FIXTURES))
        self.assertEqual(set(RESERVED_INDEX),base | set(RECOVERY_FIXTURES))
        for i in RESERVED:
            with self.subTest(item=i["id"]):
                public={**i,"choices":list(reversed(i["choices"]))}
                correct,wrong,key=key_for(public)
                self.assertEqual(correct,i["expected"])
                self.assertEqual(public["choices"][key],i["choices"][i["correct_reason"]])
    def test_all_reserved_items(self):
        for family,fixtures in FIXTURES.items():
            for k,(answer,wrong,key) in enumerate(fixtures):
                item=f"m1-{family.lower()}-reserve-{('c1','c2','t')[k//2]}-{k%2+1}"
                with self.subTest(item=item):
                    self.assertEqual(RESERVED_INDEX[item]["correct_reason"],key)
                    self.assertTrue(assess_reserved(item,answer,key)["eligible_evidence"])
                    self.assertTrue(assess_reserved(item,RESERVED_INDEX[item]["expected"],key)["accepted"])
                    self.assertFalse(assess_reserved(item,wrong,key)["eligible_evidence"])
                    self.assertFalse(assess_reserved(item,answer,(key+1)%3)["eligible_evidence"])

    def test_supplemental_reserved_independent_answers_and_boundaries(self):
        cases = [(item,*RECOVERY_FIXTURES[item]) for item in (
            "m1-f02-reserve-c1-3",
            "m1-f02-reserve-t-3",
            "m1-f06-reserve-c1-3",
            "m1-f06-reserve-t-3",
            "m1-f07-reserve-c1-3",
            "m1-f07-reserve-t-3",
            "m1-f05-reserve-c1-3",
            "m1-f06-reserve-c2-3",
            "m1-f06-reserve-c1-4",
            "m1-f06-reserve-c1-5",
        )]
        from mm110_m1_activities import reserved_public_item
        for item, correct, wrong, key in cases:
            with self.subTest(item=item):
                self.assertTrue(assess_reserved(item,correct,key)["eligible_evidence"])
                self.assertFalse(assess_reserved(item,wrong,key)["eligible_evidence"])
                self.assertFalse(assess_reserved(item,correct,(key+1)%3)["eligible_evidence"])
                self.assertEqual(RESERVED_INDEX[item]["expected"],correct)
                self.assertEqual(RESERVED_INDEX[item]["correct_reason"],key)
                self.assertNotIn("expected",reserved_public_item(item))
                self.assertNotIn("correct_reason",reserved_public_item(item))
                self.assertNotIn(item,INDEX)
                self.assertFalse(any(i["operation"]==RESERVED_INDEX[item]["operation"] and i["arguments"]==RESERVED_INDEX[item]["arguments"] for i in INDEX.values()))

    def test_supplemental_c_t_e_witness_trace(self):
        # Scope: correspondence and separation, not certified cognitive equivalence.
        # Related witnesses deliberately retain their documented subcase gaps.
        trace = [
            ("m1-f02-b-class-rational",["m1-f02-reserve-c1-6","m1-f02-reserve-t-3","m1-f02-e-v5"],"direct"),
            ("m1-f02-b-class-negative",["m1-f02-reserve-c1-5","m1-f02-reserve-t-6","m1-f02-e-v6"],"direct negative exponent"),
            ("m1-f02-b-class-hole",["m1-f02-reserve-c1-8","m1-f02-reserve-t-7","m1-f02-e-v7"],"direct removable-hole classification and domain preservation"),
            ("m1-f07-c-remainder-value",["m1-f07-reserve-c1-4","m1-f07-reserve-t-7","m1-f07-e-v2"],"direct"),
            ("m1-f07-c-factor-zero",["m1-f07-reserve-c1-7","m1-f07-reserve-t-6","m1-f07-e-v4"],"direct"),
            ("m1-f07-c-factor-nonzero",["m1-f07-reserve-c1-8","m1-f07-reserve-t-10","m1-f07-e-v6"],"direct nonfactor decision"),
            ("m1-f06-c-content-positive",["m1-f06-reserve-c1-9","m1-f06-reserve-t-3","m1-f06-e-v4"],"direct numeric content"),
            ("m1-f06-c-content-negative",["m1-f06-reserve-c1-3","m1-f06-reserve-t-3","m1-f06-e-v4"],"direct numeric content"),
            ("m1-f06-c-content-one",["m1-f06-reserve-c1-10","m1-f06-reserve-t-8","m1-f06-e-v5"],"direct"),
            ("m1-f07-c-synthetic-missing",["m1-f07-reserve-c1-6","m1-f07-reserve-t-8","m1-f07-e-v5"],"direct"),
            ("m1-f07-c-synthetic-sign",["m1-f07-reserve-c1-5","m1-f07-reserve-t-9","m1-f07-e-v4"],"direct negative a"),
            ("m1-f05-c-repair-cube",["m1-f05-reserve-c1-7","m1-f05-reserve-t-4","m1-f05-e-v6"],"direct repair cube of sum"),
            ("m1-f06-c-perfect-square",["m1-f06-reserve-c2-6","m1-f06-reserve-t-5","m1-f06-e-v3"],"direct"),
            ("m1-f06-c-sum-cubes",["m1-f06-reserve-c1-7","m1-f06-reserve-t-6","m1-f06-e-v2"],"direct"),
            ("m1-f06-c-difference-cubes",["m1-f06-reserve-c1-8","m1-f06-reserve-t-7","m1-f06-e-6"],"direct"),
        ]
        self.assertEqual({i["id"] for i in INDEX.values() if i.get("supplemental")},
                         {row[0] for row in trace})
        for source, ids, limitation in trace:
            with self.subTest(source=source):
                origin=INDEX[source]
                c,t,e=ids
                self.assertEqual(len(set([source,*ids])),4)
                self.assertEqual([RESERVED_INDEX[c]["stage"],RESERVED_INDEX[t]["stage"],INDEX[e]["stage"]],["C","T","E"])
                self.assertEqual(RESERVED_INDEX[t]["slot"],"T")
                rows=[origin,RESERVED_INDEX[c],RESERVED_INDEX[t],INDEX[e]]
                self.assertEqual({i["family"] for i in rows},{origin["family"]})
                self.assertEqual({i["operation"] for i in rows},{origin["operation"]})
                self.assertEqual(len({(i["operation"],str(i["arguments"])) for i in rows}),4)
                self.assertTrue(limitation)

    def test_reused_stimuli_retired_from_new_attempts_without_deleting_history(self):
        from mm110_m1_store import active_reserved, Store, _RESERVED_SUBSKILL
        old={"m1-f02-reserve-c1-7","m1-f02-reserve-t-5"}
        new={"m1-f02-reserve-c1-8","m1-f02-reserve-t-8"}
        active={i["id"] for i in active_reserved("F02")}
        self.assertFalse(old & active)
        self.assertTrue(new <= active)
        self.assertTrue(old <= set(RESERVED_INDEX))
        self.assertEqual(18,len(active))
        self.assertEqual({_RESERVED_SUBSKILL[x] for x in old},{_RESERVED_SUBSKILL[x] for x in new})
        fresh={i["id"] for i in Store._coverage_candidates({},"F02")}
        self.assertTrue(new <= fresh)
        self.assertFalse(old & fresh)
        for item in old | new:
            self.assertTrue(assess_reserved(item,"no",0)["eligible_evidence"])

    def test_each_registered_subskill_has_two_unseen_variants(self):
        from mm110_m1_store import _RESERVED_SUBSKILL
        counts=Counter((i["family"],_RESERVED_SUBSKILL[i["id"]]) for i in RESERVED if not i.get("retired_from_new_attempts"))
        self.assertEqual(len(counts),40)
        self.assertGreaterEqual(min(counts.values()),2)
        self.assertEqual(len({(i["operation"],str(i["arguments"])) for i in RESERVED}),len(RESERVED))

    def test_recovery_variants_independent_fixtures(self):
        for item,(correct,wrong,key) in RECOVERY_FIXTURES.items():
            with self.subTest(item=item):
                self.assertEqual(RESERVED_INDEX[item]["expected"],correct)
                self.assertTrue(assess_reserved(item,correct,key)["eligible_evidence"])
                self.assertFalse(assess_reserved(item,wrong,key)["eligible_evidence"])
                self.assertFalse(assess_reserved(item,correct,(key+1)%3)["eligible_evidence"])
                self.assertFalse(any(i["operation"]==RESERVED_INDEX[item]["operation"] and i["arguments"]==RESERVED_INDEX[item]["arguments"] for i in INDEX.values()))

    def test_p155_distinct_polynomial_transfer_and_persistence(self):
        # Guided items only establish the prerequisite; new answers are
        # independently specified in RECOVERY_FIXTURES, not read from the bank.
        for family,ident,old_count in [
            ("F03","m1-f03-reserve-t-4",3),
            ("F04","m1-f04-reserve-t-5",4),
            ("F05","m1-f05-reserve-t-5",4),
            ("F06","m1-f06-reserve-t-9",8),
            ("F07","m1-f07-reserve-t-11",10),
        ]:
            with self.subTest(family=family):
                u=family
                for suffix in ("a-1","b-2","c-3","c-4","t-5"):
                    item="m1-"+family.lower()+"-"+suffix
                    a=self.store.guided_start(u,family,item)
                    i=INDEX[item]
                    self.assertTrue(self.store.submit(u,a["attempt_id"],i["expected"],i["correct_reason"])["accepted"])
                for slot in ("C1","C2"):
                    a=self.store.reserved_start(u,family)
                    self.assertEqual(slot,RESERVED_INDEX[a["id"]]["slot"])
                    good,_,key=key_for(a)
                    self.assertTrue(self.store.reserved_submit(u,a["attempt_id"],good,key)["eligible_evidence"])
                seen=set()
                for _ in range(old_count):
                    a=self.store.reserved_start(u,family)
                    self.assertNotIn(a["id"],seen)
                    self.assertNotEqual(ident,a["id"])
                    seen.add(a["id"])
                    good,_,key=key_for(a)
                    bad=self.store.reserved_submit(u,a["attempt_id"],good,(key+1)%3)
                    self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                    self.assertEqual("T",self.store.reserved_progress(u,family)["slot"])
                    self.assertEqual("IN_PROGRESS",self.store.reserved_progress(u,family)["status"])
                restored=Store(self.path)
                a=restored.reserved_start(u,family)
                self.assertEqual(ident,a["id"])
                self.assertEqual(a,restored.reserved_active(u))
                self.assertFalse({"expected","arguments","correct_reason","explanation"}&set(a))
                good,_,key=key_for(a)
                result=restored.reserved_submit(u,a["attempt_id"],good,key)
                self.assertTrue(result["eligible_evidence"])
                self.assertEqual("MASTERED",result["mastery"])
                self.assertEqual("EVIDENCE_COLLECTED",restored.reserved_progress(u,family)["status"])
                self.assertEqual("UNASSESSED",restored.reserved_progress("other",family)["mastery"])
                print("MM110_P155_DIVERSE_RESERVED "+family,flush=True)
    def test_third_variant_recovers_without_reusing_exposed_items(self):
        self.finish_route("a")
        used=set()
        for _ in range(2):
            a=self.store.reserved_start("a","F03")
            used.add(a["id"])
            _,wrong,key=key_for(a)
            self.assertFalse(self.store.reserved_submit("a",a["attempt_id"],wrong,key)["eligible_evidence"])
        a=self.store.reserved_start("a","F03")
        self.assertEqual(a["id"],"m1-f03-reserve-c1-3")
        self.assertNotIn(a["id"],used)
        good,_,key=key_for(a)
        self.assertTrue(self.store.reserved_submit("a",a["attempt_id"],good,key)["eligible_evidence"])
        self.assertEqual(self.store.reserved_progress("a","F03")["credited_slots"],["C1"])

    def test_subskill_coverage_not_equivalent_to_mastery(self):
        from mm110_m1_store import reserved_subskill_coverage, _RESERVED_SUBSKILL
        self.assertEqual(set(_RESERVED_SUBSKILL),set(RESERVED_INDEX))
        verified={"eligible_evidence":True,"accepted":True,"oracle_status":"VERIFIED","assisted":False}
        records={"ok":{"item":"m1-f06-reserve-c1-1","result":verified},
                 "other":{"item":"m1-f05-reserve-c1-1","result":verified},
                 "assisted":{"item":"m1-f06-reserve-c1-3","result":{**verified,"assisted":True}},
                 "wrong":{"item":"m1-f06-reserve-c1-4","result":{**verified,"accepted":False}},
                 "retry":{"item":"m1-f06-reserve-c1-5","result":{**verified,"oracle_status":"INCONCLUSIVE"}},
                 "pending":{"item":"m1-f06-reserve-c2-3"}}
        report=reserved_subskill_coverage(records,"F06")
        self.assertEqual(report["observed"],["Factor común algebraico"])
        self.assertIn("Máximo factor numérico",report["not_observed"])
        self.assertIn("Suma de cubos",report["not_observed"])
        self.assertIn("Diferencia de cubos",report["not_observed"])
        self.assertIn("Trinomio cuadrado perfecto",report["not_observed"])
        self.assertEqual(report["scope"],"RESERVED_BANK_ONLY")

    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/"m1.sqlite"
        self.store=Store(self.path)

    def finish_route(self,learner):
        for item,answer,key in [
            ("m1-f03-a-1","5x^2",0),("m1-f03-b-2","3x^2+3x-5",1),
            ("m1-f03-c-3","3x^2-7x+10",2),("m1-f03-c-4","6x-1",0),
            ("m1-f03-t-5","4x^2+5x-8",1)
        ]:
            a=self.store.guided_start(learner,"F03",item)
            self.assertTrue(self.store.submit(learner,a["attempt_id"],answer,key)["accepted"])

    def test_reserved_resume_first_exposure_and_slot_sequence(self):
        with self.assertRaises(ValueError):
            self.store.reserved_start("a","F03")
        self.finish_route("a")
        a=self.store.reserved_start("a","F03")
        self.assertNotIn("expected",a)
        self.assertNotIn("correct_reason",a)
        self.assertEqual(a,Store(self.path).reserved_active("a"))
        self.assertEqual(a,Store(self.path).reserved_start("a","F03"))
        with self.assertRaises(KeyError):
            self.store.reserved_submit("b",a["attempt_id"],"0",0)
        with self.assertRaises(ValueError):
            self.store.start_exam("a")
        with self.assertRaises(ValueError):
            self.store.assess_formative("a","m1-f03-a-1","5x^2",0)
        good,wrong,key=key_for(a)
        result=self.store.reserved_submit("a",a["attempt_id"],wrong,key)
        self.assertFalse(result["eligible_evidence"])
        with self.assertRaises(ValueError):
            self.store.reserved_submit("a",a["attempt_id"],good,key)
        b=self.store.reserved_start("a","F03")
        self.assertNotEqual(a["id"],b["id"])
        # Do not disclose previous feedback while a new autonomous variant is open.
        with self.assertRaisesRegex(ValueError,"active reserved boundary"):
            self.store.reserved_submit("a",a["attempt_id"],wrong,key)
        for slot in ("C1","C2","T"):
            b=self.store.reserved_start("a","F03")
            self.assertEqual(RESERVED_INDEX[b["id"]]["slot"],slot)
            good,wrong,key=key_for(b)
            result=self.store.reserved_submit("a",b["attempt_id"],good,key)
            self.assertTrue(result["eligible_evidence"])
            self.assertEqual(result,self.store.reserved_submit("a",b["attempt_id"],good,key))
        view=self.store.reserved_progress("a","F03")
        self.assertEqual(view["credited_slots"],["C1","C2","T"])
        self.assertEqual(view["status"],"EVIDENCE_COLLECTED")
        self.assertEqual(view["mastery"],"MASTERED")

    def test_exhaustion_does_not_award_credit(self):
        self.finish_route("a")
        for _ in range(3):
            a=self.store.reserved_start("a","F03")
            good,wrong,key=key_for(a)
            self.assertFalse(self.store.reserved_submit("a",a["attempt_id"],wrong,key)["eligible_evidence"])
        view=self.store.reserved_progress("a","F03")
        self.assertEqual(view["status"],"EXHAUSTED")
        self.assertEqual(view["credited_slots"],[])
        self.assertEqual(view["mastery"],"UNASSESSED")
        self.assertEqual(view["subskill_coverage"]["observed"],[])
        with self.assertRaises(ValueError):
            self.store.reserved_start("a","F03")

    def test_mastery_requires_distinct_reserved_slots_and_transfer(self):
        self.finish_route("a")
        for count in range(3):
            a=self.store.reserved_start("a","F03")
            good,wrong,key=key_for(a)
            result=self.store.reserved_submit("a",a["attempt_id"],good,key)
            expected="MASTERED" if count==2 else "DEVELOPING"
            self.assertEqual(result["mastery"],expected)
            self.assertEqual(Store(self.path).reserved_progress("a","F03")["mastery"],expected)
            self.assertEqual(result,self.store.reserved_submit("a",a["attempt_id"],good,key))
            self.assertEqual(self.store.reserved_progress("a","F04")["mastery"],"UNASSESSED")

    def test_complementary_coverage_first_exposure_and_mastery_independence(self):
        with self.assertRaises(ValueError):
            self.store.coverage_start("a","F03")
        self.finish_route("a")
        with self.assertRaises(ValueError):
            self.store.coverage_start("a","F03")
        used=set()
        for _ in range(3):
            a=self.store.reserved_start("a","F03")
            used.add(a["id"])
            good,_,key=key_for(a)
            self.assertTrue(self.store.reserved_submit("a",a["attempt_id"],good,key)["accepted"])
        before=self.store.reserved_progress("a","F03")
        self.assertEqual(before["mastery"],"MASTERED")
        self.assertEqual(before["subskill_coverage"]["status"],"AVAILABLE")
        self.assertEqual(before["subskill_coverage"]["not_observed"],["Suma con fracciones","Término ausente"])
        with self.assertRaises(ValueError):self.store.coverage_start("a","F03","Suma y cancelación")
        with self.assertRaises(ValueError):self.store.coverage_start("a","F03","unknown skill")
        a=self.store.coverage_start("a","F03","Suma con fracciones")
        self.assertTrue(a["coverage_only"])
        self.assertNotIn(a["id"],used)
        self.assertEqual(a["id"],"m1-f03-reserve-c1-2")
        self.assertNotIn("expected",a)
        self.assertEqual(a,Store(self.path).reserved_active("a"))
        self.assertEqual(a,self.store.coverage_start("a","F03","Suma con fracciones"))
        with self.assertRaises(ValueError):self.store.coverage_start("a","F03","Término ausente")
        with self.assertRaises(ValueError):
            self.store.reserved_start("a","F03")
        with self.assertRaises(ValueError):
            self.store.start_exam("a")
        with self.assertRaises(ValueError):
            self.store.assess_formative("a","m1-f03-a-1","5x^2",0)
        with self.assertRaises(KeyError):
            self.store.reserved_submit("b",a["attempt_id"],"0",0)
        good,_,key=key_for(a)
        result=self.store.reserved_submit("a",a["attempt_id"],good,key)
        self.assertTrue(result["accepted"])
        self.assertTrue(result["coverage_evidence"])
        self.assertTrue(result["coverage_only"])
        self.assertFalse(result["eligible_evidence"])
        self.assertEqual(result["mastery"],"MASTERED")
        self.assertEqual(result,self.store.reserved_submit("a",a["attempt_id"],good,key))
        self.assertEqual(result,Store(self.path).reserved_submit("a",a["attempt_id"],good,key))
        b=self.store.coverage_start("a","F03","Término ausente")
        self.assertEqual(b["id"],"m1-f03-reserve-c2-2")
        good,wrong,key=key_for(b)
        failed=self.store.reserved_submit("a",b["attempt_id"],wrong,key)
        self.assertFalse(failed["accepted"])
        self.assertFalse(failed["coverage_evidence"])
        self.assertFalse(failed["eligible_evidence"])
        with self.assertRaises(ValueError):
            self.store.reserved_submit("a",b["attempt_id"],good,key)
        mid=self.store.reserved_progress("a","F03")
        self.assertEqual(mid["subskill_coverage"]["status"],"AVAILABLE")
        self.assertIn("Término ausente",mid["subskill_coverage"]["review_after_attempt"])
        c=self.store.coverage_start("a","F03")
        self.assertEqual(c["id"],"m1-f03-reserve-c2-3")
        _,wrong,key=key_for(c)
        self.assertFalse(self.store.reserved_submit("a",c["attempt_id"],wrong,key)["accepted"])
        after=Store(self.path).reserved_progress("a","F03")
        self.assertEqual(after["mastery"],before["mastery"])
        self.assertEqual(after["credited_slots"],before["credited_slots"])
        self.assertEqual(after["subskill_coverage"]["status"],"EXHAUSTED")
        self.assertEqual(after["subskill_coverage"]["exhausted"],["Término ausente"])
        self.assertEqual(after["subskill_coverage"]["not_observed"],["Término ausente"])
        with self.assertRaises(ValueError):
            self.store.coverage_start("a","F03")

    def test_complementary_records_cannot_create_mastery(self):
        from mm110_m1_store import reserved_mastery
        result={"eligible_evidence":True,"accepted":True,"oracle_status":"VERIFIED","assisted":False}
        records={str(n):{"item":item,"coverage_only":True,"result":result}
                 for n,item in enumerate(("m1-f03-reserve-c1-1","m1-f03-reserve-c2-1","m1-f03-reserve-t-1"))}
        self.assertEqual(reserved_mastery(records,"F03"),"UNASSESSED")

    def test_legacy_coverage_receipts_are_projected_without_mutation(self):
        from mm110_m1_store import reserved_result,reserved_subskill_coverage,reserved_mastery
        raw={"eligible_evidence":True,"accepted":True,"oracle_status":"VERIFIED","assisted":False}
        a={"item":"m1-f03-reserve-c1-2","coverage_only":True,"result":raw}
        projected=reserved_result(a,raw)
        self.assertTrue(raw["eligible_evidence"])
        self.assertFalse(projected["eligible_evidence"])
        self.assertTrue(projected["coverage_evidence"])
        self.assertEqual(projected,reserved_result(a,projected))
        self.assertEqual(["Suma con fracciones"],reserved_subskill_coverage({"legacy":a},"F03")["observed"])
        self.assertEqual("UNASSESSED",reserved_mastery({"legacy":a},"F03"))
        self.assertEqual(raw,reserved_result({"item":a["item"]},raw))
