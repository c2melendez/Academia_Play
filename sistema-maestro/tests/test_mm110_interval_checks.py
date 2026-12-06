import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_interval_checks import parse,verify,complement,intersection,canonical

class IntervalTests(unittest.TestCase):
    def test_exact_operations(self):
        cases=[
            ("intersection","(-2,4]","[4,7)","[4,4]"),
            ("intersection","(-2,4)","[4,7)","vacio"),
            ("union","(-inf,1)","(1,inf)","(-inf,1) union (1,inf)"),
            ("union","(-inf,1]","(1,inf)","R"),
            ("union","[0,1)","[1,2]","[0,2]"),
            ("complement","(-inf,1) union (1,inf)","","[1,1]"),
            ("complement","[1,1]","","(-inf,1) union (1,inf)"),
            ("complement","R","","vacio"),
            ("complement","vacio","","R"),
            ("equivalence","[1/2,3/4]","","[2/4,6/8]"),
            ("equivalence","(0,3] union [0,1]","","[0,3]")]
        for op,a,b,c in cases:
            with self.subTest(case=(op,a,b,c)):
                self.assertTrue(verify(op,a,b,c))
    def test_negative(self):
        for bad in ("[2,1]","[-inf,2]","(0,0)","[0,inf]","[1/0,2]","[0.5,1]","[0,1] junk","__import__('os')"):
            with self.subTest(bad=bad):
                self.assertFalse(verify("equivalence","[0,1]","",bad))
        self.assertFalse(verify("union","(-inf,1)","(1,inf)","R"))
        self.assertFalse(verify("intersection","[0,1]","[1,2]","vacio"))
    def test_algebraic_identities(self):
        sets=[parse(s) for s in ("R","vacio","[0,0]","(-inf,2)","[1/3,4]","(-2,0) union (0,3]")]
        for a in sets:
            self.assertEqual(complement(complement(a)),a)
            self.assertEqual(intersection(a,complement(a)),())
            self.assertEqual(canonical(a+complement(a)),parse("R"))
            for b in sets:
                self.assertEqual(intersection(a,b),intersection(b,a))
                self.assertEqual(canonical(a+b),canonical(b+a))
                self.assertEqual(complement(canonical(a+b)),intersection(complement(a),complement(b)))
