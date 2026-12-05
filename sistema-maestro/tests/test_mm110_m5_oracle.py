"""Manually worked fixtures; expected values never obtained from oracle or bank at test time."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m5_assess import POOLS,ALL_INDEX,assess
from mm110_polynomial_worker import verify_isolated
FIXTURES={
  "m5-f29-a": [
    "-2,3",
    "II"
  ],
  "m5-f29-b": [
    "IV",
    "2,3"
  ],
  "m5-f29-c1-1": [
    "-4,-1",
    "III"
  ],
  "m5-f29-c1-2": [
    "5,2",
    "I"
  ],
  "m5-f29-c1-3": [
    "0,-4",
    "eje y"
  ],
  "m5-f29-c1-4": [
    "-6,0",
    "eje x"
  ],
  "m5-f29-c2-1": [
    "II",
    "3,4"
  ],
  "m5-f29-c2-2": [
    "III",
    "2,5"
  ],
  "m5-f29-c2-3": [
    "7",
    "si"
  ],
  "m5-f29-c2-4": [
    "5",
    "no"
  ],
  "m5-f29-t-1": [
    "12",
    "si"
  ],
  "m5-f29-t-2": [
    "eje y",
    "0,7"
  ],
  "m5-f29-e-1": [
    "0,0",
    "origen"
  ],
  "m5-f29-e-2": [
    "-3",
    "no"
  ],
  "m5-f29-e-3": [
    "IV",
    "-5,-4"
  ],
  "m5-f30-a": [
    "3,4,25",
    "5"
  ],
  "m5-f30-b": [
    "3,-4,25",
    "5"
  ],
  "m5-f30-c1-1": [
    "8,6,100",
    "10"
  ],
  "m5-f30-c1-2": [
    "-5,12,169",
    "13"
  ],
  "m5-f30-c1-3": [
    "-4,-3,25",
    "5"
  ],
  "m5-f30-c1-4": [
    "-12,5,169",
    "13"
  ],
  "m5-f30-c2-1": [
    "1,2,5",
    "sqrt(5)"
  ],
  "m5-f30-c2-2": [
    "5,2,29",
    "sqrt(29)"
  ],
  "m5-f30-c2-3": [
    "3/2,2,25/4",
    "5/2"
  ],
  "m5-f30-c2-4": [
    "0,3/2,9/4",
    "3/2"
  ],
  "m5-f30-t-1": [
    "0,0,0",
    "0"
  ],
  "m5-f30-t-2": [
    "-1,-1,2",
    "sqrt(2)"
  ],
  "m5-f30-e-1": [
    "-6,8,100",
    "10"
  ],
  "m5-f30-e-2": [
    "3,3,18",
    "sqrt(18)"
  ],
  "m5-f30-e-3": [
    "0,-3/4,9/16",
    "3/4"
  ],
  "m5-f31-a": [
    "2,6",
    "1,3"
  ],
  "m5-f31-b": [
    "2,2",
    "2,5"
  ],
  "m5-f31-c1-1": [
    "-2,8",
    "-1,4"
  ],
  "m5-f31-c1-2": [
    "2,-4",
    "1,-2"
  ],
  "m5-f31-c1-3": [
    "-1,1",
    "-1/2,1/2"
  ],
  "m5-f31-c1-4": [
    "2,3",
    "1,3/2"
  ],
  "m5-f31-c2-1": [
    "2,4",
    "6,5"
  ],
  "m5-f31-c2-2": [
    "3,-3",
    "2,-1"
  ],
  "m5-f31-c2-3": [
    "-1/2,-5/2",
    "0,-3"
  ],
  "m5-f31-c2-4": [
    "1/2,1/3",
    "3/2,1"
  ],
  "m5-f31-t-1": [
    "0,0",
    "-3,-4"
  ],
  "m5-f31-t-2": [
    "2/3,3",
    "1/3,3/2"
  ],
  "m5-f31-e-1": [
    "-7,7",
    "-7/2,7/2"
  ],
  "m5-f31-e-2": [
    "3,-6",
    "5,-5"
  ],
  "m5-f31-e-3": [
    "-1,5/2",
    "-1/2,3"
  ],
  "m5-f32-a": [
    "2,3",
    "3/2"
  ],
  "m5-f32-b": [
    "0,5",
    "vertical"
  ],
  "m5-f32-c1-1": [
    "6,3",
    "1/2"
  ],
  "m5-f32-c1-2": [
    "-4,-6",
    "3/2"
  ],
  "m5-f32-c1-3": [
    "4,-8",
    "-2"
  ],
  "m5-f32-c1-4": [
    "-4,6",
    "-3/2"
  ],
  "m5-f32-c2-1": [
    "7,0",
    "0"
  ],
  "m5-f32-c2-2": [
    "-10,0",
    "0"
  ],
  "m5-f32-c2-3": [
    "0,-7",
    "vertical"
  ],
  "m5-f32-c2-4": [
    "0,10",
    "vertical"
  ],
  "m5-f32-t-1": [
    "0,0",
    "indeterminada"
  ],
  "m5-f32-t-2": [
    "1,3/2",
    "3/2"
  ],
  "m5-f32-e-1": [
    "4,-6",
    "-3/2"
  ],
  "m5-f32-e-2": [
    "0,-6",
    "vertical"
  ],
  "m5-f32-e-3": [
    "5,0",
    "0"
  ],
  "m5-f33-a": [
    "2,4",
    "2,-1,0"
  ],
  "m5-f33-b": [
    "1,0,4",
    "4;ninguno"
  ],
  "m5-f33-c1-1": [
    "3,6",
    "2,-1,-5"
  ],
  "m5-f33-c1-2": [
    "4,4",
    "1,-1,3"
  ],
  "m5-f33-c1-3": [
    "6",
    "3,-1,1"
  ],
  "m5-f33-c1-4": [
    "1",
    "1,2,0"
  ],
  "m5-f33-c2-1": [
    "4,6,12",
    "3;2"
  ],
  "m5-f33-c2-2": [
    "-2,4,8",
    "-4;2"
  ],
  "m5-f33-c2-3": [
    "0,2,0",
    "todo;0"
  ],
  "m5-f33-c2-4": [
    "2,0,0",
    "0;todo"
  ],
  "m5-f33-t-1": [
    "0,-7",
    "1,0,-3"
  ],
  "m5-f33-t-2": [
    "9,0",
    "0,1,4"
  ],
  "m5-f33-e-1": [
    "2",
    "2,-3,9"
  ],
  "m5-f33-e-2": [
    "6,-4,24",
    "4;-6"
  ],
  "m5-f33-e-3": [
    "3,6",
    "2,-1,0"
  ],
  "m5-f34-a": [
    "2,0",
    "perpendiculares"
  ],
  "m5-f34-b": [
    "0,10",
    "coincidentes"
  ],
  "m5-f34-c1-1": [
    "0,26",
    "paralelas"
  ],
  "m5-f34-c1-2": [
    "0,-10",
    "coincidentes"
  ],
  "m5-f34-c1-3": [
    "1,0",
    "perpendiculares"
  ],
  "m5-f34-c1-4": [
    "13,0",
    "perpendiculares"
  ],
  "m5-f34-c2-1": [
    "-3,4",
    "secantes"
  ],
  "m5-f34-c2-2": [
    "-2",
    "3,2"
  ],
  "m5-f34-c2-3": [
    "0",
    "2,-1,-3"
  ],
  "m5-f34-c2-4": [
    "0",
    "2,-1,3"
  ],
  "m5-f34-t-1": [
    "0",
    "0,1,4"
  ],
  "m5-f34-t-2": [
    "-3",
    "3,1"
  ],
  "m5-f34-e-1": [
    "0,1",
    "paralelas"
  ],
  "m5-f34-e-2": [
    "0",
    "2,3,8"
  ],
  "m5-f34-e-3": [
    "-7",
    "2,3"
  ],
  "m5-f35-a": [
    "3,2|2,6|min|L",
    "17"
  ],
  "m5-f35-b": [
    "-3,30|0,8|min|L",
    "12"
  ],
  "m5-f35-c1-1": [
    "2,4|0,6|h|km",
    "14"
  ],
  "m5-f35-c1-2": [
    "3,4|1,8|piezas|L",
    "25"
  ],
  "m5-f35-c1-3": [
    "-2,25|0,10|min|L",
    "7"
  ],
  "m5-f35-c1-4": [
    "-3,24|2,8|h|km",
    "12"
  ],
  "m5-f35-c2-1": [
    "3/4,2|0,8|min|L",
    "13/2"
  ],
  "m5-f35-c2-2": [
    "1/2,3/2|1,5|h|km",
    "7/2"
  ],
  "m5-f35-c2-3": [
    "2,4|1,3|min|L",
    "fuera"
  ],
  "m5-f35-c2-4": [
    "1,3|2,6|h|km",
    "fuera"
  ],
  "m5-f35-t-1": [
    "0,12|0,7|min|L",
    "12"
  ],
  "m5-f35-t-2": [
    "2,1|1,5|h|km",
    "11"
  ],
  "m5-f35-e-1": [
    "2,5|2,7|min|L",
    "17"
  ],
  "m5-f35-e-2": [
    "-3/2,16|0,8|min|L",
    "11/2"
  ],
  "m5-f35-e-3": [
    "2,2|1,3|h|km",
    "fuera"
  ]
}
FIXTURES.update({
  "m5-f29-c2-edge-1": [
    "-3/2,5/2",
    "II"
  ],
  "m5-f29-c2-edge-2": [
    "7/3,0",
    "eje x"
  ],
  "m5-f30-c2-edge-1": [
    "0,0,0",
    "0"
  ],
  "m5-f30-c2-edge-2": [
    "0,0,0",
    "0"
  ],
  "m5-f31-c2-edge-1": [
    "0,0",
    "1/3,-2"
  ],
  "m5-f31-c2-edge-2": [
    "-5,6",
    "-5/2,3"
  ],
  "m5-f32-c2-edge-1": [
    "0,0",
    "indeterminada"
  ],
  "m5-f32-c2-edge-2": [
    "0,0",
    "indeterminada"
  ],
  "m5-f33-c2-edge-1": [
    "0,4",
    "1,0,7"
  ],
  "m5-f33-c2-edge-2": [
    "7,0",
    "0,1,-3"
  ],
  "m5-f34-c2-edge-1": [
    "0,-50",
    "coincidentes"
  ],
  "m5-f34-c2-edge-2": [
    "0,-50",
    "paralelas"
  ],
  "m5-f35-c2-edge-1": [
    "0,18|1,8|min|L",
    "18"
  ],
  "m5-f35-c2-edge-2": [
    "0,7|2,6|h|km",
    "fuera"
  ]
})
FIXTURES.update({
  "m5-f30-c1-5": [
    "9,12,225",
    "15"
  ],
  "m5-f30-c1-6": [
    "8,15,289",
    "17"
  ],
  "m5-f30-c1-7": [
    "-7,-24,625",
    "25"
  ],
  "m5-f30-c1-8": [
    "-12,16,400",
    "20"
  ],
  "m5-f30-e-4": [
    "-10,24,676",
    "26"
  ],
  "m5-f32-c1-5": [
    "5,-7",
    "-7/5"
  ],
  "m5-f32-c1-6": [
    "-6,7",
    "-7/6"
  ],
  "m5-f32-c2-5": [
    "0,13",
    "vertical"
  ],
  "m5-f32-e-4": [
    "7,-11",
    "-11/7"
  ]
})
FIXTURES.update({
  "m5-f33-t-3": [
    "0,-9",
    "1,0,-5"
  ],
  "m5-f33-c2-edge-3": [
    "7,0",
    "0,1,-6"
  ],
  "m5-f33-e-4": [
    "2,-6",
    "3,1,7"
  ],
  "m5-f34-c1-5": [
    "0,68",
    "paralelas"
  ]
})
# Independently solved: 4x-5=-3x+6 -> x=11/7; y=9/7.
FIXTURES["m5-f34-t-3"]=["-7","11/7,9/7"]
# Exact independent normal invariants: 105-105=0; -147-75=-222.
FIXTURES["m5-f34-t-4"]=["0,-222","paralelas"]
# Independent signed measurement difference: 3-10=-7, 18-5=13.
FIXTURES["m5-f32-t-3"]=["-7,13","-13/7"]
# Independent exact results for the five contextual transfers.
FIXTURES["m5-f29-t-3"]=["9","no"]
# Independent coordinate conversion: zero east, -9.5 north.
FIXTURES["m5-f29-t-4"]=["0,-19/2","eje y"]
FIXTURES["m5-f30-t-3"]=["11,-7,170","sqrt(170)"]
FIXTURES["m5-f31-t-3"]=["9,-9","11,-10"]
FIXTURES["m5-f33-t-4"]=["8,-3","3,8,38"]
# Independent axis substitution: 2*0 != -11, y=-11/2.
FIXTURES["m5-f33-t-5"]=["0,4,-22","ninguno;-11/2"]
FIXTURES["m5-f35-t-3"]=["-9/2,89/2|2,9|min|L","fuera"]
def values(a):
    p,q=FIXTURES[a["id"]];i=ALL_INDEX[a["id"]]
    return p,q,a["choices"].index(i["choices"][i["correct_reason"]])
class CartesianOracle(unittest.TestCase):
    def test_bank(self):
        self.assertEqual(set(FIXTURES),set(ALL_INDEX))
        self.assertEqual(len(POOLS),7)
        for i in ALL_INDEX.values():
            p,q=FIXTURES[i["id"]]
            with self.subTest(id=i["id"]):
                result=assess(i["id"],q,0,p)
                self.assertTrue(result.get("accepted"),result)
                self.assertFalse(assess(i["id"],q,1,p).get("accepted",False))
                self.assertFalse(assess(i["id"],"garbage",0,p).get("accepted",False))
    def test_subskills_have_independent_autonomous_variants(self):
        for f,pool in POOLS.items():
            pool=tuple(i for i in pool if not i.get("retired_from_new_attempts"))
            groups={}
            for i in pool:
                if i["stage"] in ("C1","C2") and i["subskill"]:
                    groups.setdefault(i["subskill"],set()).add((i["operation"],i["stimulus"]))
            self.assertEqual(len(groups),5,f)
            self.assertTrue(all(len(v)>=2 for v in groups.values()),(f,groups))
            self.assertEqual(sum(i["stage"]=="E" for i in pool),3)
            self.assertEqual(len({(i["operation"],i["stimulus"]) for i in pool}),len(pool))
    def test_limits_and_exactness(self):
        cases=[
          ("distance","0,0|1,1","1,1,2","sqrt(2)","VERIFIED"),
          ("distance","0,0|3,3","3,3,18","3sqrt(2)","VERIFIED"),
          ("locate","2,3","(2,3","I","REJECTED"),
          ("distance","0,0|1,1","1,1,2","1414/1000","REJECTED"),
          ("distance","0,0|3,4","3,4,25","-5","REJECTED"),
          ("line_points","1,2|3,6","2,4","4,-2,0","VERIFIED"),
          ("line_points","1,2|3,6","2,4","0,0,0","REJECTED"),
          ("line_points","1,2|1,2","0,0","1,1,3","INCONCLUSIVE"),
          ("slope","2,2|2,2","0,0","vertical","REJECTED"),
          ("relation","1,0,2|0,1,3","1,0","perpendiculares","VERIFIED"),
          ("relation","2,-1,4|4,-2,8","0,10","paralelas","REJECTED"),
          ("linear_context","2,8|6,20|2,6|7|min|L","3,2|2,6|min|L","fuera","VERIFIED"),
          ("linear_context","2,8|6,20|2,6|5|min|L","3,2|2,6|h|L","17","REJECTED"),
          ("locate","10000000000,0","10000000000,0","eje x","INCONCLUSIVE"),
          ("unknown","0","0","0","INCONCLUSIVE")]
        for op,stim,p,q,wanted in cases:
            with self.subTest(op=op,stim=stim,q=q):
                self.assertEqual(verify_isolated("cartesian",op,stim,p,q).status,wanted)

    def test_f34_contextual_crossing_exact(self):
        from fractions import Fraction as Q
        x=Q(11,7);y=Q(9,7)
        self.assertEqual((4*x-y,-3*x-y),(5,-6))
        for p,z,want in [
            ("-7","11/7,9/7","VERIFIED"),
            ("-7","22/14,18/14","VERIFIED"),
            ("7","11/7,9/7","REJECTED"),
            ("-7","1,-1","REJECTED"),
            ("-7","9/7,11/7","REJECTED"),
            ("-7","11/7,1","REJECTED"),
        ]:
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify_isolated("cartesian","intersection","4,-1,5|-3,-1,-6",p,z).status)

    def test_f29_rational_axis_transfer(self):
        from fractions import Fraction as Q
        self.assertEqual(Q("9.5"),Q(19,2))
        for p,z,want in (
            ("0,-19/2","eje y","VERIFIED"),
            ("0,-38/4","eje y","VERIFIED"),
            ("-19/2,0","eje y","REJECTED"),
            ("0,19/2","eje y","REJECTED"),
            ("0,-19/2","III","REJECTED"),
            ("0,-19/2","IV","REJECTED"),
            ("0,-19/2","eje x","REJECTED"),
            ("0,-19/2","origen","REJECTED"),
        ):
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify_isolated("cartesian","locate","0,-19/2",p,z).status)

    def test_f34_parallel_distinct_transfer(self):
        from fractions import Fraction as Q
        a,b=(7,-5,13),(-21,15,-38)
        self.assertEqual(tuple(-3*x for x in a[:2]),b[:2])
        self.assertNotEqual(-3*a[2],b[2])
        self.assertEqual(Q(-38,-3)-13,Q(-1,3))
        for p,z,want in (
            ("0,-222","paralelas","VERIFIED"),
            ("0,-444/2","paralelas","VERIFIED"),
            ("0,-222","coincidentes","REJECTED"),
            ("0,-222","perpendiculares","REJECTED"),
            ("0,-222","secantes","REJECTED"),
            ("0,222","paralelas","REJECTED"),
            ("-222,0","paralelas","REJECTED"),
            ("1,-222","paralelas","REJECTED"),
        ):
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify_isolated("cartesian","relation","7,-5,13|-21,15,-38",p,z).status)

    def test_f32_reverse_recorded_measurements(self):
        from fractions import Fraction as Q
        dx,dy=3-10,18-5
        self.assertEqual(Q(dy,dx),Q(-13,7))
        for p,z,want in [("-7,13","-13/7","VERIFIED"),("-7,13","-26/14","VERIFIED"),("-7,13","13/7","REJECTED"),("-7,13","-7/13","REJECTED"),("7,13","-13/7","REJECTED"),("7,-13","-13/7","REJECTED")]:
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify_isolated("cartesian","slope","10,5|3,18",p,z).status)

    def test_f33_horizontal_intercepts_transfer(self):
        for p,z,wanted in (
            ("0,4,-22","ninguno;-11/2","VERIFIED"),
            ("0,-2,11","ninguno;-22/4","VERIFIED"),
            ("0,2,-22","ninguno;-11/2","REJECTED"),
            ("0,0,0","ninguno;-11/2","REJECTED"),
            ("0,2,-11","0;-11/2","REJECTED"),
            ("0,2,-11","todo;-11/2","REJECTED"),
            ("0,2,-11","-11/2;ninguno","REJECTED"),
            ("0,2,-11","ninguno;-11","REJECTED"),
        ):
            with self.subTest(p=p,z=z):
                self.assertEqual(wanted,verify_isolated("cartesian","line_cuts","0,2,-11",p,z).status)

    def test_m5_contextual_transfer_exact_and_negative_cases(self):
        cases=[
            ("member","-7,6|3,5,10","9","no","10","si"),
            ("distance","-6,9|5,2","11,-7,170","sqrt(170)","11,7,170","18"),
            ("endpoint","-7,8|2,-1","9,-9","11,-10","-9,9","-5/2,7/2"),
            ("line_points","-6,7|2,4","8,-3","3,8,38","8,3","3,8,37"),
            ("linear_context","3,31|7,13|2,9|10|min|L","-9/2,89/2|2,9|min|L","fuera","-9/2,89/2|2,10|min|L","-1/2"),
        ]
        for op,stim,p,z,badp,badz in cases:
            with self.subTest(op=op):
                self.assertEqual('VERIFIED',verify_isolated('cartesian',op,stim,p,z).status)
                self.assertEqual('REJECTED',verify_isolated('cartesian',op,stim,p,badz).status)
                self.assertEqual('REJECTED',verify_isolated('cartesian',op,stim,badp,z).status)
