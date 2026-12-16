"""F01 session controller. Server-owned in-memory state; persistence adapter pending."""
from copy import deepcopy
from uuid import uuid4
from datetime import datetime, timezone
from threading import RLock
from functools import wraps
from mm110_f01_activities import INDEX, public_item, hint, assess
from progress_policy import derive_mastery, validate_invariants

GUIDED_STAGES = (
    ("f01-a-sign-positive", "f01-a-fraction-negative"),
    ("f01-b-group", "f01-b-predict"),
    ("f01-route-expand", "f01-route-repair", "f01-tutor-inverse"),
    ("f01-route-transfer",),
)

TRANSFER_POOL = ("f01-route-transfer", "f01-transfer-perimeter",
                 "f01-transfer-discount", "f01-transfer-balance")

TRANSFER_RESERVE = ("f01-transfer-reserve-fuel", "f01-transfer-reserve-temperature",
                    "f01-transfer-reserve-scale", "f01-transfer-reserve-sharing",
                    "f01-transfer-reserve-bundles", "f01-transfer-reserve-net")
ALL_TRANSFER = TRANSFER_POOL + TRANSFER_RESERVE
C_POOLS = {
    "f01-route-expand": ("f01-route-expand","f01-c-expand-negative","f01-c-expand-rational","f01-c-expand-trinomial"),
    "f01-route-repair": ("f01-route-repair","f01-c-repair-sign","f01-c-repair-rational","f01-c-repair-nested"),
    "f01-tutor-inverse": ("f01-tutor-inverse","f01-c-inverse-negative","f01-c-inverse-rational","f01-c-inverse-combine"),
}
ALL_C = {i for pool in C_POOLS.values() for i in pool}
FOUNDATION_POOLS = {
    "f01-a-sign-positive": ("f01-a-sign-positive","f01-a-sign-recovery"),
    "f01-a-fraction-negative": ("f01-a-fraction-negative","f01-a-fraction-recovery"),
    "f01-b-group": ("f01-b-group","f01-b-group-recovery"),
    "f01-b-predict": ("f01-b-predict","f01-b-predict-recovery"),
}
ALL_FOUNDATION = {i for pool in FOUNDATION_POOLS.values() for i in pool}

RULE = {"distinct_variant_families":2,"requires_transfer":True,"unassisted_required":True}

def utc_now():
    return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')

def locked(method):
    @wraps(method)
    def wrapped(self,*args,**kwargs):
        with self._lock:
            return method(self,*args,**kwargs)
    return wrapped

