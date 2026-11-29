"""First approved F08 local slice; no cross-module unlock or academic certificate."""
import json
import secrets
from pathlib import Path
from contextlib import closing
from uuid import uuid4
from mm110_m1_store import Store as SessionStore
from mm110_polynomial_worker import verify_isolated
from progress_policy import derive_mastery

REVISION="7a5f97c25c158fe55518947a3387d45e21bb21f8df568f604799a8bde139416a"
BANK=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M2_F08_BANK.json").read_text(encoding="utf8"))["items"])
INDEX={i["id"]:i for i in BANK}
RULE={"distinct_variant_families":2,"requires_transfer":True,"unassisted_required":True}
STAGES=("A","B","C1","C2","T")

def assess(item_id,exclusions,reason):
    item=INDEX[item_id]
    if type(reason) is not int or not 0<=reason<3:
        raise ValueError("reason")
    verdict=verify_isolated("domain",item["expression"],exclusions)
    if verdict.status=="INCONCLUSIVE":
        return {"status":"RETRY"}
    if verdict.reason=="INVALID_FORMAT_OR_DOMAIN":
        return {"status":"INVALID_INPUT"}
    accepted=verdict.status=="VERIFIED" and reason==item["correct_reason"]
    return {"status":"ASSESSED","accepted":accepted,"oracle_status":verdict.status,
            "assisted":item["stage"] in ("A","B"),"feedback":item["feedback"],
            "eligible_evidence":accepted and item["stage"] not in ("A","B")}

def mastery(state):
    evidence=[]
    for key,a in state["attempts"].items():
        if a.get("result",{}).get("eligible_evidence") is True:
            i=INDEX[a["item"]]
            evidence.append({"evidence_id":key,"variant_family":i["family"],
                             "role":"TRANSFER" if i["stage"]=="T" else "PRACTICE",
                             "oracle_result":"VERIFIED","assisted":False,"idempotency_key":key})
    return derive_mastery({"mastery_evidence":evidence,"access_grants":[],"review_events":[]},RULE)

class Store(SessionStore):
    """Reuse local opaque-token methods; keep F08 progress in a separate table."""
    def __init__(self,path):
        super().__init__(path)
        with closing(self.connect()) as db:
            db.execute("CREATE TABLE IF NOT EXISTS m2_f08_sessions (learner TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    def _run(self,learner,fn):
        if not isinstance(learner,str) or not learner or len(learner)>128:
            raise ValueError("invalid learner")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                row=db.execute("SELECT payload FROM m2_f08_sessions WHERE learner=?",(learner,)).fetchone()
                s=json.loads(row[0]) if row else {"revision":REVISION,"attempts":{}}
                if s["revision"]!=REVISION:
                    raise ValueError("revision mismatch")
                r=fn(s)
                db.execute("INSERT INTO m2_f08_sessions VALUES (?,?) ON CONFLICT(learner) DO UPDATE SET payload=excluded.payload",
                           (learner,json.dumps(s,ensure_ascii=False)))
                db.commit()
                return r
            except BaseException:
                db.rollback()
                raise
    @staticmethod
    def _view(s):
        records=s["attempts"]
        passed={INDEX[a["item"]]["stage"] for a in records.values() if a.get("result",{}).get("accepted") is True}
        used={a["item"] for a in records.values() if INDEX[a["item"]]["stage"] not in ("A","B")}
        active=next((key for key,a in records.items() if "result" not in a),None)
        for stage in STAGES:
            if stage not in passed:
                candidates=[i for i in BANK if i["stage"]==stage and i["id"] not in used]
                return {"status":"IN_PROGRESS" if candidates or active else "EXHAUSTED",
                        "stage":stage,"completed":len(passed),"mastery":mastery(s),
                        "active":bool(active)}
        return {"status":"COMPLETE","stage":None,"completed":len(passed),"mastery":mastery(s),"active":False}
    @staticmethod
    def _public(key,a):
        i=INDEX[a["item"]]
        return {"attempt_id":key,"id":i["id"],"stage":i["stage"],"expression":i["expression"],
                "prompt":i["prompt"],"choices":[i["choices"][n] for n in a["order"]]}
    def progress(self,learner):
        return self._run(learner,self._view)
    def active(self,learner):
        def run(s):
            return next((self._public(k,a) for k,a in s["attempts"].items() if "result" not in a),None)
        return self._run(learner,run)
    def start(self,learner):
        def run(s):
            records=s["attempts"]
            for key,a in records.items():
                if "result" not in a:
                    return self._public(key,a)
            view=self._view(s)
            if view["status"]!="IN_PROGRESS" or len(records)>=100:
                raise ValueError("route complete, exhausted or attempt limit")
            used={a["item"] for a in records.values() if INDEX[a["item"]]["stage"] not in ("A","B")}
            i=next(i for i in BANK if i["stage"]==view["stage"] and i["id"] not in used)
            key=uuid4().hex
            order=list(range(3))
            secrets.SystemRandom().shuffle(order)
            records[key]={"item":i["id"],"order":order}
            return self._public(key,records[key])
        return self._run(learner,run)
    def submit(self,learner,key,exclusions,reason):
        if (type(reason) is not int or not 0<=reason<3 or not isinstance(exclusions,list)
                or len(exclusions)>16 or not all(isinstance(x,str) and len(x)<=256 for x in exclusions)):
            raise ValueError("invalid answer")
        def run(s):
            records=s["attempts"]
            a=records[key]
            pending=next((k for k,v in records.items() if "result" not in v),None)
            if pending is not None and pending!=key:
                raise ValueError("active attempt boundary")
            submission=[exclusions,reason]
            if "result" in a:
                if a["submission"]!=submission:
                    raise ValueError("conflicting replay")
                return dict(a["result"])
            r=assess(a["item"],exclusions,a["order"][reason])
            if r["status"]=="ASSESSED":
                a.update(submission=submission,result=r)
                r["progress"]=self._view(s)
            return dict(r)
        return self._run(learner,run)
