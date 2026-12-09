"""M1 local transactional sessions; trusted learner IDs supplied by caller.
Local pilot only; no mastery grants. Existing formative work stays assisted.
"""
import json
import hashlib
import secrets
import time
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4
from progress_policy import derive_mastery
from mm110_m1_activities import (ITEMS, INDEX, public_item, assess, public_assessment,
    RESERVED, RESERVED_INDEX, reserved_public_item, assess_reserved)

REVISION="bb8efaa1adb12a5181e9dbbc897c02f9ed6ba9e0b12608568fc63219a7c14f53"
MAX_ATTEMPTS=300
MAX_EXAMS=20
SESSION_TTL=7*24*3600
SESSION_LIMIT=1000
FAMILIES=tuple("F%02d"%i for i in range(2,8))
_MANIFEST=json.loads((Path(__file__).resolve().parents[1]/"docs"/"mm110"/"MM110_MANIFEST.json").read_text(encoding="utf-8"))
_RULES={r["objective_id"].upper().split("-")[-1]:r["mastery_rule"] for r in _MANIFEST["routes"] if r["objective_id"]!="mm110-f01"}
_VARIANTS={v["item_id"]:v for a in _MANIFEST["activities"] for v in a["variants"]}

# Diagnostic coverage of the reserved bank; never a new mastery rule.
_RESERVED_SUBSKILL = {
    "m1-f03-reserve-t-4": "Suma con fracciones",
    "m1-f04-reserve-t-5": "Producto de polinomios",
    "m1-f05-reserve-t-5": "Cubo de diferencia",
    "m1-f06-reserve-t-9": "Trinomio no mónico",
    "m1-f07-reserve-t-11": "Divisor lineal",
    "m1-f02-reserve-c1-8": "Hueco removible y dominio original",
    "m1-f02-reserve-t-8": "Restricción del dominio",
    "m1-f02-reserve-c1-7": "Hueco removible y dominio original",
    "m1-f02-reserve-t-7": "Hueco removible y dominio original",
    "m1-f02-reserve-c1-1": "Grado tras reducción",
    "m1-f02-reserve-c1-2": "Polinomio cero",
    "m1-f02-reserve-c2-1": "Coeficiente tras expansión",
    "m1-f02-reserve-c2-2": "Coeficiente ausente",
    "m1-f02-reserve-t-1": "Grado tras reducción",
    "m1-f02-reserve-t-2": "Grado tras reducción",
    "m1-f02-reserve-c1-3": "Restricción del dominio",
    "m1-f02-reserve-t-3": "Coeficientes racionales",
    "m1-f03-reserve-c1-1": "Suma y cancelación",
    "m1-f03-reserve-c1-2": "Suma con fracciones",
    "m1-f03-reserve-c2-1": "Resta con signos",
    "m1-f03-reserve-c2-2": "Término ausente",
    "m1-f03-reserve-t-1": "Resta con signos",
    "m1-f03-reserve-t-2": "Suma y cancelación",
    "m1-f04-reserve-c1-1": "Distribución de monomio",
    "m1-f04-reserve-c1-2": "Coeficientes racionales",
    "m1-f04-reserve-c2-1": "Producto de binomios",
    "m1-f04-reserve-c2-2": "Producto de polinomios",
    "m1-f04-reserve-t-1": "Área y productos cruzados",
    "m1-f04-reserve-t-2": "Restricciones de dimensiones",
    "m1-f05-reserve-c1-1": "Cuadrado de binomio",
    "m1-f05-reserve-c1-2": "Producto de conjugados",
    "m1-f05-reserve-c2-1": "Cubo de suma",
    "m1-f05-reserve-c2-2": "Cubo de diferencia",
    "m1-f05-reserve-t-1": "Diferencia de áreas",
    "m1-f05-reserve-t-2": "Diferencia de áreas",
    "m1-f05-reserve-c1-3": "Corrección de identidad falsa",
    "m1-f06-reserve-c1-1": "Factor común algebraico",
    "m1-f06-reserve-c1-2": "Diferencia de cuadrados",
    "m1-f06-reserve-c2-1": "Trinomio no mónico",
    "m1-f06-reserve-c2-2": "Agrupación",
    "m1-f06-reserve-t-1": "Trinomio mónico",
    "m1-f06-reserve-t-2": "Factor común algebraico",
    "m1-f06-reserve-c1-3": "Máximo factor numérico",
    "m1-f06-reserve-t-3": "Máximo factor numérico",
    "m1-f06-reserve-c2-3": "Trinomio cuadrado perfecto",
    "m1-f06-reserve-c1-4": "Suma de cubos",
    "m1-f06-reserve-c1-5": "Diferencia de cubos",
    "m1-f07-reserve-c1-1": "Teorema del residuo",
    "m1-f07-reserve-c1-2": "Divisor lineal",
    "m1-f07-reserve-c2-1": "División de grado superior",
    "m1-f07-reserve-c2-2": "Dividendo de menor grado",
    "m1-f07-reserve-t-1": "Identidad de división",
    "m1-f07-reserve-t-2": "Grado del residuo",
    "m1-f07-reserve-c1-3": "Coeficiente ausente en sintética",
    "m1-f07-reserve-t-3": "Teorema del factor",
    "m1-f02-reserve-c2-3": "Coeficiente tras expansión",
    "m1-f03-reserve-c1-3": "Suma con fracciones",
    "m1-f03-reserve-c2-3": "Término ausente",
    "m1-f03-reserve-t-3": "Suma y cancelación",
    "m1-f04-reserve-c1-3": "Coeficientes racionales",
    "m1-f04-reserve-c2-3": "Producto de polinomios",
    "m1-f04-reserve-t-3": "Restricciones de dimensiones",
    "m1-f05-reserve-c2-3": "Cubo de diferencia",
    "m1-f05-reserve-t-3": "Diferencia de áreas",
    "m1-f07-reserve-c2-3": "División de grado superior",
    "m1-f02-reserve-c1-4": "Polinomio cero",
    "m1-f02-reserve-c2-4": "Coeficiente ausente",
    "m1-f02-reserve-c1-5": "Restricción del dominio",
    "m1-f02-reserve-t-4": "Coeficientes racionales",
    "m1-f04-reserve-c1-4": "Distribución de monomio",
    "m1-f04-reserve-c2-4": "Producto de binomios",
    "m1-f04-reserve-t-4": "Área y productos cruzados",
    "m1-f05-reserve-c1-4": "Cuadrado de binomio",
    "m1-f05-reserve-c1-5": "Producto de conjugados",
    "m1-f05-reserve-c2-4": "Cubo de suma",
    "m1-f05-reserve-c1-6": "Corrección de identidad falsa",
    "m1-f06-reserve-c1-6": "Diferencia de cuadrados",
    "m1-f06-reserve-c2-4": "Trinomio no mónico",
    "m1-f06-reserve-c2-5": "Agrupación",
    "m1-f06-reserve-t-4": "Trinomio mónico",
    "m1-f06-reserve-c2-6": "Trinomio cuadrado perfecto",
    "m1-f06-reserve-c1-7": "Suma de cubos",
    "m1-f06-reserve-c1-8": "Diferencia de cubos",
    "m1-f07-reserve-c1-4": "Teorema del residuo",
    "m1-f07-reserve-c1-5": "Divisor lineal",
    "m1-f07-reserve-c2-4": "Dividendo de menor grado",
    "m1-f07-reserve-t-4": "Identidad de división",
    "m1-f07-reserve-t-5": "Grado del residuo",
    "m1-f07-reserve-c1-6": "Coeficiente ausente en sintética",
    "m1-f07-reserve-t-6": "Teorema del factor",
    "m1-f02-reserve-t-5": "Restricción del dominio",
    "m1-f02-reserve-c1-6": "Coeficientes racionales",
    "m1-f05-reserve-t-4": "Corrección de identidad falsa",
    "m1-f06-reserve-t-5": "Trinomio cuadrado perfecto",
    "m1-f06-reserve-t-6": "Suma de cubos",
    "m1-f06-reserve-t-7": "Diferencia de cubos",
    "m1-f07-reserve-t-7": "Teorema del residuo",
    "m1-f07-reserve-t-8": "Coeficiente ausente en sintética",
    "m1-f07-reserve-t-9": "Divisor lineal",
    "m1-f06-reserve-c1-9": "Máximo factor numérico",
    "m1-f06-reserve-c1-10": "Máximo factor numérico",
    "m1-f06-reserve-t-8": "Máximo factor numérico",
    "m1-f07-reserve-c1-7": "Teorema del factor",
    "m1-f07-reserve-c1-8": "Teorema del factor",
    "m1-f07-reserve-t-10": "Teorema del factor",
    "m1-f02-reserve-t-6": "Restricción del dominio",
    "m1-f05-reserve-c1-7": "Corrección de identidad falsa",
}

