"""M2 F08–F13 local pilot; no cross-module unlock or academic certificate."""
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
_COVERAGE=json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M2_RECOVERY.json").read_text(encoding="utf8"))
RECOVERY=tuple(_COVERAGE["items"])
SUBSKILLS=_COVERAGE["subskills"]
for _f in POOLS:
    POOLS[_f]+=tuple(i for i in RECOVERY if i["id"].split("-")[1].upper()==_f)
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
    if "lcd_inputs" in item and verdict.status != "INCONCLUSIVE" and verdict.reason != "INVALID_FORMAT_OR_DOMAIN":
        lcd_verdict = verify_isolated("lcd", *item["lcd_inputs"], lcd)
        if verdict.status == "VERIFIED" or lcd_verdict.reason == "INVALID_FORMAT_OR_DOMAIN":
            verdict = lcd_verdict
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
        if not a.get("coverage_only") and family_of(a["item"])==family and a.get("result",{}).get("eligible_evidence") is True:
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
    def _coverage(s,family):
        items=[i for i in POOLS[family] if i["id"] in SUBSKILLS]
        records=[a for a in s["attempts"].values() if a["item"] in SUBSKILLS and family_of(a["item"])==family]
        used={a["item"] for a in records}
        required={SUBSKILLS[i["id"]] for i in items}
        observed={SUBSKILLS[a["item"]] for a in records if a.get("result",{}).get("oracle_status")=="VERIFIED" and a["result"].get("accepted") is True and a["result"].get("assisted") is False}
        candidates=[i for i in items if i["id"] not in used and SUBSKILLS[i["id"]] not in observed]
        review={SUBSKILLS[a["item"]] for a in records
                if a.get("result",{}).get("status")=="ASSESSED" and a["result"].get("accepted") is False
                and a["result"].get("assisted") is False and a["result"].get("oracle_status") in ("VERIFIED","REJECTED")}
        missing=required-observed
        recoverable={SUBSKILLS[i["id"]] for i in candidates}
        return {"scope":"REGISTERED_AUTONOMOUS_BANK_ONLY","required":sorted(required),"observed":sorted(observed),
                "not_observed":sorted(missing),"review_after_attempt":sorted(review-observed),"available":len(candidates),"exhausted":sorted(missing-recoverable)}

    @staticmethod
    def _view(s,family="F08",*,review_only=False):
        if family not in POOLS:
            raise ValueError("unknown family")
        if not review_only and family in PREVIOUS and mastery(s,PREVIOUS[family])!="MASTERED":
            return {"status":"LOCKED","stage":None,"completed":0,"mastery":"UNASSESSED","active":False,"subskill_coverage":Store._coverage(s,family)}
        records={k:a for k,a in s["attempts"].items() if family_of(a["item"])==family and ALL_INDEX[a["item"]]["stage"]!="E" and not a.get("tutor") and not a.get("coverage_only")}
        passed={ALL_INDEX[a["item"]]["stage"] for a in records.values() if a.get("result",{}).get("accepted") is True}
        used={a["item"] for a in records.values() if ALL_INDEX[a["item"]]["stage"] not in ("A","B")}
        active=next((key for key,a in records.items() if "result" not in a),None)
        for stage in STAGES:
            if stage not in passed:
                candidates=[i for i in POOLS[family] if i["stage"]==stage and i["id"] not in used]
                return {"status":"IN_PROGRESS" if candidates or active else "EXHAUSTED",
                        "stage":stage,"completed":len(passed),"mastery":mastery(s,family),
                        "active":bool(active),"subskill_coverage":Store._coverage(s,family)}
        return {"status":"COMPLETE","stage":None,"completed":len(passed),"mastery":mastery(s,family),"active":False,"subskill_coverage":Store._coverage(s,family)}
    @staticmethod
    def _public(key,a):
        i=ALL_INDEX[a["item"]]
        return {"family":family_of(a["item"]),"attempt_id":key,"id":i["id"],"stage":i["stage"],"expression":i["expression"],
                "prompt":i["prompt"],"choices":[i["choices"][n] for n in a["order"]],**({"tutor":True} if a.get("tutor") else {}),**({"coverage_only":True} if a.get("coverage_only") else {})}
    def progress(self,learner,family="F08"):
        def run(s):
            self._guard_cumulative(s)
            return self._view(s,family,review_only=getattr(self,"review_only",False))
        return self._run(learner,run)
    def active(self,learner):
        def run(s):
            self._guard_cumulative(s)
            return next(({**self._public(k,a),"recorded":"result" in a} if ALL_INDEX[a["item"]]["stage"]=="E" else self._public(k,a) for k,a in s["attempts"].items() if "result" not in a or (ALL_INDEX[a["item"]]["stage"]=="E" and not a.get("reviewed"))),None)
        return self._run(learner,run)
    def start(self,learner,family="F08",exam=False):
        def run(s):
            self._guard_cumulative(s)
            records=s["attempts"]
            for key,a in records.items():
                if "result" not in a or (ALL_INDEX[a["item"]]["stage"]=="E" and not a.get("reviewed")):
                    if a.get("tutor") or a.get("coverage_only") or family_of(a["item"])!=family or (ALL_INDEX[a["item"]]["stage"]=="E")!=exam:
                        raise ValueError("complete active attempt")
                    return {**self._public(key,a),"recorded":"result" in a} if exam else self._public(key,a)
            view=self._view(s,family,review_only=getattr(self,"review_only",False))
            if len(records)>=100 or (view["status"]!="COMPLETE" if exam else view["status"]!="IN_PROGRESS"):
                raise ValueError("route locked, complete, exhausted or attempt limit")
            used={a["item"] for a in records.values() if ALL_INDEX[a["item"]]["stage"] not in ("A","B")}
            if exam:
                used |= self._cumulative_used(s)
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
    def coverage_start(self,learner,family,skill=None):
        if skill is not None and (not isinstance(skill,str) or not skill or len(skill)>128):
            raise ValueError("unknown subskill")
        def run(s):
            self._guard_cumulative(s)
            if family not in POOLS or self._view(s,family,review_only=getattr(self,"review_only",False))["status"]!="COMPLETE":
                raise ValueError("complete primary route first")
            records=s["attempts"]
            for key,a in records.items():
                if "result" not in a or (ALL_INDEX[a["item"]]["stage"]=="E" and not a.get("reviewed")):
                    if a.get("coverage_only") and family_of(a["item"])==family and (skill is None or SUBSKILLS.get(a["item"])==skill):
                        return self._public(key,a)
                    raise ValueError("complete active attempt")
            if len(records)>=100:raise ValueError("attempt limit")
            coverage=self._coverage(s,family)
            used={a["item"] for a in records.values()}
            i=next((i for i in POOLS[family] if i["id"] in SUBSKILLS and i["id"] not in used and SUBSKILLS[i["id"]] in coverage["not_observed"] and (skill is None or SUBSKILLS[i["id"]]==skill)),None)
            if i is None:raise ValueError("no unseen coverage item")
            key=uuid4().hex
            order=list(range(3));secrets.SystemRandom().shuffle(order)
            records[key]={"item":i["id"],"order":order,"coverage_only":True}
            return self._public(key,records[key])
        return self._run(learner,run)

    def start_tutor(self,learner,family,stage):
        """Only A/B stimuli; never credit route stages or autonomous evidence."""
        if family not in POOLS or stage not in ("A","B"):
            raise ValueError("unknown tutor activity")
        def run(s):
            self._guard_cumulative(s)
            # A/B are formative only, including when the persistent route is locked.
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
            self._guard_cumulative(s)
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
                if a.get("coverage_only"):
                    r["coverage_evidence"]=r["eligible_evidence"]
                    r["eligible_evidence"]=False
                    r["coverage_only"]=True
                a.update(submission=submission,result=r)
                if exam:
                    return {"status":"RECORDED"}
                r["progress"]=self._view(s,family,review_only=getattr(self,"review_only",False))
                if a.get("tutor"):
                    r["tutor"]=True
            return dict(r)
        return self._run(learner,run)

    def finish_exam(self,learner,key):
        def run(s):
            self._guard_cumulative(s)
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
            self._guard_cumulative(s)
            used={a["item"] for a in s["attempts"].values()} | self._cumulative_used(s)
            return {"available":sum(i["stage"]=="E" and i["id"] not in used for i in POOLS[family])}
        return self._run(learner,run)


    @staticmethod
    def _cumulative_active(s):
        return next((k for k,e in s.get("cumulative_exams",{}).items() if "review" not in e),None)

    @classmethod
    def _guard_cumulative(cls,s):
        if cls._cumulative_active(s):
            raise ValueError("active cumulative exam boundary")

    @staticmethod
    def _cumulative_used(s):
        # Reserve every selected item at start, including not-yet-displayed
        # items. Never recycle a skipped or unfinished item.
        return {a["item"] for e in s.get("cumulative_exams",{}).values() for a in e["questions"]}

    @classmethod
    def _cumulative_availability(cls,s,*,review_only=False):
        used={a["item"] for a in s["attempts"].values()} | cls._cumulative_used(s)
        counts={f:sum(i["stage"]=="E" and i["id"] not in used for i in pool) for f,pool in POOLS.items()}
        complete=all(cls._view(s,f)["status"]=="COMPLETE" and mastery(s,f)=="MASTERED" for f in POOLS)
        pending=any("result" not in a or (ALL_INDEX[a["item"]]["stage"]=="E" and not a.get("reviewed")) for a in s["attempts"].values())
        return {"remaining_by_family":counts,"balanced_remaining":min(counts.values()),
                "route_ready":review_only or complete,"individual_pending":pending}

    @classmethod
    def _cumulative_view(cls,s,key):
        exam=s["cumulative_exams"][key]
        if "review" in exam:
            return {"exam_id":key,"status":"FINISHED","review":exam["review"]}
        questions=exam["questions"]
        n=sum("submission" in a for a in questions)
        current=next((a for a in questions if "submission" not in a),None)
        return {"exam_id":key,"status":"ACTIVE" if current else "READY_TO_FINISH",
                "recorded":n,"maximum":len(questions),
                "question":cls._public(current["key"],current) if current else None}

    def cumulative_active(self,learner):
        def run(s):
            key=self._cumulative_active(s)
            return self._cumulative_view(s,key) if key else None
        return self._run(learner,run)

    def cumulative_status(self,learner):
        def run(s):
            key=self._cumulative_active(s)
            if key:return self._cumulative_view(s,key)
            exams=s.get("cumulative_exams",{})
            last=next(reversed(exams),None)
            return {"status":"AVAILABLE",**self._cumulative_availability(s,review_only=getattr(self,"review_only",False)),
                    "last_review":self._cumulative_view(s,last)["review"] if last else None}
        return self._run(learner,run)

    def cumulative_start(self,learner):
        def run(s):
            key=self._cumulative_active(s)
            if key:return self._cumulative_view(s,key)
            available=self._cumulative_availability(s,review_only=getattr(self,"review_only",False))
            if not available["route_ready"] or available["individual_pending"] or not available["balanced_remaining"]:
                raise ValueError("route incomplete, individual attempt pending or balanced bank exhausted")
            used={a["item"] for a in s["attempts"].values()} | self._cumulative_used(s)
            rng=secrets.SystemRandom()
            questions=[]
            for f,pool in POOLS.items():
                i=rng.choice([i for i in pool if i["stage"]=="E" and i["id"] not in used])
                order=list(range(3));rng.shuffle(order)
                questions.append({"key":uuid4().hex,"item":i["id"],"order":order})
            rng.shuffle(questions)
            key=uuid4().hex
            s.setdefault("cumulative_exams",{})[key]={"questions":questions}
            return self._cumulative_view(s,key)
        return self._run(learner,run)

    @staticmethod
    def _cumulative_submission(item,answer):
        # Validate only transport and shape; no mathematical oracle before
        # finalization (including malformed expressions). No correctness signal.
        if isinstance(answer,dict) and set(answer)=={"skip"} and answer["skip"] is True:
            return {"skip":True}
        if not isinstance(answer,dict):
            raise ValueError("answer object")
        family=family_of(item)
        keys={"exclusions","reason"}
        if family!="F08":keys|={"numerator","denominator"}
        if family=="F10":keys.add("lcd")
        if set(answer)!=keys:raise ValueError("answer fields")
        reason=answer["reason"];ex=answer["exclusions"]
        if type(reason) is not int or not 0<=reason<3:
            raise ValueError("reason")
        if not isinstance(ex,list) or len(ex)>16 or not all(isinstance(v,str) and len(v)<=256 for v in ex):
            raise ValueError("exclusions")
        if family in ("F12","F13") and ex:
            raise ValueError("radical exclusions")
        if family=="F12" and answer["denominator"]!="1":
            raise ValueError("single expression required")
        for k in keys-{"reason","exclusions"}:
            if not isinstance(answer[k],str) or len(answer[k])>256:
                raise ValueError("bounded text")
        return dict(answer)

    def cumulative_submit(self,learner,exam_id,attempt_id,answer):
        def run(s):
            active=self._cumulative_active(s)
            if not active or active!=exam_id:
                raise ValueError("active cumulative exam required")
            questions=s["cumulative_exams"][exam_id]["questions"]
            a=next((a for a in questions if a["key"]==attempt_id),None)
            if a is None:raise ValueError("unknown question")
            submission=self._cumulative_submission(a["item"],answer)
            if "submission" in a:
                if a["submission"]!=submission:raise ValueError("conflicting replay")
                return self._cumulative_view(s,exam_id)
            if a is not next(q for q in questions if "submission" not in q):
                raise ValueError("question order")
            a["submission"]=submission
            return self._cumulative_view(s,exam_id)
        return self._run(learner,run)

    def cumulative_finish(self,learner,exam_id):
        def run(s):
            exam=s.get("cumulative_exams",{})[exam_id]
            active=self._cumulative_active(s)
            if active not in (None,exam_id):
                raise ValueError("active exam boundary")
            if "review" in exam:return self._cumulative_view(s,exam_id)
            if any("submission" not in a for a in exam["questions"]):
                raise ValueError("incomplete cumulative exam")
            reviews=[]
            for a in exam["questions"]:
                item=ALL_INDEX[a["item"]]
                sub=a["submission"]
                if sub.get("skip") is True:
                    outcome="SKIPPED"
                else:
                    result=assess(a["item"],sub["exclusions"],a["order"][sub["reason"]],
                                  sub.get("numerator"),sub.get("denominator"),sub.get("lcd"))
                    outcome=("CORRECT" if result["accepted"] else "INCORRECT") if result["status"]=="ASSESSED" else ("INCONCLUSIVE" if result["status"]=="RETRY" else "INVALID_INPUT")
                reviews.append({"item_id":a["item"],"family":family_of(a["item"]),
                                "expression":item["expression"],"prompt":item["prompt"],"outcome":outcome,
                                "submission":sub,"choices":[item["choices"][i] for i in a["order"]],
                                "correct_reason":a["order"].index(item["correct_reason"]),
                                "expected":item["expected"],"expected_lcd":item.get("expected_lcd"),
                                "feedback":item["feedback"],"eligible_evidence":False})
            score=sum(r["outcome"]=="CORRECT" for r in reviews)
            uncertain=sum(r["outcome"]=="INCONCLUSIVE" for r in reviews)
            exam["review"]={"exam_id":exam_id,"maximum":len(reviews),"score":score,
                            "score_upper_bound":score+uncertain,"inconclusive":uncertain,
                            "reviews":reviews,"eligible_evidence":False}
            return self._cumulative_view(s,exam_id)
        return self._run(learner,run)
