"""Bounded direct foundation probes. No eval, no curricular credit.
Oracle computes exact answers from typed stimuli, not stored answer keys.
"""
import json,re,math,secrets,unicodedata
from fractions import Fraction
from pathlib import Path
from contextlib import closing
from uuid import uuid4
from mm110_m1_store import Store as SessionStore
from mm110_guided_bridges import exact as exact_expression, answer_text
from mm110_interval_checks import parse as parse_interval
from mm110_f01_oracle import normalize, Invalid, Budget
from mm110_rational_checks import _synthetic
BANK=json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_DIRECT_PROBES.json").read_text(encoding="utf8"))
GROUPS={g["id"]:g for g in BANK["groups"]}
MANIFEST=json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_MANIFEST.json").read_text(encoding="utf8"))
DIAGNOSTIC_ORACLE_ID="mm110-direct-foundation-exact"
ROUTES={r["objective_id"].replace("mm110-","").upper():r for r in MANIFEST["routes"]}
if (len(GROUPS)!=67 or len(ROUTES)!=67 or set(GROUPS)!=set(ROUTES)
        or any(r.get("diagnostic_oracle_id")!=DIAGNOSTIC_ORACLE_ID for r in ROUTES.values())):
    raise ValueError("diagnostic oracle mapping")
INDEX={i["id"]:i for g in GROUPS.values() for c in g["components"] for i in c["items"]}
HISTORICAL_INDEX={i["id"]:i for i in BANK.get("retired_items",[])}
if set(INDEX)&set(HISTORICAL_INDEX):raise ValueError("probe identity collision")
REVISION="mm110-direct-probes-r1"

def exact(item):
    a=item["args"];op=item["operation"]
    yes=lambda v:"si" if v else "no"
    if op in ("exact_expr","exact_set"):
        if len(a)!=1 or not isinstance(a[0],list):raise ValueError("derived expression required")
        value=exact_expression(a[0])
        if op=="exact_expr" and not isinstance(value,Fraction):raise ValueError("scalar probe contract")
        if op=="exact_set" and not isinstance(value,tuple):raise ValueError("set probe contract")
        return value
    if op=="lcd_exponent":
        if len(a)!=2 or any(type(n) is not int or not 0<=n<=16 for n in a):raise ValueError("exponents")
        return Fraction(max(a))
    if op=="linear_zero":
        m,b=map(Fraction,a)
        if not m:raise ValueError("nonlinear contract")
        return -b/m
    if op=="bound_intersection":
        direction,u,v=a
        if direction not in ("lower","upper"):raise ValueError("bound direction")
        return (max if direction=="lower" else min)(Fraction(u),Fraction(v))
    if op=="vertex_coordinate":
        m,b,k=map(Fraction,a[:3])
        if not m or len(a)!=4 or a[3] not in ("x","y"):raise ValueError("quadratic vertex")
        x=-b/(2*m)
        return x if a[3]=="x" else m*x*x+b*x+k
    if op=="root_multiplicity":
        p=normalize(a[0]);root=Fraction(a[1]);count=0
        if not p:raise ValueError("zero polynomial")
        while max(p)>0:
            q,remainder=_synthetic(p,root)
            if remainder:break
            count+=1;p=q
        return Fraction(count)
    if op=="inverse_lookup":
        values=[x for x,y in a[0] if y==a[1]]
        if len(values)!=1:raise ValueError("ambiguous inverse")
        return Fraction(values[0])
    if op=="nonnegative":return yes(a[0]>=0)
    if op=="nonzero":return yes(a[0]!=0)
    if op=="positive":return yes(Fraction(a[0])>0)
    if op=="add":return Fraction(a[0]+a[1])
    if op=="multiply":return Fraction(a[0]*a[1])
    if op=="reciprocal":return Fraction(a[1],a[0])
    if op=="power":return Fraction(a[0])**a[1]
    if op=="realroot":return yes(a[0]>=0 or a[1]%2==1)
    if op=="abs":return Fraction(abs(a[0]))
    if op=="sqrt":
        n=math.isqrt(a[0])
        if n*n!=a[0]:raise ValueError("nonexact stimulus")
        return Fraction(n)
    if op=="zero_forces_other":return yes(a[0]!=0)
    if op=="zero_product":
        if a[0]==0:raise ValueError("invalid stimulus")
        return Fraction(0)
    if op=="distance":return Fraction(abs(a[0]-a[1]))
    if op=="interval":
        x,l,h,left,right=a
        return yes((x>l or x==l and left) and (x<h or x==h and right))
    if op=="signchange":return yes(a[0]%2==1)
    if op=="coord":return Fraction(a[a[2]])
    if op=="hypotenuse":return exact({"operation":"sqrt","args":[a[0]**2+a[1]**2]})
    if op=="mean":return (Fraction(a[0])+Fraction(a[1]))/2
    if op=="divide":return Fraction(a[0])/Fraction(a[1])
    if op=="proportional":return yes(a[0]*a[3]==a[1]*a[2])
    if op=="dot":return Fraction(a[0]*a[2]+a[1]*a[3])
    if op=="lookup":
        values=[y for x,y in a[0] if x==a[1]]
        if len(values)!=1:raise ValueError("ambiguous stimulus")
        return Fraction(values[0])
    if op=="parity":return "par" if a[0]%2==0 else "impar"
    if op=="injective":return yes(len({y for x,y in a[0]})==len(a[0]))
    raise ValueError("unknown operation")

