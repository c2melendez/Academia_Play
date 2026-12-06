"""F22 assessment adapter: exact oracle and independent reasoning choice."""
import json
from pathlib import Path
from mm110_polynomial_worker import verify_isolated

REVISION="992d6f3d82a7423edf1301cc869022c6a4e7b4bfdda931b5f315df4c6a9d5752"
BANK=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M4_F22_BANK.json").read_text(encoding="utf8"))["items"])
INDEX={i["id"]:i for i in BANK}
POOLS={"F22":BANK,"F23":tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M4_F23_BANK.json").read_text(encoding="utf8"))["items"])}
POOLS["F24"]=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M4_F24_BANK.json").read_text(encoding="utf8"))["items"])
POOLS["F25"]=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M4_F25_BANK.json").read_text(encoding="utf8"))["items"])
POOLS["F26"]=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M4_F26_BANK.json").read_text(encoding="utf8"))["items"])
POOLS["F27"]=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M4_F27_BANK.json").read_text(encoding="utf8"))["items"])
POOLS["F28"]=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M4_F28_BANK.json").read_text(encoding="utf8"))["items"])
ALL_INDEX={i["id"]:i for pool in POOLS.values() for i in pool}

def assess(item_id,solution,reason,step=None):
    item=ALL_INDEX[item_id]
    if type(reason) is not int or not 0<=reason<len(item["choices"]):
        raise ValueError("reason")
    if item["operation"]=="affine_inequality":
        v=verify_isolated("affine_inequality_reason",item["expression"],step,solution,item["expected"][0])
    elif item["operation"]=="context_inequality":
        v=verify_isolated("context_inequality",item["model"],step,solution)
    elif item["operation"] in ("polynomial_sign","rational_sign","absolute_inequality"):
        v=verify_isolated(item["operation"],item["expression"],step,solution)
    elif item["operation"]=="compound_branches":
        v=verify_isolated("compound_branches",item["left"],item["right"],item["connective"],step,solution)
    else:
        v=verify_isolated("interval_set",item["operation"],item["left"],item["right"],solution)
    if v.status=="INCONCLUSIVE":return {"status":"RETRY"}
    if v.reason=="INVALID_FORMAT_OR_DOMAIN":return {"status":"INVALID_INPUT"}
    accepted=v.status=="VERIFIED" and reason==item["correct_reason"]
    diagnosis=""
    if item["operation"]=="context_inequality":
        diagnosis={
            "CONTEXT_MODEL_MISMATCH":"Revisa la traducción del enunciado: una solución equivalente no demuestra el modelo original. ",
            "CONTEXT_UNIT_MISMATCH":"La unidad debe corresponder a la incógnita, no a la cantidad comparada. ",
            "CONTEXT_DOMAIN_MISMATCH":"Distingue el intervalo físico original del conjunto factible y el tipo entero o continuo. ",
            "CONTEXT_SOLUTION_MISMATCH":"Comprueba los extremos abiertos/cerrados, el dominio físico y el filtrado de enteros. ",
        }.get(v.reason,"")
    return {"status":"ASSESSED","accepted":accepted,"oracle_status":v.status,
            "oracle_reason":v.reason,"assisted":item["stage"] in ("A","B"),
            "eligible_evidence":accepted and item["stage"] in ("C1","C2","T"),
            "feedback":("Revisa la justificación. " if v.status=="VERIFIED" and not accepted else "")+diagnosis+item["feedback"]}

import secrets
from contextlib import closing
from uuid import uuid4
from mm110_m1_store import Store as SessionStore
from progress_policy import derive_mastery

STAGES=("A","B","C1","C2","T")
RULE={"distinct_variant_families":2,"requires_transfer":True,"unassisted_required":True}

class Store(SessionStore):
    pools=POOLS
    revision=REVISION
    module_prefix="m4"
    @staticmethod
    def grade(item,solution,reason,step):return assess(item,solution,reason,step)
    @property
    def needs_step(self):return self.family!="F22"
    def __init__(self,path,family="F22"):
        if family not in self.pools:raise ValueError("family")
        self.family=family;self.index={i["id"]:i for i in self.pools[family]};self.bank=tuple(i for i in self.pools[family] if not i.get("retired_from_new_attempts"))
        self.table=self.module_prefix+"_"+family.lower()+"_sessions"
        super().__init__(path)
        with closing(self.connect()) as db:
            db.execute(f"CREATE TABLE IF NOT EXISTS {self.table} (learner TEXT PRIMARY KEY,payload TEXT NOT NULL)")
    def _run(self,learner,fn):
        if not isinstance(learner,str) or not learner or len(learner)>128:raise ValueError("learner")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                row=db.execute(f"SELECT payload FROM {self.table} WHERE learner=?",(learner,)).fetchone()
                s=json.loads(row[0]) if row else {"revision":self.revision,"attempts":{}}
                if s["revision"]!=self.revision:raise ValueError("revision mismatch")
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
        return {"attempt_id":k,"id":i["id"],"stage":i["stage"],"mode":a["mode"],"operation":i["operation"],**({"expression":i["expression"]} if "expression" in i else {"left":i["left"],"right":i["right"]}),**({"connective":i["connective"]} if "connective" in i else {}),"prompt":i["prompt"],"choices":[i["choices"][n] for n in a["order"]],"recorded":"result" in a}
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
        status="COMPLETE" if stage is None else "IN_PROGRESS" if any(i["stage"]==stage and i["id"] not in used and not i.get("coverage_only") for i in self.bank) or pending else "EXHAUSTED"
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
                candidates=[i for i in self.bank if i["stage"]==view["stage"] and i["id"] not in used and not i.get("coverage_only")]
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
    def submit(self,u,key,solution,reason,step=None):
        if not all(isinstance(v,str) and len(v)<=256 for v in (solution,)) or type(reason) is not int or not 0<=reason<3:raise ValueError("answer")
        if self.needs_step and (not isinstance(step,str) or len(step)>256):raise ValueError("step")
        if not self.needs_step and step is not None:raise ValueError("unexpected step")
        def run(s):
            a=s["attempts"][key];pending=self._pending(s)
            if a.get("batch"):raise ValueError("cumulative exam only")
            if pending and pending[0]!=key:raise ValueError("active attempt boundary")
            submission=[solution,reason] if not self.needs_step else [solution,reason,step]
            if "result" in a:
                if a["submission"]!=submission:raise ValueError("conflicting replay")
                return {"status":"RECORDED"} if a["mode"]=="exam" else dict(a["result"])
            if a["mode"]=="exam":
                # Defer even the oracle until explicit finish.
                a.update(submission=submission,result={"status":"RECORDED"})
                return {"status":"RECORDED"}
            r=self.grade(a["item"],solution,a["order"][reason],step)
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
                solution,reason,*rest=a["submission"]
                step=rest[0] if rest else None
                r=self.grade(a["item"],solution,a["order"][reason],step)
                i=self.index[a["item"]]
                a["result"]={**r,"eligible_evidence":False,"expected":i["expected"],"feedback":i["feedback"]}
                a["reviewed"]=True
            return dict(a["result"])
        return self._run(u,run)
