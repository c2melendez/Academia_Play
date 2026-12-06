"""Independent hand-computed F23/F24 fixtures, through isolated worker."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_polynomial_worker import verify_isolated

class InequalityTests(unittest.TestCase):
    def test_affine(self):
        for original,step,answer in [
            ("-3x+6>=15","-3x>=9","(-inf,-3]"),
            ("-3x>=9","x<=-3","(-inf,-3]"),
            ("2x+1<2x+2","1<2","R"),
            ("5x+2>5x+8","2>8","vacio"),
            ("4x-7<9","4x<16","(-inf,4)"),
            ("4x<16","x<4","(-inf,4)"),
            ("-2x<-7","x>7/2","(7/2,inf)"),
            ("x/3>=2","x>=6","[6,inf)"),
            ("0<=0","1<=1","R"),
            ("-4x>=0","x<=0","(-inf,0]"),
            ("3x+4<=x-6","2x+4<=-6","(-inf,-5]")]:
            with self.subTest(original=original,step=step):
                self.assertEqual(verify_isolated("affine_inequality",original,step,answer).status,"VERIFIED")
    def test_invalid_steps(self):
        for original,step,answer in [
            ("-3x>=9","x>=-3","(-inf,-3]"),
            ("-3x>=9","x<-3","(-inf,-3]"),
            ("-3x>=9","x<=-3","(-inf,-3)"),
            ("x>0","x>0","(0,inf)"),
            ("x>0","0>0","(0,inf)"),
            ("x>0","x^2>0","(0,inf)"),
            ("2x+1<2x+2","5<8","R"),
            ("x>0","x>=0","(0,inf)"),
            ("x>0","2x>0","[0,inf)"),
            ("x>0","x>","(0,inf)")]:
            with self.subTest(original=original,step=step):
                self.assertNotEqual(verify_isolated("affine_inequality",original,step,answer).status,"VERIFIED")
        self.assertEqual(verify_isolated("affine_inequality","x^2>0","x>0","(0,inf)").status,"INCONCLUSIVE")
    def test_compound(self):
        for left,right,op,answer in [
            ("-5<2x+1","2x+1<=9","AND","(-3,4]"),
            ("x<0","x>=3","OR","(-inf,0) union [3,inf)"),
            ("x>=2","x<=2","AND","[2,2]"),
            ("x>2","x<=2","AND","vacio"),
            ("x<2","x>=2","OR","R"),
            ("x<2","x>2","OR","(-inf,2) union (2,inf)"),
            ("x+1<x+2","-3x<=9","AND","[-3,inf)")]:
            with self.subTest(left=left,right=right,op=op):
                self.assertEqual(verify_isolated("compound_inequality",left,right,op,answer).status,"VERIFIED")
        self.assertEqual(verify_isolated("compound_inequality","x<1","x>3","AND","R").status,"REJECTED")
        self.assertEqual(verify_isolated("compound_inequality","x<1","x>3","XOR","R").status,"REJECTED")