def grade(item,answer,reason):
    if not isinstance(answer,str) or len(answer)>80 or type(reason) is not int or not 0<=reason<3:
        raise ValueError("invalid input")
    try:expected=exact(item)
    except (ValueError,TypeError,IndexError,KeyError,ArithmeticError,Invalid,Budget):
        return {"status":"INCONCLUSIVE","oracle_status":"INCONCLUSIVE","eligible_evidence":False}
    value=answer.strip().lower()
    if isinstance(expected,Fraction):
        if not re.fullmatch(r"[+-]?\d{1,16}(?:/\d{1,16}|\.\d{1,16})?",value):
            return {"status":"INVALID_INPUT"}
        try:value=Fraction(value)
        except (ValueError,ZeroDivisionError):return {"status":"INVALID_INPUT"}
    elif isinstance(expected,tuple):
        try:value=parse_interval(value)
        except (ValueError,TypeError,ZeroDivisionError):return {"status":"INVALID_INPUT"}
    else:
        value="".join(c for c in unicodedata.normalize("NFD",value) if not unicodedata.combining(c))
        if value not in (("si","no") if expected in ("si","no") else ("par","impar")):
            return {"status":"INVALID_INPUT"}
    accepted=value==expected and reason==0
    return {"status":"ASSESSED","accepted":accepted,"oracle_status":"VERIFIED" if value==expected else "REJECTED",
            "assisted":False,"eligible_evidence":False,"feedback":item["feedback"]}

