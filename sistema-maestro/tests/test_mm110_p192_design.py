"""P19.2 proposal contract and independent exact mathematical witnesses; no runtime authority."""
import json, hashlib, unittest
from pathlib import Path
from fractions import Fraction as Q
from copy import deepcopy

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"docs/mm110"
def read(name):return json.loads((DIR/name).read_text(encoding="utf8"))
def revision(d):return hashlib.sha256(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf8")).hexdigest()
def validate(d,scope):
    if d["authority"]!="DESIGN_PROPOSED_NO_GATE_PROMOTION" or d["authorization_scope"]!="DESIGN_ONLY" or d["implementation_status"]!="NOT_AUTHORIZED" or d["adoption_status"]!="PENDING_EXPLICIT_APPROVAL" or d["official_denominator"] is not None or d["current_registered_families"]!=67:
        raise ValueError("proposal cannot grant authority")
    candidates={c["id"]:c for c in scope["scope_candidates"]}
    rows=d["families"]
    if len(rows)!=7 or set(r["id"] for r in rows)!=set(candidates):raise ValueError("candidate mismatch")
    seen=set()
    for r in rows:
        c=candidates[r["id"]]
        if any(r[k]!=c[v] for k,v in (("classification","classification"),("dependencies","dependency_ids"),("anchors","anchors"))):raise ValueError("source/dependency mismatch")
        if not set(r["dependencies"])<=seen:raise ValueError("dependency order")
        if len(r["alternatives"])!=3 or {a[0] for a in r["alternatives"]}!={"A","B","C"} or not any(a[1]=="NO_SIMULATION" for a in r["alternatives"]) or r["selected"] not in {a[0] for a in r["alternatives"]}:raise ValueError("missing alternative")
        if set(r["route"])!={"A","B","C1","C2","T"} or not all(r["route"].values()):raise ValueError("missing route")
        if r["lab_status"]!="DESIGN_ONLY" or r["academic_status"]!="REVIEW_REQUIRED" or r["empirical_status"]!="REVIEW_REQUIRED":raise ValueError("false acceptance")
        if not all(r[k] for k in ("objective","foundation","bridge","oracle","cases","prerequisites","placement")):raise ValueError("incomplete design")
        seen.add(r["id"])
    return True

def cmul(a,b):return (a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0])
def cadd(a,b):return (a[0]+b[0],a[1]+b[1])
def poly(coeff,z):
    v=(0,0)
    for a in coeff:v=cadd(cmul(v,z),(a,0))
    return v
def linear_rank(rows):
    a=[list(map(Q,r)) for r in rows];i=0
    for j in range(len(a[0])):
        p=next((k for k in range(i,len(a)) if a[k][j]),None)
        if p is None:continue
        a[i],a[p]=a[p],a[i];v=a[i][j];a[i]=[x/v for x in a[i]]
        for k in range(len(a)):
            if k!=i:
                v=a[k][j];a[k]=[x-v*y for x,y in zip(a[k],a[i])]
        i+=1
        if i==len(a):break
    return i

class P192DesignTests(unittest.TestCase):
    def test_revision_and_scope_authority(self):
        doc=read("MM110_P192_EXPANSION_DESIGN.json");d=doc["design"];scope=read("MM110_P11_SCOPE_RECONCILIATION.json")
        self.assertEqual(doc["design_revision_id"],revision(d))
        self.assertTrue(validate(d,scope))
        for mutate in (lambda x:x.update(implementation_status="APPROVED"),lambda x:x.update(official_denominator=74),lambda x:x["families"][0]["alternatives"].pop(),lambda x:x["families"][0]["route"].pop("T"),lambda x:x["families"][0].update(academic_status="PASS"),lambda x:x["families"][1].update(dependencies=[])):
            x=deepcopy(d);mutate(x)
            with self.assertRaises(ValueError):validate(x,scope)
        print("MM110_P192_DESIGN 7 candidates; 21 alternatives; exact revision; implementation not authorized",flush=True)

    def test_original_exact_witnesses(self):
        rows=read("MM110_P192_EXPANSION_DESIGN.json")["design"]["families"]
        for r in rows:
            with self.subTest(id=r["id"]):
                d,e=r["data"],r["expected"];kind=r["test_kind"]
                if kind=="complex_div":
                    self.assertEqual(tuple(d[0]),cmul(tuple(map(Q,e)),d[1]))
                    self.assertNotEqual(tuple(d[0]),cmul(tuple(-Q(x) for x in e),d[1]))
                    self.assertNotEqual((0,0),tuple(d[1]))
                elif kind=="quadratic":
                    self.assertEqual(2,len({tuple(z) for z in e}))
                    self.assertTrue(all(poly(d,z)==(0,0) for z in e))
                    self.assertEqual(d[1]*d[1]-4*d[0]*d[2],-64)
                    self.assertNotEqual(poly(d,(1,0)),(0,0))
                elif kind=="poly":
                    # Verify exact multiplicity by successive differentiation.
                    self.assertEqual(len(d)-1,sum(z[2] for z in e))
                    for x,y,m in e:
                        a=list(d)
                        for _ in range(m):
                            self.assertEqual((0,0),poly(a,(x,y)))
                            a=[v*(len(a)-1-i) for i,v in enumerate(a[:-1])]
                        self.assertNotEqual((0,0),poly(a,(x,y)))
                elif kind=="linear":
                    self.assertEqual(len(e),linear_rank([v[:-1] for v in d]))
                    self.assertTrue(all(sum(a*b for a,b in zip(row[:-1],e))==row[-1] for row in d))
                    self.assertFalse(all(sum(a*b for a,b in zip(row[:-1],[e[0]+1,*e[1:]]))==row[-1] for row in d))
                elif kind=="line_parabola":
                    a,b,c,m,k=d
                    self.assertEqual(2,len({p[0] for p in e}))
                    self.assertTrue(all(y==a*x*x+b*x+c==m*x+k for x,y in e))
                    self.assertNotEqual(a*0+b*0+c,k)
                elif kind=="halfplanes":
                    def satisfies(p,row):
                        x,y=p;a,b,c,op=row;v=a*x+b*y
                        return {">=":v>=c,">":v>c,"<=":v<=c,"<":v<c}[op]
                    for p,ok in e:self.assertEqual(ok,all(satisfies(p,row) for row in d))
                else:self.fail("unknown witness")
        print("MM110_P192_WITNESSES seven exact mathematical design witnesses; not runtime bank or learner evidence",flush=True)
