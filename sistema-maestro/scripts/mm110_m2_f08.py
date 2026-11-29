"""M2 F08/F09 local pilot; no cross-module unlock or academic certificate."""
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
F09_BANK=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M2_F09_BANK.json").read_text(encoding="utf8"))["items"])
EXAM08=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M2_F08_EXAM.json").read_text(encoding="utf8"))["items"])
F10_BANK=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M2_F10_BANK.json").read_text(encoding="utf8"))["items"])
F11_BANK=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M2_F11_BANK.json").read_text(encoding="utf8"))["items"])
F12_BANK=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M2_F12_BANK.json").read_text(encoding="utf8"))["items"])
F13_BANK=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M2_F13_BANK.json").read_text(encoding="utf8"))["items"])
POOLS={"F08":BANK+EXAM08,"F09":F09_BANK,"F10":F10_BANK,"F11":F11_BANK,"F12":F12_BANK,"F13":F13_BANK}
ALL_INDEX={i["id"]:i for pool in POOLS.values() for i in pool}
PREVIOUS={"F09":"F08","F10":"F09","F11":"F10","F12":"F11","F13":"F12"}
_MANIFEST=json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_MANIFEST.json").read_text(encoding="utf8"))
RULES={r["objective_id"].split("-")[-1].upper():r["mastery_rule"] for r in _MANIFEST["routes"] if r["objective_id"].split("-")[-1].upper() in POOLS}
RULE=RULES["F08"]

def family_of(item):
    return item.split("-")[1].upper()
STAGES=("A","B","C1","C2","T")

def assess(item_id,exclusions,reason,numerator=None,denominator=None,lcd=None):
    item=ALL_INDEX[item_id]
    if type(reason) is not int or not 0<=reason<3:
        raise ValueError("reason")
    if family_of(item_id)=="F12":
        verdict=verify_isolated(item["operation"],*item["oracle_args"],numerator)
    elif family_of(item_id)=="F13":
        verdict=verify_isolated("rationalized",*item["oracle_args"],numerator,denominator)
    elif family_of(item_id)!="F08":
        verdict=verify_isolated("reduced_rational",item["expression"],numerator,denominator,exclusions)
    else:
        verdict=verify_isolated("domain",item["expression"],exclusions)
    if verdict.status=="VERIFIED" and "lcd_inputs" in item:
        verdict=verify_isolated("lcd",*item["lcd_inputs"],lcd)
    if family_of(item_id) in ("F12","F13") and exclusions:
        raise ValueError("no separate exclusion list for radical items")
    if family_of(item_id)=="F12" and denominator!="1":
        raise ValueError("single expression answer required")
    if verdict.status=="INCONCLUSIVE":
        return {"status":"RETRY"}
    if verdict.reason=="INVALID_FORMAT_OR_DOMAIN":
        return {"status":"INVALID_INPUT"}
    accepted=verdict.status=="VERIFIED" and reason==item["correct_reason"]
    feedback=("La identidad es correcta, pero queda un factor polinómico común. "+item["feedback"] if verdict.reason=="COMMON_FACTOR" else item["feedback"])
    if verdict.reason=="IRRATIONAL_DENOMINATOR":
        feedback="El denominador de la respuesta debe ser racional. "+item["feedback"]
    if verdict.reason in ("NOT_MONIC_COMMON_DENOMINATOR","NONMINIMAL_DENOMINATOR"):
        feedback="El denominador común debe ser mónico, divisible por ambos denominadores y de grado mínimo. "+item["feedback"]
    return {"status":"ASSESSED","accepted":accepted,"oracle_status":verdict.status,
            "assisted":item["stage"] in ("A","B"),"feedback":feedback,
            "eligible_evidence":accepted and item["stage"] not in ("A","B","E")}

