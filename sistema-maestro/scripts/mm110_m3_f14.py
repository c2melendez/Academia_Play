"""M3 F14 local pilot, separate revision and evidence from M2."""
import json,secrets
from pathlib import Path
from contextlib import closing
from uuid import uuid4
from mm110_m1_store import Store as SessionStore
from mm110_polynomial_worker import verify_isolated
from progress_policy import derive_mastery

REVISION="d4cdb6d9d54950fe307246806cd26745df799140be38810f3f667ac346ef9f38"
BANK=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M3_F14_BANK.json").read_text(encoding="utf8"))["items"])
INDEX={i["id"]:i for i in BANK}
POOLS={"F14":BANK}
for _f in ("F15","F16","F17","F18","F19","F20","F21"):
    POOLS[_f]=tuple(json.loads((Path(__file__).resolve().parents[1]/("docs/mm110/MM110_M3_"+_f+"_BANK.json")).read_text(encoding="utf8"))["items"])
ALL_INDEX={i["id"]:i for pool in POOLS.values() for i in pool}
STAGES=("A","B","C1","C2","T")
RULE={"distinct_variant_families":2,"requires_transfer":True,"unassisted_required":True}

def assess(item_id,step,solution,reason):
    item=ALL_INDEX[item_id]
    if type(reason) is not int or not 0<=reason<3:raise ValueError("reason")
    method=item.get("method")
    if method=="rational":v=verify_isolated("rational_equation",item["expression"],step,solution)
    elif method in ("poly-factor","substitution"):v=verify_isolated("higher_equation",item["expression"],method,step,solution)
    elif method=="radical-equation":v=verify_isolated("radical_equation",item["expression"],step,solution)
    elif method=="absolute-equation":v=verify_isolated("absolute_equation",item["expression"],step,solution)
    elif method=="context-model":v=verify_isolated("context_model",json.dumps(item["spec"]),step,solution)
    elif method:v=verify_isolated("quadratic",item["expression"],method,step,solution)
    else:v=verify_isolated("linear_step",item["expression"],step,solution,item["expected"][0])
    if v.status=="INCONCLUSIVE":return {"status":"RETRY"}
    if v.reason=="INVALID_FORMAT_OR_DOMAIN":return {"status":"INVALID_INPUT"}
    accepted=v.status=="VERIFIED" and reason==item["correct_reason"]
    prefix={"MODEL_EQUATION_MISMATCH":"La ecuación no representa las cantidades del enunciado. ","MODEL_UNIT_MISMATCH":"La unidad de la incógnita no corresponde. ","MODEL_DOMAIN_MISMATCH":"Revisa las restricciones contextuales de la incógnita. ","MODEL_SOLUTION_MISMATCH":"Filtra las soluciones según el dominio y comprueba el modelo. ","RADICAL_SQUARED_MISMATCH":"Revisa la diferencia P−Q². ","RADICAL_CANDIDATE_MISMATCH":"Faltan candidatos del cuadrado o se añadieron valores ajenos. ","RADICAL_SOLUTION_MISMATCH":"Verifica los signos y la ecuación original. ","ABSOLUTE_BRANCH_MISMATCH":"Comprueba ambas ramas o la imposibilidad de distancia negativa. ","ABSOLUTE_SOLUTION_MISMATCH":"Revisa el conjunto completo de soluciones. ","EQUATION_DOMAIN_MISMATCH":"Faltan restricciones originales o se añadieron exclusiones incorrectas. ","EQUATION_LCD_MISMATCH":"El MCD mónico no coincide. ","EQUATION_CLEARED_MISMATCH":"El polinomio al eliminar denominadores no coincide. ","EQUATION_ROOT_SET_MISMATCH":"Comprueba los candidatos y las exclusiones originales. ","HIGHER_FACTOR_MISMATCH":"El producto debe reconstruir todo el polinomio. ","HIGHER_SUBSTITUTION_MISMATCH":"La sustitución no conserva los coeficientes. ","HIGHER_ROOT_SET_MISMATCH":"Comprueba todas las raíces reales, incluso cero y ambos signos. ","QUADRATIC_ROOT_SET_MISMATCH":"El conjunto de raíces reales no coincide. ","QUADRATIC_FACTOR_MISMATCH":"Los factores no reconstruyen el polinomio original. ","QUADRATIC_SQUARE_MISMATCH":"La forma de cuadrado completo no es exacta. ","QUADRATIC_DISCRIMINANT_MISMATCH":"Revisa los coeficientes y el discriminante. ","STEP_NOT_EQUIVALENT":"El paso cambia el conjunto solución. ",
            "STEP_NOT_CHANGED":"Es necesario realizar una operación, no solo reescribir. ",
            "STEP_NOT_REVERSIBLE_OPERATION":"El paso no corresponde a una sola operación reversible común. ",
            "STEP_REASON_MISMATCH":"El paso no corresponde a la operación que se está evaluando. ",
            "SOLUTION_SET_MISMATCH":"El conjunto solución no coincide con el original. "}.get(v.reason,"")
    if v.status=="VERIFIED" and not accepted:prefix="El paso y el conjunto son correctos, pero la justificación no corresponde. "
    return {"status":"ASSESSED","accepted":accepted,"oracle_status":v.status,"oracle_reason":v.reason,
            "assisted":item["stage"] in ("A","B"),"feedback":prefix+item["feedback"],
            "eligible_evidence":accepted and item["stage"] in ("C1","C2","T")}

