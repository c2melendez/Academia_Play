"""Guided discovery: prediction, learner construction, justification, withdrawal.
Bounded exact expression interpreter; training only, never curriculum credit.
"""
import json,re,secrets
from pathlib import Path
from fractions import Fraction
from contextlib import closing
from mm110_m1_store import Store as SessionStore

SPEC=json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_GUIDED_BRIDGES.json").read_text(encoding="utf8"))
GROUPS={g["family"]:g for g in SPEC["groups"]}
REVISION="mm110-guided-bridges-r1"

def exact(expr,depth=0):
    if depth>8:raise ValueError("expression depth")
    if type(expr) in (str,int):return Fraction(expr)
    if not isinstance(expr,list) or not 2<=len(expr)<=3:raise ValueError("expression")
    op=expr[0];a=exact(expr[1],depth+1)
    if op=="abs" and len(expr)==2:return abs(a)
    if len(expr)!=3:raise ValueError("arity")
    b=exact(expr[2],depth+1)
    if op=="+":return a+b
    if op=="-":return a-b
    if op=="*":return a*b
    if op=="/":return a/b
    if op=="max":return max(a,b)
    if op=="pow" and b.denominator==1 and abs(b)<=12:return a**int(b)
    raise ValueError("operation")

def parse(value):
    if not isinstance(value,str) or not re.fullmatch(r"[+-]?\d{1,12}(?:/\d{1,12}|\.\d{1,12})?",value.strip()):raise ValueError("exact rational required")
    try:return Fraction(value.strip())
    except ZeroDivisionError:raise ValueError("zero denominator") from None

class Store(SessionStore):
    def __init__(self,path):
        super().__init__(path)
        with closing(self.connect()) as db:
            db.execute("CREATE TABLE IF NOT EXISTS mm110_bridge_sessions (learner TEXT PRIMARY KEY,payload TEXT NOT NULL)")
    def _run(self,learner,fn):
        if not isinstance(learner,str) or not learner or len(learner)>128:raise ValueError("learner")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                row=db.execute("SELECT payload FROM mm110_bridge_sessions WHERE learner=?",(learner,)).fetchone()
                s=json.loads(row[0]) if row else {"revision":REVISION,"groups":{}}
                if s["revision"]!=REVISION:raise ValueError("revision")
                result=fn(s["groups"])
                db.execute("INSERT INTO mm110_bridge_sessions VALUES (?,?) ON CONFLICT(learner) DO UPDATE SET payload=excluded.payload",(learner,json.dumps(s,ensure_ascii=False)))
                db.commit();return result
            except BaseException:db.rollback();raise
    @staticmethod
    def _view(f,a):
        g=GROUPS[f];phase=a["phase"]
        view={"family":f,"title":g["title"],"phase":phase,"training_only":True,"eligible_evidence":False}
        if phase=="PREDICT":view.update(stimulus=g["stimulus"],prompt=g["prediction"]["prompt"])
        elif phase=="BUILD":view.update(stimulus=g["stimulus"],organizer=g["organizer"],rows=[r["label"] for r in g["rows"]],prediction_accepted=a["prediction_accepted"])
        elif phase=="EXPLAIN":view.update(stimulus=g["stimulus"],organizer=g["organizer"],rows=[r["label"] for r in g["rows"]],values=a["values"],choices=[g["choices"][i] for i in a["order"]])
        elif phase=="REFLECT":view.update(explanation=g["explanation"])
        elif phase=="WITHDRAW":view.update(prompt=g["withdrawal"]["prompt"])
        elif phase=="DONE":view.update(withdrawal_accepted=a["withdrawal_accepted"],route=g["route"],explanation=g["explanation"])
        return view
    def report(self,u):
        return self._run(u,lambda s:[{"family":f,"title":g["title"],"phase":s.get(f,{}).get("phase","NOT_STARTED")} for f,g in GROUPS.items()])
    def start(self,u,f):
        if not isinstance(f,str) or f not in GROUPS:raise ValueError("family")
        def run(s):
            if f not in s:
                order=list(range(3));secrets.SystemRandom().shuffle(order)
                s[f]={"phase":"PREDICT","order":order,"tries":0}
            return self._view(f,s[f])
        return self._run(u,run)
    def submit(self,u,f,phase,data):
        if not isinstance(f,str) or f not in GROUPS or not isinstance(data,dict):raise ValueError("family/data")
        def run(s):
            a=s[f];g=GROUPS[f]
            if a["phase"]!=phase:raise ValueError("stale phase")
            if phase=="PREDICT" and set(data)=={"answer"}:
                a["prediction_accepted"]=parse(data["answer"])==exact(g["prediction"]["expr"])
                a["phase"]="BUILD"
            elif phase=="BUILD" and set(data)=={"values"}:
                values=data["values"]
                if not isinstance(values,list) or len(values)!=len(g["rows"]):raise ValueError("row count")
                correct=[parse(v)==exact(r["expr"]) for v,r in zip(values,g["rows"])]
                if not all(correct):
                    # No answer values are supplied; the learner revises the table.
                    a["tries"]=min(1000,a["tries"]+1)
                    return {**self._view(f,a),"row_correct":correct,"feedback":"Revisa las celdas marcadas. Conserva los signos y opera cada parte."}
                a["values"]=[str(parse(v)) for v in values];a["phase"]="EXPLAIN"
            elif phase=="EXPLAIN" and set(data)=={"reason"}:
                n=data["reason"]
                if type(n) is not int or not 0<=n<3:raise ValueError("reason")
                if a["order"][n]!=0:return {**self._view(f,a),"feedback":"Revisa la justificación: los resultados de la tabla deben corresponder a la regla general."}
                a["phase"]="REFLECT"
            elif phase=="REFLECT" and not data:
                a["phase"]="WITHDRAW"
            elif phase=="WITHDRAW" and set(data)=={"answer"}:
                a["withdrawal_accepted"]=parse(data["answer"])==exact(g["withdrawal"]["expr"])
                a["phase"]="DONE"
            else:raise ValueError("invalid phase or payload")
            return self._view(f,a)
        return self._run(u,run)