class Session:
    def __init__(self, user_id):
        self._lock = RLock()
        self._state = {"user_id":user_id,"institution_id":"unah","course_version":"f01-r3",
                       "node_id":"mm110-f01","mastery_rule":dict(RULE),"access_grants":[],
                       "mastery_evidence":[],"review_events":[],"mastery_estimate":"UNASSESSED",
                       "updated_at":utc_now()}
        self._attempts = {}

    @locked
    def snapshot(self):
        return deepcopy(self._state)

    @locked
    def diagnostic_coverage(self):
        """First-exposure observations of non-exam bank families, not mastery.

        Foundation responses are intentionally outside mastery evidence.
        Count them here only when independently correct and unassisted.
        Never disclose exam items, answers, or results through this projection.
        """
        pool={key:item.family for key,item in INDEX.items()
              if item.mode!="exam_preparation"}
        required=set(pool.values())
        observed=set()
        review=set()
        exposed=set()
        for attempt in self._attempts.values():
            item_id=attempt["item"]
            if item_id not in pool:
                continue
            if attempt.get("closed") or attempt.get("assisted"):
                exposed.add(item_id)
            result=attempt.get("assessment",{})
            if (attempt.get("closed") is True and attempt.get("assisted") is False
                    and result.get("assisted") is False and result.get("previously_exposed") is False
                    and result.get("accepted") is False and result.get("oracle_status") in ("VERIFIED","REJECTED")
                    and result.get("oracle_reason")!="INVALID_FORMAT_OR_DOMAIN"):
                review.add(pool[item_id])
            if (attempt.get("closed") is True and attempt.get("assisted") is False
                    and result.get("assisted") is False
                    and result.get("accepted") is True
                    and result.get("oracle_status")=="VERIFIED"
                    and result.get("previously_exposed") is False):
                observed.add(pool[item_id])
        unseen={family for key,family in pool.items() if key not in exposed}
        return {"scope":"NON_EXAM_BANK_FIRST_EXPOSURE",
                "required":sorted(required),"observed":sorted(observed),
                "not_observed":sorted(required-observed),"review_after_attempt":sorted(review-observed),
                "exhausted":sorted(required-observed-unseen)}

    @locked
    def foundation_recovery_options(self):
        """Public identifiers of non-exam A/B items; never reveal answer keys."""
        exposed={a["item"] for a in self._attempts.values() if a.get("closed") or a.get("assisted")}
        return {INDEX[slot].family:next((i for i in pool if i not in exposed),None)
                for slot,pool in FOUNDATION_POOLS.items()}

    @locked
    def guided_progress(self):
        completed = {a["item"] for a in self._attempts.values()
                     if a.get("guided") and a.get("closed")
                     and a.get("assessment", {}).get("accepted")
                     and not a.get("assisted")}
        # Preserve existing A/B completion policy and historical access. Fresh
        # recovery is preferred, but a repeated formative answer is never
        # promoted to first-exposure diagnostic or mastery evidence.
        foundation_completed=completed & ALL_FOUNDATION
        completed.difference_update(ALL_FOUNDATION)
        completed.update(slot for slot,pool in FOUNDATION_POOLS.items()
                         if foundation_completed.intersection(pool))
        # Canonical C slots represent distinct families, not the number of variants.
        completed.difference_update(ALL_C)
        for slot, pool in C_POOLS.items():
            if any(a.get("guided") and a.get("closed") and a["item"] in pool
                   and a.get("assessment", {}).get("eligible_evidence")
                   for a in self._attempts.values()):
                completed.add(slot)
        # Transfer completion requires a genuinely eligible first resolution.
        completed.difference_update(ALL_TRANSFER)
        if any(a.get("guided") and a.get("closed") and a["item"] in ALL_TRANSFER
               and a.get("assessment", {}).get("eligible_evidence")
               and a.get("assessment", {}).get("previously_exposed") is False
               for a in self._attempts.values()):
            completed.add("f01-route-transfer")
        for stage, ids in enumerate(GUIDED_STAGES):
            pending = [i for i in ids if i not in completed]
            if pending:
                if stage in (0,1):
                    exposed={a["item"] for a in self._attempts.values()
                             if a.get("closed") or a.get("assisted")}
                    choices=[];recovery=[];exhausted=[]
                    for slot in pending:
                        fresh=next((i for i in FOUNDATION_POOLS[slot] if i not in exposed),None)
                        choices.append(fresh or slot)
                        if fresh and fresh!=slot:recovery.append(INDEX[slot].family)
                        if fresh is None:exhausted.append(INDEX[slot].family)
                    return {"stage":"ABCT"[stage],"pending":choices,"completed":sorted(completed),
                            "foundation_recovery":recovery,"foundation_exhausted":exhausted}
                if stage == 2:
                    exposed = {a["item"] for a in self._attempts.values()
                               if a.get("closed") or a.get("assisted")}
                    choices = []
                    exhausted = []
                    for slot in pending:
                        fresh = next((i for i in C_POOLS[slot] if i not in exposed), None)
                        if fresh:
                            choices.append(fresh)
                        else:
                            exhausted.append(INDEX[slot].family)
                    return {"stage":"C","pending":choices,"completed":sorted(completed),
                            "exhausted_families":exhausted}
                if stage == 3:
                    exposed = {a["item"] for a in self._attempts.values()
                               if a.get("closed") or a.get("assisted")}
                    pending = [i for i in TRANSFER_POOL if i not in exposed][:1]
                    recovery = not pending
                    if recovery:
                        pending = [i for i in TRANSFER_RESERVE if i not in exposed][:1]
                    return {"stage": "T", "pending": pending, "completed": sorted(completed),
                            "transfer_status": "RESERVE" if recovery and pending else "EXHAUSTED" if recovery else "STANDARD"}
                return {"stage": "ABCT"[stage], "pending": pending, "completed": sorted(completed)}
        return {"stage": "COMPLETE", "pending": [], "completed": sorted(completed)}

    @locked
    def start_guided(self,item_id):
        if item_id not in self.guided_progress()["pending"]:
            raise ValueError("Guided prerequisite not satisfied")
        result = self.start(item_id, INDEX[item_id].mode)
        self._attempts[result["attempt_id"]]["guided"] = True
        if item_id in ALL_TRANSFER:
            result["hints_withdrawn"] = True
        return result

    @locked
    def start(self,item_id,mode):
        item = INDEX[item_id]
        if item.mode != mode or item.retired_from_new_attempts:
            raise ValueError("Item unavailable in this mode")
        if any(a.get("exam_set") and not a.get("exam_review") for a in self._attempts.values()) and mode == "exam_preparation":
            raise ValueError("Complete active assessment first")
        key = uuid4().hex
        self._attempts[key] = {"item":item_id,"assisted":False,"closed":False}
        return {"attempt_id":key,**public_item(item_id)}

    @locked
    def request_hint(self,attempt_id,index):
        a = self._attempts[attempt_id]
        if a["closed"]:
            raise ValueError("Attempt closed")
        if a.get("guided") and a["item"] in ALL_TRANSFER:
            raise ValueError("Guided transfer is unaided")
        result = hint(a["item"],index)
        a["assisted"] = True
        return result

    @locked
    def submit(self,attempt_id,answer,reason_choice):
        a = self._attempts[attempt_id]
        if (INDEX[a["item"]].mode == "exam_preparation" and not a.get("exam_set")
                and any(b.get("exam_set") and not b.get("exam_review") for b in self._attempts.values())):
            raise ValueError("Complete active assessment first")
        if a["closed"]:
            if a["submission"] != (answer,reason_choice):
                raise ValueError("Conflicting submission")
            return deepcopy(a["result"])
        item = INDEX[a["item"]]
        # A previous completed attempt or hint on this exact item is exposure,
        # including attempts opened in parallel before feedback was disclosed.
        exposed = any(k != attempt_id and other["item"] == item.item_id
                      and (other.get("closed") or other.get("assisted"))
                      for k, other in self._attempts.items())
        result = assess(item.item_id,answer,reason_choice,a["assisted"])
        if exposed:
            result["eligible_evidence"] = False
        result["previously_exposed"] = exposed
        if result["oracle_status"] == "INCONCLUSIVE":
            return {"status":"RETRY","feedback":"No se pudo comprobar; intenta nuevamente."}
        if item.mode != "exam_preparation" and result["oracle_reason"] == "INVALID_FORMAT_OR_DOMAIN":
            # Correcting syntax must not reveal whether the chosen reasoning was right.
            result.pop("reasoning_correct")
            return {**result, "status":"INVALID_INPUT"}
        if item.mode == "exam_preparation":
            # No correctness or explanation disclosed before exam review.
            public = {"status":"RECORDED"}
        else:
            public = result
            if result["eligible_evidence"]:
                role = "TRANSFER" if item.family == "contextual" else "PRACTICE"
                self._state["updated_at"] = utc_now()
                self._state["mastery_evidence"].append({
                    "evidence_id":attempt_id,"variant_family":item.family,"role":role,
                    "oracle_result":"VERIFIED","assisted":False,"idempotency_key":attempt_id})
                self._state["mastery_estimate"] = derive_mastery(self._state,RULE)
                validate_invariants(self._state,RULE)
        a.update(closed=True,submission=(answer,reason_choice),result=deepcopy(public),assessment=result)
        # Competence estimation and completion rights are separate. Never revoke grants.
        if (self._state["mastery_estimate"] == "MASTERED"
                and self.guided_progress()["stage"] == "COMPLETE"
                and not self._state["access_grants"]):
            self._state["updated_at"] = utc_now()
            self._state["access_grants"].append({"grant_id":"f01-completed",
                "granted_at":self._state["updated_at"],
                "evidence_ids":[e["evidence_id"] for e in self._state["mastery_evidence"]]})
            validate_invariants(self._state,RULE)
        return deepcopy(public)

    @locked
    def start_exam_set(self):
        """Select one least-exposed item per exam family, with stable tie ordering."""
        if any(a.get("exam_set") and not a.get("exam_review") for a in self._attempts.values()):
            raise ValueError("An assessment is already active")
        # Individual attempts remain persisted, but their submissions and reviews
        # are suspended during an aggregate assessment. Abandonment cannot block it.
        families = ("rational-identity","exam-repair","exam-inverse","exam-context","exam-combined")
        ids = []
        for family in families:
            pool = [i for i in INDEX if INDEX[i].mode == "exam_preparation" and INDEX[i].family == family and not INDEX[i].retired_from_new_attempts]
            if not pool:
                raise ValueError("Assessment blueprint mismatch")
            ids.append(min(pool,key=lambda i:sum(a["item"] == i for a in self._attempts.values())))
        group = uuid4().hex
        activities = []
        for item_id in ids:
            key = uuid4().hex
            self._attempts[key] = {"item":item_id,"assisted":False,"closed":False,"exam_set":group}
            activities.append({"attempt_id":key,**public_item(item_id),"recorded":False})
        return {"exam_id":group,"items":activities,"maximum":len(activities)}

    @locked
    def active_exam_set(self):
        """Recover only public questions and submission flags after reload."""
        active = [(key,a) for key,a in self._attempts.items()
                  if a.get("exam_set") and not a.get("exam_review")]
        if not active:
            return None
        group = active[0][1]["exam_set"]
        if len(active) != 5 or any(a["exam_set"] != group for _,a in active):
            raise ValueError("Invalid active assessment")
        return {"exam_id":group,"maximum":len(active),
                "items":[{"attempt_id":key,**public_item(a["item"]),
                          "recorded":a["closed"]} for key,a in active]}

    @locked
    def finish_exam_set(self, exam_id):
        active = self.active_exam_set()
        if active and active["exam_id"] != exam_id:
            raise ValueError("Complete active assessment first")
        members = [(key,a) for key,a in self._attempts.items() if a.get("exam_set") == exam_id]
        if not isinstance(exam_id,str) or not exam_id or len(members) != 5:
            raise ValueError("Unknown assessment")
        if not all(a["closed"] for _,a in members):
            raise ValueError("Complete all assessment items first")
        reviews = []
        for key,a in members:
            reviews.append(self._make_exam_review(a))
        return {"status":"FINISHED","exam_id":exam_id,"score":sum(r["score"] for r in reviews),"maximum":len(reviews),"reviews":reviews}

    @locked
    def finish_exam(self, attempt_id):
        """Close the single-item F01 pilot assessment and release deferred review."""
        a = self._attempts[attempt_id]
        item = INDEX[a["item"]]
        if item.mode != "exam_preparation" or not a["closed"]:
            raise ValueError("Exam submission required")
        if a.get("exam_set") or any(b.get("exam_set") and not b.get("exam_review") for b in self._attempts.values()):
            raise ValueError("Finish the complete assessment")
        return self._make_exam_review(a)

    def _make_exam_review(self,a):
        item = INDEX[a["item"]]
        if "exam_review" not in a:
            assessment = a["assessment"]
            a["exam_review"] = {
                "status": "FINISHED",
                "item_id": item.item_id,
                "answer": a["submission"][0],
                "reason_choice": a["submission"][1],
                "correct": assessment["accepted"],
                "score": int(assessment["accepted"]),
                "maximum": 1,
                "expected": item.expected,
                "correct_reason": item.correct_reason,
                "feedback": assessment["feedback"],
            }
        return deepcopy(a["exam_review"])

    @locked
    def pending_individual_exams(self):
        """Return only own unfinished individual exams, without solutions."""
        if self.active_exam_set():
            return []
        return [{"attempt_id":key,**public_item(a["item"]), "recorded":a["closed"]}
                for key,a in reversed(list(self._attempts.items()))
                if INDEX[a["item"]].mode == "exam_preparation"
                and not a.get("exam_set") and not a.get("exam_review")]

    @locked
    def exam_history(self):
        """Only explicitly finished reviews; never disclose pending answers."""
        if any(a.get("exam_set") and not a.get("exam_review") for a in self._attempts.values()):
            return []
        return [{"attempt_id":key, **deepcopy(a["exam_review"])}
                for key,a in self._attempts.items() if "exam_review" in a][-50:][::-1]