def active_reserved(family):
    """Keep historical IDs resolvable, but never issue retired stimuli anew."""
    return [i for i in RESERVED if i['family']==family and not i.get('retired_from_new_attempts',False)]


def reserved_result(attempt,result):
    """Expose diagnostic and mastery eligibility separately, including old replays."""
    out=dict(result)
    if attempt.get("coverage_only") is True:
        # Older records stored the raw oracle eligibility. Preserve their
        # historical diagnostic observation without rewriting persisted evidence.
        out["coverage_evidence"]=out.get("coverage_evidence",out.get("eligible_evidence",False)) is True
        out["eligible_evidence"]=False
        out["coverage_only"]=True
    return out

def reserved_subskill_coverage(records,family):
    required={_RESERVED_SUBSKILL[i["id"]] for i in active_reserved(family)}
    observed=set()
    review=set()
    for a in records.values():
        item=RESERVED_INDEX.get(a["item"])
        if not item or item["family"]!=family:
            continue
        r=reserved_result(a,a.get("result",{}))
        if (r.get("accepted") is False and r.get("assisted") is False
                and r.get("status")=="ASSESSED" and r.get("oracle_status") in ("VERIFIED","REJECTED")):
            review.add(_RESERVED_SUBSKILL[item["id"]])
        if ((r.get("coverage_evidence") is True if a.get("coverage_only") is True else r.get("eligible_evidence") is True) and r.get("accepted") is True
                and r.get("oracle_status")=="VERIFIED" and r.get("assisted") is False):
            observed.add(_RESERVED_SUBSKILL[item["id"]])
    return {"required":sorted(required),"observed":sorted(observed),"not_observed":sorted(required-observed),
            "scope":"RESERVED_BANK_ONLY","review_after_attempt":sorted(review-observed)}