def mastery(state,family="F08"):
    evidence=[]
    for key,a in state["attempts"].items():
        if family_of(a["item"])==family and a.get("result",{}).get("eligible_evidence") is True:
            i=ALL_INDEX[a["item"]]
            evidence.append({"evidence_id":key,"variant_family":i["family"],
                             "role":"TRANSFER" if i["stage"]=="T" else "PRACTICE",
                             "oracle_result":"VERIFIED","assisted":False,"idempotency_key":key})
    return derive_mastery({"mastery_evidence":evidence,"access_grants":[],"review_events":[]},RULES[family])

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
    def _view(s,family="F08"):
        if family not in POOLS:
            raise ValueError("unknown family")
        if family in PREVIOUS and mastery(s,PREVIOUS[family])!="MASTERED":
            return {"status":"LOCKED","stage":None,"completed":0,"mastery":"UNASSESSED","active":False}
        records={k:a for k,a in s["attempts"].items() if family_of(a["item"])==family and ALL_INDEX[a["item"]]["stage"]!="E" and not a.get("tutor")}
        passed={ALL_INDEX[a["item"]]["stage"] for a in records.values() if a.get("result",{}).get("accepted") is True}
        used={a["item"] for a in records.values() if ALL_INDEX[a["item"]]["stage"] not in ("A","B")}
        active=next((key for key,a in records.items() if "result" not in a),None)
        for stage in STAGES:
            if stage not in passed:
                candidates=[i for i in POOLS[family] if i["stage"]==stage and i["id"] not in used]
                return {"status":"IN_PROGRESS" if candidates or active else "EXHAUSTED",
                        "stage":stage,"completed":len(passed),"mastery":mastery(s,family),
                        "active":bool(active)}
        return {"status":"COMPLETE","stage":None,"completed":len(passed),"mastery":mastery(s,family),"active":False}
    @staticmethod
    def _public(key,a):
        i=ALL_INDEX[a["item"]]
        return {"family":family_of(a["item"]),"attempt_id":key,"id":i["id"],"stage":i["stage"],"expression":i["expression"],
                "prompt":i["prompt"],"choices":[i["choices"][n] for n in a["order"]],**({"tutor":True} if a.get("tutor") else {})}
    def progress(self,learner,family="F08"):
        return self._run(learner,lambda s:self._view(s,family))
    def active(self,learner):
        def run(s):
            return next(({**self._public(k,a),"recorded":"result" in a} if ALL_INDEX[a["item"]]["stage"]=="E" else self._public(k,a) for k,a in s["attempts"].items() if "result" not in a or (ALL_INDEX[a["item"]]["stage"]=="E" and not a.get("reviewed"))),None)
        return self._run(learner,run)
    def start(self,learner,family="F08",exam=False):
        def run(s):
            records=s["attempts"]
            for key,a in records.items():
                if "result" not in a or (ALL_INDEX[a["item"]]["stage"]=="E" and not a.get("reviewed")):
                    if a.get("tutor") or family_of(a["item"])!=family or (ALL_INDEX[a["item"]]["stage"]=="E")!=exam:
                        raise ValueError("complete active attempt")
                    return {**self._public(key,a),"recorded":"result" in a} if exam else self._public(key,a)
            view=self._view(s,family)
            if len(records)>=100 or (view["status"]!="COMPLETE" if exam else view["status"]!="IN_PROGRESS"):
                raise ValueError("route locked, complete, exhausted or attempt limit")
            used={a["item"] for a in records.values() if ALL_INDEX[a["item"]]["stage"] not in ("A","B")}
            stage="E" if exam else view["stage"]
            i=next((i for i in POOLS[family] if i["stage"]==stage and i["id"] not in used),None)
            if i is None:
                raise ValueError("fresh exam bank exhausted")
            key=uuid4().hex
            order=list(range(3))
            secrets.SystemRandom().shuffle(order)
            records[key]={"item":i["id"],"order":order}
            return self._public(key,records[key])
        return self._run(learner,run)
    def start_tutor(self,learner,family,stage):
        """Only A/B stimuli; never credit route stages or autonomous evidence."""
        if family not in POOLS or stage not in ("A","B"):
            raise ValueError("unknown tutor activity")
        def run(s):
            if self._view(s,family)["status"]=="LOCKED":
                raise ValueError("prerequisite")
            records=s["attempts"]
            for key,a in records.items():
                if "result" not in a or (ALL_INDEX[a["item"]]["stage"]=="E" and not a.get("reviewed")):
                    if a.get("tutor") and family_of(a["item"])==family and ALL_INDEX[a["item"]]["stage"]==stage:
                        return self._public(key,a)
                    raise ValueError("complete active attempt")
            if len(records)>=100:
                raise ValueError("attempt limit")
            i=next(i for i in POOLS[family] if i["stage"]==stage)
            key=uuid4().hex
            order=list(range(3))
            secrets.SystemRandom().shuffle(order)
            records[key]={"item":i["id"],"order":order,"tutor":True}
            return self._public(key,records[key])
        return self._run(learner,run)

    def submit(self,learner,key,exclusions,reason,numerator=None,denominator=None,lcd=None):
        if (type(reason) is not int or not 0<=reason<3 or not isinstance(exclusions,list)
                or len(exclusions)>16 or not all(isinstance(x,str) and len(x)<=256 for x in exclusions)):
            raise ValueError("invalid answer")
        def run(s):
            records=s["attempts"]
            a=records[key]
            pending=next((k for k,v in records.items() if "result" not in v or (ALL_INDEX[v["item"]]["stage"]=="E" and not v.get("reviewed"))),None)
            if pending is not None and pending!=key:
                raise ValueError("active attempt boundary")
            family=family_of(a["item"])
            exam=ALL_INDEX[a["item"]]["stage"]=="E"
            if family!="F08" and not all(isinstance(x,str) and len(x)<=256 for x in (numerator,denominator)):
                raise ValueError("polynomial fields required")
            submission=[exclusions,reason] if family=="F08" else [exclusions,reason,numerator,denominator]
            if family=="F10":
                if not isinstance(lcd,str) or len(lcd)>256:
                    raise ValueError("lcd field required")
                submission.append(lcd)
            if "result" in a:
                if a["submission"]!=submission:
                    raise ValueError("conflicting replay")
                return {"status":"RECORDED"} if exam else dict(a["result"])
            r=assess(a["item"],exclusions,a["order"][reason],numerator,denominator,lcd)
            if r["status"]=="ASSESSED":
                a.update(submission=submission,result=r)
                if exam:
                    return {"status":"RECORDED"}
                r["progress"]=self._view(s,family)
                if a.get("tutor"):
                    r["tutor"]=True
            return dict(r)
        return self._run(learner,run)

    def finish_exam(self,learner,key):
        def run(s):
            a=s["attempts"][key]
            if ALL_INDEX[a["item"]]["stage"]!="E" or "result" not in a:
                raise ValueError("exam not recorded")
            if any(k!=key and ("result" not in v or (ALL_INDEX[v["item"]]["stage"]=="E" and not v.get("reviewed"))) for k,v in s["attempts"].items()):
                raise ValueError("active attempt boundary")
            a["reviewed"]=True
            return dict(a["result"])
        return self._run(learner,run)

    def exam_available(self,learner,family):
        def run(s):
            used={a["item"] for a in s["attempts"].values()}
            return {"available":sum(i["stage"]=="E" and i["id"] not in used for i in POOLS[family])}
        return self._run(learner,run)