class Store(SessionStore):
    def __init__(self,path):
        super().__init__(path)
        with closing(self.connect()) as db:
            db.execute("CREATE TABLE IF NOT EXISTS mm110_direct_probe_sessions (learner TEXT PRIMARY KEY,payload TEXT NOT NULL)")
    def _run(self,learner,fn):
        if not isinstance(learner,str) or not learner or len(learner)>128:raise ValueError("learner")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                row=db.execute("SELECT payload FROM mm110_direct_probe_sessions WHERE learner=?",(learner,)).fetchone()
                s=json.loads(row[0]) if row else {"revision":REVISION,"attempts":{}}
                if s["revision"]!=REVISION:raise ValueError("revision")
                result=fn(s)
                db.execute("INSERT INTO mm110_direct_probe_sessions VALUES (?,?) ON CONFLICT(learner) DO UPDATE SET payload=excluded.payload",(learner,json.dumps(s,ensure_ascii=False)))
                db.commit();return result
            except BaseException:db.rollback();raise
    @staticmethod
    def _group(s,g):
        records=s["attempts"]
        components=[]
        for c in GROUPS[g]["components"]:
            ids={i["id"] for i in c["items"]}
            tried=[a for a in records.values() if a["item"] in ids]
            observed=any(a.get("result",{}).get("accepted") is True for a in tried)
            used={a["item"] for a in tried if "result" in a}
            remaining=len(ids-used)
            state="OBSERVED" if observed else "EXHAUSTED" if not remaining else "REVIEW_AFTER_ATTEMPT" if used else "NOT_OBSERVED"
            components.append({"id":c["id"],"title":c["title"],"state":state,"remaining":remaining,
                               **({"review":c["items"][0]["feedback"]} if state=="EXHAUSTED" else {})})
        states={c["state"] for c in components}
        state="OBSERVED" if states=={"OBSERVED"} else "EXHAUSTED" if states<= {"OBSERVED","EXHAUSTED"} else "REVIEW_AFTER_ATTEMPT" if states & {"REVIEW_AFTER_ATTEMPT","EXHAUSTED"} else "NOT_OBSERVED"
        return {"state":state,"components":components}
    def report(self,learner):
        return self._run(learner,lambda s:{g:self._group(s,g) for g in GROUPS})
    def accepted_count(self,learner,group):
        """Read-only distinct accepted probe items for this learner and family."""
        if not isinstance(learner,str) or not learner or len(learner)>128 or group not in GROUPS:
            raise ValueError("probe scope")
        with closing(self.connect()) as db:
            row=db.execute("SELECT payload FROM mm110_direct_probe_sessions WHERE learner=?",(learner,)).fetchone()
        if not row:return 0
        s=json.loads(row[0])
        if s["revision"]!=REVISION:raise ValueError("revision")
        return len({a["item"] for a in s["attempts"].values()
                    if a["group"]==group and a.get("result",{}).get("status")=="ASSESSED"
                    and a["result"].get("accepted") is True})
    @staticmethod
    def _public(key,a):
        i=INDEX[a["item"]]
        return {"attempt_id":key,"id":i["id"],"group":a["group"],"component":a["component"],"prompt":i["prompt"],"choices":[i["choices"][n] for n in a["order"]]}
    def start(self,learner,group):
        if not isinstance(group,str) or group not in GROUPS:raise ValueError("unknown group")
        def run(s):
            for key,a in s["attempts"].items():
                if a["group"]==group and a["item"] in INDEX and "result" not in a:return self._public(key,a)
            view=self._group(s,group)
            used={a["item"] for a in s["attempts"].values()}
            for c in GROUPS[group]["components"]:
                if next(x for x in view["components"] if x["id"]==c["id"])["state"]=="OBSERVED":continue
                i=next((i for i in c["items"] if i["id"] not in used),None)
                if i:
                    key=uuid4().hex;order=list(range(3));secrets.SystemRandom().shuffle(order)
                    a={"group":group,"component":c["id"],"item":i["id"],"order":order}
                    s["attempts"][key]=a;return self._public(key,a)
            raise ValueError("no unseen probe")
        return self._run(learner,run)
    def submit(self,learner,attempt,answer,reason):
        if not isinstance(attempt,str) or len(attempt)!=32 or type(reason) is not int or not 0<=reason<3:raise ValueError("attempt")
        def run(s):
            a=s["attempts"][attempt]
            if "result" in a:
                if a["submission"]!=[answer,reason]:raise ValueError("conflicting replay")
                return dict(a["result"])
            item=INDEX.get(a["item"]) or HISTORICAL_INDEX[a["item"]]
            result=grade(item,answer,a["order"][reason])
            if result["status"]!="ASSESSED":return result
            a.update(submission=[answer,reason],result=result)
            return dict(result)
        return self._run(learner,run)