class Store(SessionStore):
    def __init__(self,path,family="F14"):
        if family not in POOLS:raise ValueError("family")
        self.family=family;self.index={i["id"]:i for i in POOLS[family]}
        self.bank=tuple(i for i in POOLS[family] if not i.get("retired_from_new_attempts"))
        self.table="m3_"+family.lower()+"_sessions"
        super().__init__(path)
        with closing(self.connect()) as db:
            db.execute(f"CREATE TABLE IF NOT EXISTS {self.table} (learner TEXT PRIMARY KEY,payload TEXT NOT NULL)")
    def _run(self,learner,fn):
        if not isinstance(learner,str) or not learner or len(learner)>128:raise ValueError("learner")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                row=db.execute(f"SELECT payload FROM {self.table} WHERE learner=?",(learner,)).fetchone()
                s=json.loads(row[0]) if row else {"revision":REVISION,"attempts":{}}
                if s["revision"]!=REVISION:raise ValueError("revision mismatch")
                if any(a.get("batch") and not a.get("reviewed") for a in s["attempts"].values()):raise ValueError("cumulative exam active")
                result=fn(s)
                db.execute(f"INSERT INTO {self.table} VALUES (?,?) ON CONFLICT(learner) DO UPDATE SET payload=excluded.payload",(learner,json.dumps(s,ensure_ascii=False)))
                db.commit();return result
            except BaseException:db.rollback();raise
    @staticmethod
    def _pending(s):
        return next(((k,a) for k,a in s["attempts"].items() if "result" not in a or (a["mode"]=="exam" and not a.get("reviewed"))),None)
    def _public(self,k,a):
        i=self.index[a["item"]]
        return {"attempt_id":k,"id":i["id"],"stage":i["stage"],"mode":a["mode"],"expression":i["expression"],"prompt":i["prompt"],"choices":[i["choices"][n] for n in a["order"]],"recorded":"result" in a,**({"method":i["method"]} if "method" in i else {})}
    def _view(self,s):
        records=s["attempts"]
        route=[(k,a) for k,a in records.items() if a["mode"]=="route"]
        passed={self.index[a["item"]]["stage"] for _,a in route if a.get("result",{}).get("accepted")}
        evidence=[{"evidence_id":k,"variant_family":self.index[a["item"]]["family"],"role":"TRANSFER" if self.index[a["item"]]["stage"]=="T" else "PRACTICE","oracle_result":"VERIFIED","assisted":False,"idempotency_key":k} for k,a in route if a.get("result",{}).get("eligible_evidence")]
        mastery=derive_mastery({"mastery_evidence":evidence,"access_grants":[],"review_events":[]},RULE)
        used={a["item"] for a in records.values() if self.index[a["item"]]["stage"] not in ("A","B")}
        seen={self.index[a["item"]]["subskill"] for a in records.values() if a["mode"] in ("route","coverage") and a.get("result",{}).get("accepted") and self.index[a["item"]]["subskill"]}
        required={i["subskill"] for i in self.bank if i["subskill"]}
        review={self.index[a["item"]]["subskill"] for a in records.values()
                if a["mode"] in ("route","coverage") and self.index[a["item"]]["subskill"]
                and a.get("result",{}).get("status")=="ASSESSED" and a["result"].get("accepted") is False
                and a["result"].get("assisted") is False and a["result"].get("oracle_status") in ("VERIFIED","REJECTED")}
        missing=required-seen
        available=[i for i in self.bank if i["subskill"] in missing and i["id"] not in used]
        stage=next((st for st in STAGES if st not in passed),None)
        pending=self._pending(s)
        status="COMPLETE" if stage is None else "IN_PROGRESS" if any(i["stage"]==stage and i["id"] not in used for i in self.bank) or pending else "EXHAUSTED"
        if len(records)>=100 and not pending and stage is not None:status="ATTEMPT_LIMIT"
        return {"status":status,"stage":stage,"completed":len(passed),"mastery":mastery,
                "coverage":{"required":sorted(required),"observed":sorted(seen),"missing":sorted(missing),"review_after_attempt":sorted(review-seen),"available":len(available),"exhausted":sorted(missing-{i["subskill"] for i in available})},
                "exam_available":sum(i["stage"]=="E" and i["id"] not in used for i in self.bank)}
    def progress(self,u):return self._run(u,self._view)
    def active(self,u):
        def run(s):
            a=self._pending(s)
            return self._public(*a) if a else None
        return self._run(u,run)
    def start(self,u,mode="route",stage=None,skill=None):
        if mode not in ("route","tutor","exam","coverage"):raise ValueError("mode")
        if skill is not None and (mode!="coverage" or not isinstance(skill,str) or not skill or len(skill)>128):raise ValueError("unknown subskill")
        def run(s):
            pending=self._pending(s)
            if pending:
                k,a=pending
                if a["mode"]!=mode or (mode=="tutor" and self.index[a["item"]]["stage"]!=stage) or (skill is not None and self.index[a["item"]]["subskill"]!=skill):raise ValueError("active attempt")
                return self._public(k,a)
            view=self._view(s);records=s["attempts"]
            if len(records)>=100:raise ValueError("attempt limit")
            used={a["item"] for a in records.values() if self.index[a["item"]]["stage"] not in ("A","B")}
            if mode=="route":
                if view["status"]!="IN_PROGRESS":raise ValueError("route unavailable")
                candidates=[i for i in self.bank if i["stage"]==view["stage"] and i["id"] not in used]
            elif mode=="tutor":
                if stage not in ("A","B"):raise ValueError("tutor stage")
                candidates=[i for i in self.bank if i["stage"]==stage]
            else:
                if view["status"]!="COMPLETE":raise ValueError("route incomplete")
                candidates=[i for i in self.bank if i["id"] not in used and (i["stage"]=="E" if mode=="exam" else i["subskill"] in view["coverage"]["missing"] and (skill is None or i["subskill"]==skill))]
            if not candidates:raise ValueError("bank exhausted")
            i=secrets.SystemRandom().choice(candidates) if mode=="exam" else candidates[0]
            key=uuid4().hex;order=list(range(3));secrets.SystemRandom().shuffle(order)
            records[key]={"item":i["id"],"mode":mode,"order":order}
            return self._public(key,records[key])
        return self._run(u,run)
    def submit(self,u,key,step,solution,reason):
        if not all(isinstance(v,str) and len(v)<=256 for v in (step,solution)) or type(reason) is not int or not 0<=reason<3:raise ValueError("answer")
        def run(s):
            a=s["attempts"][key];pending=self._pending(s)
            if a.get("batch"):raise ValueError("cumulative exam only")
            if pending and pending[0]!=key:raise ValueError("active attempt boundary")
            submission=[step,solution,reason]
            if "result" in a:
                if a["submission"]!=submission:raise ValueError("conflicting replay")
                return {"status":"RECORDED"} if a["mode"]=="exam" else dict(a["result"])
            if a["mode"]=="exam":
                # Defer even the oracle until explicit finish.
                a.update(submission=submission,result={"status":"RECORDED"})
                return {"status":"RECORDED"}
            r=assess(a["item"],step,solution,a["order"][reason])
            if r["status"]!="ASSESSED":return r
            if a["mode"]!="route":
                r["coverage_evidence"]=a["mode"]=="coverage" and r["accepted"]
                r["eligible_evidence"]=False
            a.update(submission=submission,result=r)
            r["progress"]=self._view(s)
            return dict(r)
        return self._run(u,run)
    def finish_exam(self,u,key):
        def run(s):
            a=s["attempts"][key];pending=self._pending(s)
            if a.get("batch") or a["mode"]!="exam" or "submission" not in a or pending and pending[0]!=key:raise ValueError("exam boundary")
            if not a.get("reviewed"):
                step,solution,reason=a["submission"]
                r=assess(a["item"],step,solution,a["order"][reason])
                i=self.index[a["item"]]
                a["result"]={**r,"eligible_evidence":False,"expected":i["expected"],"feedback":i["feedback"]}
                a["reviewed"]=True
            return dict(a["result"])
        return self._run(u,run)
