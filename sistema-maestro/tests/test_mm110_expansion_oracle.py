"""Independent exact fixtures for seven adopted families. No runtime credit."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import mm110_expansion_oracle as o
V=("VERIFIED","EXACT_EQUIVALENCE")
R=("REJECTED","MATHEMATICAL_MISMATCH")
I=("REJECTED","INVALID_FORMAT_OR_DOMAIN")
def z(a,b,d,m=1):return {"root":[a,b,d],"multiplicity":m}
def affine(p,b):return {"kind":"affine","point":p,"basis":b}
EMPTY={"kind":"empty"}

class ExpansionOracleTests(unittest.TestCase):
    def both(self,op,s,c,want):
        self.assertEqual(want,o.direct(op,s,c))
        self.assertEqual(want,o.verify(op,s,c))
    def test_complex_exact(self):
        s={"op":"div","left":[3,-2],"right":[1,2]}
        for c in ("-8i/5-1/5","(-1-8*i)/5",["-2/10","-16/10"],"-0.2-1.6i"):self.both("complex",s,c,V)
        self.both("complex",s,"-1/5+8i/5",R)
        self.both("complex",{**s,"right":[0,0]},"0",I)
        self.both("complex",s,"__import__('os')",I)
        self.both("complex",{"op":"mul","left":"2+i","right":"2-i"},"5",V)
        self.both("complex",{"op":"add","left":"i","right":"-i"},"0",V)
        self.both("complex",{"op":"sub","left":"i","right":"-i"},"2i",V)
    def test_quadratic_roots_multiplicity(self):
        self.both("quadratic",[2,-4,10],[z(1,-1,-4),z(1,2,-1)],V)
        self.both("quadratic",[2,-4,10],[z(1,2,-1)],R)
        self.both("quadratic",[1,0,-8],[z(0,1,8),z(0,-2,2)],V)
        self.both("quadratic",[3,12,12],[z(-2,0,0,2)],V)
        self.both("quadratic",[3,12,12],[z(-2,0,0),z(-2,0,0)],R)
        self.both("quadratic",[0,1,2],[],I)
    def test_polynomial_complete_multiset(self):
        s=[1,-4,8,-16,16]
        self.both("polynomial",s,[z(2,0,0,2),z(0,-2,-1),z(0,1,-4)],V)
        self.both("polynomial",s,[z(2,0,0,1),z(0,-2,-1),z(0,2,-1,2)],R)
        self.both("polynomial_identity",{"coefficients":[1,-6,13],"up_to_scale":True},[2,-12,26],V)
        self.both("polynomial_identity",{"coefficients":[1,-6,13],"up_to_scale":False},[2,-12,26],R)
    def test_linear_affine_equivalence(self):
        self.both("linear2",[[2,1,7],[1,-1,2]],affine([3,1],[]),V)
        self.both("linear2",[[2,1,7],[1,-1,2]],affine([3,1],[[1,-1]]),R)
        s=[[2,4,6],[1,2,3]]
        self.both("linear2",s,affine([1,1],[[4,-2]]),V)
        self.both("linear2",s,affine([3,0],[[0,1]]),R)
        self.both("linear2",[[2,4,7],[1,2,3]],EMPTY,V)
        self.both("linear2",s,EMPTY,R)
        self.both("linear3",[[1,1,1,6],[2,-1,1,3],[1,2,-1,2]],affine([1,2,3],[]),V)
        s=[[1,1,1,6],[2,2,2,12],[0,0,0,0]]
        self.both("linear3",s,affine([6,0,0],[[-1,1,0],[-2,1,1]]),V)
        self.both("linear3",s,affine([6,0,0],[[-1,1,0],[-2,2,0]]),R)
        self.both("linear3",[[0,1,0,2],[1,0,0,1],[0,0,1,3]],affine([1,2,3],[]),V)
        self.both("rows3",s,[[0,0,0,0],[1,1,1,6],[3,3,3,18]],V)
        self.both("rows3",s,[[0,0,0,1],[1,1,1,6],[3,3,3,18]],R)
        self.both("linear3",[[1,1,1,6],[2,2,2,13],[0,0,0,0]],EMPTY,V)
    def test_intersections(self):
        s={"parabola":[1,0,-4],"line":[-1,1,2]}
        self.both("intersection",s,[[3,5],[-2,0]],V)
        self.both("intersection",s,[[-2,0]],R)
        self.both("intersection",{"parabola":[1,0,0],"line":[0,1,2]},[[[0,1,2],2],[[0,-1,2],2]],V)
        self.both("intersection",{"parabola":[1,0,0],"line":[0,1,0]},[[0,0]],V)
        self.both("intersection",{"parabola":[1,0,0],"line":[0,1,-1]},[],V)
        self.both("intersection",{"parabola":[1,0,0],"line":[1,0,"1/2"]},[["1/2","1/4"]],V)
    def test_regions_exact_strictness(self):
        a=[[1,0,0,">="],[0,1,0,">"],[1,1,5,"<="]]
        b=[[2,2,10,"<="],[0,-3,0,"<"],[-2,0,0,"<="],[1,0,5,"<="]]
        self.both("region",a,b,V)
        self.both("region",a,[[1,0,0,">="],[0,1,0,">="],[1,1,5,"<="]],R)
        self.both("region_class",a,"bounded",V)
        self.both("region_class",[[1,0,2,">"],[1,0,2,"<="]],"empty",V)
        self.both("region_class",[[1,0,0,">"],[0,1,0,">"]],"unbounded",V)
        self.both("region",[[1,0,0,">"],[1,0,0,"<="]],[[0,1,2,">"],[0,1,2,"<="]],V)
        self.both("membership",a,[{"point":[2,3],"belongs":True},{"point":[5,0],"belongs":False}],V)
        self.both("membership",a,[{"point":[5,0],"belongs":True}],R)
        # Strict implied inequality cannot be decided by closed vertices alone.
        self.both("region",[[1,0,1,"<"],[0,1,1,"<"]],[[1,0,1,"<"],[0,1,1,"<"],[1,1,2,"<"]],V)
    def test_bounded_worker(self):
        with patch.object(o.subprocess,"run",side_effect=o.subprocess.TimeoutExpired("worker",3)):
            self.assertEqual(("INCONCLUSIVE","UNSUPPORTED_OR_LIMIT"),o.verify("quadratic",[1,0,1],[]))
        self.assertEqual(("INCONCLUSIVE","UNSUPPORTED_OR_LIMIT"),o.verify("complex",{}, "x"*5000))
        self.assertEqual(I,o.direct("linear2",[[1,0,1],[0,1,1]],affine([True,1],[])))
        print("MM110_P194_EXACT_KERNEL seven family domains; independent fixtures; no route credit",flush=True)