def reserved_mastery(records,family):
    """Local estimate, not an academic certificate or cross-module access grant."""
    evidence=[]
    for attempt_id,a in records.items():
        if a.get("coverage_only") is True:
            continue
        i=RESERVED_INDEX.get(a["item"])
        if not i or i["family"]!=family:
            continue
        r=a.get("result",{})
        if not (r.get("eligible_evidence") is True and r.get("accepted") is True
                and r.get("oracle_status")=="VERIFIED" and r.get("assisted") is False):
            continue
        v=_VARIANTS[a["item"]]
        evidence.append({"evidence_id":attempt_id,"variant_family":v["family"],"role":v["role"],
                         "oracle_result":"VERIFIED","assisted":False,"idempotency_key":attempt_id})
    return derive_mastery({"mastery_evidence":evidence,"access_grants":[],"review_events":[]},_RULES[family])


class Store:
    def __init__(self,path):
        self.path=str(Path(path).resolve())
        with closing(self.connect()) as db:
            db.execute("CREATE TABLE IF NOT EXISTS m1_sessions (learner TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS m1_tokens (digest TEXT PRIMARY KEY, learner TEXT NOT NULL UNIQUE, expires INTEGER NOT NULL)")
    def connect(self):
        return sqlite3.connect(self.path,timeout=10,isolation_level=None)
    def _run(self,learner,fn):
        if not isinstance(learner,str) or not learner or len(learner)>128:
            raise ValueError("invalid learner")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                row=db.execute("SELECT payload FROM m1_sessions WHERE learner=?",(learner,)).fetchone()
                state=json.loads(row[0]) if row else {"revision":REVISION,"attempts":{},"exams":{}}
                if state["revision"]!=REVISION:
                    raise ValueError("curriculum mismatch")
                result=fn(state)
                db.execute("INSERT INTO m1_sessions VALUES (?,?) ON CONFLICT(learner) DO UPDATE SET payload=excluded.payload",
                           (learner,json.dumps(state,ensure_ascii=False)))
                db.commit()
                return result
            except BaseException:
                db.rollback()
                raise
    @staticmethod
    def _active(s):
        return next((k for k,v in s["exams"].items() if "review" not in v),None)
    @staticmethod
    def _new(s,item,exam=None):
        if len(s["attempts"])>=MAX_ATTEMPTS:
            raise ValueError("attempt limit")
        key=uuid4().hex
        s["attempts"][key]={"item":item,"exam":exam}
        if exam is not None:
            order=list(range(len(INDEX[item]["choices"])))
            secrets.SystemRandom().shuffle(order)
            s["attempts"][key]["choice_order"]=order
        return key
    @staticmethod
    def _exam_item(a):
        item=public_item(a["item"])
        order=a.get("choice_order",list(range(len(item["choices"]))))
        item["choices"]=[item["choices"][i] for i in order]
        return item
    @staticmethod
    def _exam_view(s,key):
        e=s["exams"][key]
        return {"exam_id":key,"maximum":len(e["attempts"]),"items":[
            {"attempt_id":a,**Store._exam_item(s["attempts"][a]),
             "recorded":"result" in s["attempts"][a]} for a in e["attempts"]]}
    def start(self,learner,item):
        def run(s):
            if self._active(s) or self._reserve_open(s) or INDEX[item]["stage"]=="E":
                raise ValueError("unavailable")
            key=self._new(s,item)
            return {"attempt_id":key,**public_item(item)}
        return self._run(learner,run)
    def submit(self,learner,attempt,answer,reason_choice):
        # Bound input even for duplicate replay; null is valid for degree.
        if type(reason_choice) is not int or not 0<=reason_choice<3:
            raise ValueError("reason")
        if not (answer is None or type(answer) is int and 0<=answer<=16 or
                isinstance(answer,str) and len(answer)<=256 or
                isinstance(answer,list) and len(answer)==2 and
                all(isinstance(x,str) and len(x)<=256 for x in answer)):
            raise ValueError("answer format")
        def run(s):
            a=s["attempts"][attempt]
            if self._reserve_open(s) or self._active(s)!=a["exam"]:
                raise ValueError("active exam boundary")
            submission=[answer,reason_choice]
            if "result" in a:
                if a["submission"]!=submission:
                    raise ValueError("conflicting replay")
                return public_assessment(a["result"])
            if a.get("guided") and a["item"] not in self._guided_view(s,INDEX[a["item"]]["family"])["pending"]:
                raise ValueError("guided prerequisite not satisfied")
            canonical_choice=a.get("choice_order",[0,1,2])[reason_choice]
            result=assess(a["item"],answer,canonical_choice,assisted=a["exam"] is None)
            if result["status"] in ("RETRY","INVALID_INPUT"):
                return result
            a.update(result=result,submission=submission)
            return public_assessment(result)
        return self._run(learner,run)
    def start_exam(self,learner):
        def run(s):
            if self._reserve_open(s):
                raise ValueError("complete pending reserved attempt")
            active=self._active(s)
            if active:
                return self._exam_view(s,active)
            if len(s["exams"])>=MAX_EXAMS:
                raise ValueError("exam limit")
            # Never reuse a previously exposed exam item for the same learner.
            pool=[i for i in ITEMS if i["stage"]=="E"]
            used={a["item"] for a in s["attempts"].values() if a["exam"] is not None}
            selected=[]
            for family in FAMILIES:
                item=next((i["id"] for i in pool if i["family"]==family and i["id"] not in used),None)
                if item is None:
                    raise ValueError("fresh exam bank exhausted")
                selected.append(item)
            key=uuid4().hex
            s["exams"][key]={"attempts":[self._new(s,i,key) for i in selected]}
            return self._exam_view(s,key)
        return self._run(learner,run)
    def active_exam(self,learner):
        def run(s):
            key=self._active(s)
            return self._exam_view(s,key) if key else None
        return self._run(learner,run)
    def finish_exam(self,learner,exam):
        def run(s):
            e=s["exams"][exam]
            if self._active(s) not in (None,exam):
                raise ValueError("active exam boundary")
            if "review" in e:
                return e["review"]
            records=[s["attempts"][a] for a in e["attempts"]]
            if not all(a.get("result",{}).get("status")=="RECORDED" for a in records):
                raise ValueError("incomplete exam")
            review=[{"item_id":a["item"],**a["result"]["private_assessment"],
                     "expected":INDEX[a["item"]]["expected"],
                     "explanation":INDEX[a["item"]]["explanation"],
                     "correct_reason":a.get("choice_order",[0,1,2]).index(INDEX[a["item"]]["correct_reason"])} for a in records]
            e["review"]={"exam_id":exam,"maximum":len(review),"score":sum(r["accepted"] for r in review),"reviews":review}
            return e["review"]
        return self._run(learner,run)
    def progress(self,learner):
        def run(s):
            if self._active(s):
                raise ValueError("active exam boundary")
            return {"families":{f:{"completed":sorted({a["item"] for a in s["attempts"].values()
                if a["exam"] is None and INDEX[a["item"]]["family"]==f and a.get("result",{}).get("accepted")})}
                for f in FAMILIES},"mastery":"UNASSESSED","eligible_evidence":0}
        return self._run(learner,run)

    def create_token(self):
        token=secrets.token_urlsafe(32)
        digest=hashlib.sha256(token.encode("ascii")).hexdigest()
        now=int(time.time())
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM m1_tokens WHERE expires<=?",(now,))
            if db.execute("SELECT COUNT(*) FROM m1_tokens").fetchone()[0]>=SESSION_LIMIT:
                db.rollback()
                return None
            db.execute("INSERT INTO m1_tokens VALUES (?,?,?)",(digest,uuid4().hex,now+SESSION_TTL))
            db.commit()
        return token

    def rotate_review_token(self,old_token):
        """Abandon only a disposable review identity; never certify or finish its attempts."""
        if not isinstance(old_token,str) or len(old_token)!=43 or not old_token.isascii():return None
        token=secrets.token_urlsafe(32)
        old_digest=hashlib.sha256(old_token.encode("ascii")).hexdigest()
        digest=hashlib.sha256(token.encode("ascii")).hexdigest()
        now=int(time.time())
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("UPDATE m1_tokens SET digest=?, learner=?, expires=? WHERE digest=? AND expires>?",(digest,uuid4().hex,now+SESSION_TTL,old_digest,now))
            if row.rowcount!=1:
                db.rollback()
                return None
            db.commit()
        return token

    def learner_for_token(self,token):
        if not isinstance(token,str) or len(token)!=43 or not token.isascii():
            return None
        digest=hashlib.sha256(token.encode("ascii")).hexdigest()
        with closing(self.connect()) as db:
            row=db.execute("SELECT learner FROM m1_tokens WHERE digest=? AND expires>?",(digest,int(time.time()))).fetchone()
        return row[0] if row else None

    def assess_formative(self,learner,item,answer,reason_choice):
        """Atomic start-and-submit for the existing formative interface."""
        def run(s):
            if self._active(s) or self._reserve_open(s) or INDEX[item]["stage"]=="E":
                raise ValueError("unavailable")
            result=assess(item,answer,reason_choice,True)
            if result["status"]=="ASSESSED":
                key=self._new(s,item)
                s["attempts"][key].update(result=result,submission=[answer,reason_choice])
            return public_assessment(result)
        return self._run(learner,run)

    @staticmethod
    def _guided_view(s,family):
        if family not in FAMILIES or Store._active(s):
            raise ValueError("guided route unavailable")
        pool=[i for i in ITEMS if i["family"]==family and i["stage"]!="E" and not i.get("supplemental")]
        done={a["item"] for a in s["attempts"].values()
              if a.get("guided") and a.get("result",{}).get("accepted")}
        for stage,required in (("A",1),("B",1),("C",2),("T",1)):
            candidates=[i["id"] for i in pool if i["stage"]==stage]
            completed=[i for i in candidates if i in done]
            if len(completed)<required:
                pending=[i for i in candidates if i not in done]
                return {"family":family,"stage":stage,"completed":sorted(done & {i["id"] for i in pool}),
                        "pending":pending,"required":5,"mastery":"UNASSESSED"}
        return {"family":family,"stage":"COMPLETE","completed":sorted(done & {i["id"] for i in pool}),
                "pending":[],"required":5,"mastery":"UNASSESSED"}

    def guided_progress(self,learner,family):
        return self._run(learner,lambda s:self._guided_view(s,family))

    def guided_start(self,learner,family,item):
        def run(s):
            if self._reserve_open(s):
                raise ValueError("complete pending reserved attempt")
            view=self._guided_view(s,family)
            if item not in view["pending"]:
                raise ValueError("guided prerequisite not satisfied")
            # Resume an open attempt rather than multiplying attempts on reload.
            key=next((k for k,a in s["attempts"].items()
                      if a.get("guided") and a["item"]==item and "result" not in a),None)
            if key is None:
                key=self._new(s,item)
                s["attempts"][key]["guided"]=True
            return {"attempt_id":key,**public_item(item)}
        return self._run(learner,run)

    @staticmethod
    def _reserve_open(s):
        return next((k for k,a in s.get("reserved_attempts",{}).items()
                     if "result" not in a),None)

    @staticmethod
    def _coverage_candidates(records,family):
        missing=set(reserved_subskill_coverage(records,family)["not_observed"])
        used={a["item"] for a in records.values()}
        return [i for i in active_reserved(family) if i["id"] not in used
                and _RESERVED_SUBSKILL[i["id"]] in missing]

    @staticmethod
    def _reserve_view(s,family):
        if family not in FAMILIES:
            raise ValueError("unknown family")
        records=s.get("reserved_attempts",{})
        pool=active_reserved(family)
        used={a["item"] for a in records.values()}
        credited={RESERVED_INDEX[a["item"]]["slot"] for a in records.values()
                  if a["item"] in RESERVED_INDEX and RESERVED_INDEX[a["item"]]["family"]==family
                  and a.get("coverage_only") is not True
                  and a.get("result",{}).get("eligible_evidence") is True}
        mastery=reserved_mastery(records,family)
        open_key=Store._reserve_open(s)
        coverage=reserved_subskill_coverage(records,family)
        candidates=Store._coverage_candidates(records,family)
        available_labels={_RESERVED_SUBSKILL[i["id"]] for i in candidates}
        coverage.update({"available":len(candidates),
                         "exhausted":sorted(set(coverage["not_observed"])-available_labels)})
        for slot in ("C1","C2","T"):
            if slot not in credited:
                available=sum(i["slot"]==slot and i["id"] not in used for i in pool)
                return {"family":family,"slot":slot,"credited_slots":sorted(credited),
                        "available":available,"pending":bool(open_key),
                        "status":"IN_PROGRESS" if open_key or available else "EXHAUSTED",
                        "mastery":mastery, **({"subskill_coverage":{**coverage,"status":"ROUTE_PENDING"}}
                            if not open_key else {})}
        coverage["status"]="AVAILABLE" if candidates else "EXHAUSTED" if coverage["not_observed"] else "COMPLETE"
        return {"family":family,"slot":None,"credited_slots":sorted(credited),
                "available":0,"pending":bool(open_key),"status":"EVIDENCE_COLLECTED","mastery":mastery,
                "subskill_coverage":coverage}

    @staticmethod
    def _reserve_public(key,a):
        data=reserved_public_item(a["item"])
        data["choices"]=[data["choices"][i] for i in a["choice_order"]]
        return {"attempt_id":key,**data,**({"coverage_only":True} if a.get("coverage_only") is True else {})}

    def reserved_progress(self,learner,family):
        def run(s):
            if self._active(s):
                raise ValueError("active exam boundary")
            return self._reserve_view(s,family)
        return self._run(learner,run)

    def reserved_start(self,learner,family):
        def run(s):
            if self._active(s):
                raise ValueError("active exam boundary")
            if self._guided_view(s,family)["stage"]!="COMPLETE":
                raise ValueError("guided route prerequisite not satisfied")
            records=s.setdefault("reserved_attempts",{})
            key=self._reserve_open(s)
            if key:
                if records[key].get("coverage_only") is True or RESERVED_INDEX[records[key]["item"]]["family"]!=family:
                    raise ValueError("complete pending reserved attempt")
                return self._reserve_public(key,records[key])
            view=self._reserve_view(s,family)
            if view["status"]!="IN_PROGRESS":
                raise ValueError("reserved slot complete or exhausted")
            used={a["item"] for a in records.values()}
            item=next(i for i in active_reserved(family) if i["slot"]==view["slot"] and i["id"] not in used)
            key=uuid4().hex
            order=list(range(3))
            secrets.SystemRandom().shuffle(order)
            records[key]={"item":item["id"],"choice_order":order}
            return self._reserve_public(key,records[key])
        return self._run(learner,run)

    def coverage_start(self,learner,family,skill=None):
        """Optional post-C1/C2/T diagnostic, optionally directed to one skill."""
        if skill is not None and (not isinstance(skill,str) or not skill or len(skill)>128):
            raise ValueError("unknown subskill")
        def run(s):
            if self._active(s):
                raise ValueError("active exam boundary")
            if self._guided_view(s,family)["stage"]!="COMPLETE":
                raise ValueError("guided route prerequisite not satisfied")
            records=s.setdefault("reserved_attempts",{})
            key=self._reserve_open(s)
            if key:
                a=records[key]
                if a.get("coverage_only") is not True or RESERVED_INDEX[a["item"]]["family"]!=family or (skill is not None and _RESERVED_SUBSKILL[a["item"]]!=skill):
                    raise ValueError("complete pending reserved attempt")
                return self._reserve_public(key,a)
            view=self._reserve_view(s,family)
            if view["status"]!="EVIDENCE_COLLECTED":
                raise ValueError("complete autonomous sequence first")
            candidates=[i for i in self._coverage_candidates(records,family) if skill is None or _RESERVED_SUBSKILL[i["id"]]==skill]
            if not candidates:
                raise ValueError("no unseen subskill variants")
            item=candidates[0]
            key=uuid4().hex
            order=list(range(3))
            secrets.SystemRandom().shuffle(order)
            records[key]={"item":item["id"],"choice_order":order,"coverage_only":True}
            return self._reserve_public(key,records[key])
        return self._run(learner,run)

    def reserved_submit(self,learner,attempt,answer,reason_choice):
        if type(reason_choice) is not int or not 0<=reason_choice<3:
            raise ValueError("reason")
        if not (answer is None or type(answer) is int and 0<=answer<=16 or
                isinstance(answer,str) and len(answer)<=256 or
                isinstance(answer,list) and len(answer)==2 and
                all(isinstance(x,str) and len(x)<=256 for x in answer)):
            raise ValueError("answer format")
        def run(s):
            if self._active(s):
                raise ValueError("active exam boundary")
            a=s.get("reserved_attempts",{})[attempt]
            open_attempt=self._reserve_open(s)
            if open_attempt is not None and open_attempt!=attempt:
                raise ValueError("active reserved boundary")
            submission=[answer,reason_choice]
            if "result" in a:
                if a["submission"]!=submission:
                    raise ValueError("conflicting replay")
                return reserved_result(a,a["result"])
            if self._reserve_open(s)!=attempt:
                raise ValueError("inactive reserved attempt")
            result=assess_reserved(a["item"],answer,a["choice_order"][reason_choice])
            if result["status"] in ("RETRY","INVALID_INPUT"):
                return result
            # A failed attempt consumes its variant. No second opportunity after feedback.
            result=reserved_result(a,result)
            a.update(result=result,submission=submission)
            result["mastery"]=reserved_mastery(s["reserved_attempts"],RESERVED_INDEX[a["item"]]["family"])
            return dict(result)
        return self._run(learner,run)

    def reserved_active(self,learner):
        def run(s):
            key=self._reserve_open(s)
            return self._reserve_public(key,s["reserved_attempts"][key]) if key else None
        return self._run(learner,run)
