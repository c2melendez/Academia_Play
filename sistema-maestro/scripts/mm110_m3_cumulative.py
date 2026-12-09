"""Atomic M3 balanced exam; reuse the eight family exposure ledgers."""
import json,secrets
from contextlib import closing
from uuid import uuid4
from mm110_m3_f14 import Store,POOLS,REVISION,ALL_INDEX,assess

class Cumulative:
    table="m3_cumulative"
    pools={f:tuple(i for i in p if not i.get("retired_from_new_attempts")) for f,p in POOLS.items()}
    revision=REVISION
    index=ALL_INDEX
    @staticmethod
    def _pending(store,state):return store._pending(state)
    def _grade(self,i,p,q,r):return assess(i["id"],p,q,r)
    def _stimulus(self,i):return i["expression"]
    def _validate_step(self,f,step):pass
    def __init__(self,stores):
        if set(stores)!=set(self.pools):raise ValueError("family scope")
        self.stores=stores
        self.connection=next(iter(stores.values())).connect
        with closing(self.connection()) as db:
            db.execute(f"CREATE TABLE IF NOT EXISTS {self.table} (learner TEXT PRIMARY KEY,payload TEXT NOT NULL)")
    def _run(self,u,fn):
        if not isinstance(u,str) or not u or len(u)>128:raise ValueError("learner")
        with closing(self.connection()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                row=db.execute(f"SELECT payload FROM {self.table} WHERE learner=?",(u,)).fetchone()
                meta=json.loads(row[0]) if row else {"revision":self.revision,"exams":{}}
                states={}
                for f,store in self.stores.items():
                    row=db.execute(f"SELECT payload FROM {store.table} WHERE learner=?",(u,)).fetchone()
                    states[f]=json.loads(row[0]) if row else {"revision":self.revision,"attempts":{}}
                if meta["revision"]!=self.revision or any(s["revision"]!=self.revision for s in states.values()):raise ValueError("revision mismatch")
                result=fn(meta,states)
                db.execute(f"INSERT INTO {self.table} VALUES (?,?) ON CONFLICT(learner) DO UPDATE SET payload=excluded.payload",(u,json.dumps(meta,ensure_ascii=False)))
                for f,store in self.stores.items():
                    db.execute(f"INSERT INTO {store.table} VALUES (?,?) ON CONFLICT(learner) DO UPDATE SET payload=excluded.payload",(u,json.dumps(states[f],ensure_ascii=False)))
                db.commit();return result
            except BaseException:db.rollback();raise
    @staticmethod
    def _active(meta):
        return next(((k,e) for k,e in meta["exams"].items() if "review" not in e),None)
    def _view(self,key,e,states):
        current=None;recorded=0
        for f,k in e["entries"]:
            a=states[f]["attempts"][k]
            if "submission" in a:recorded+=1
            elif current is None:current={"family":f,**self.stores[f]._public(k,a)}
        return {"exam_id":key,"recorded":recorded,"maximum":len(e["entries"]),"current":current,"ready_to_finish":recorded==len(e["entries"])}
    def active(self,u):
        def run(m,s):
            a=self._active(m)
            return self._view(*a,s) if a else None
        return self._run(u,run)
    def _fresh(self,f,s):
        used={a["item"] for a in s["attempts"].values()}
        return [i for i in self.pools[f] if i["stage"]=="E" and i["id"] not in used]
    def status(self,u):
        def run(m,s):
            a=self._active(m)
            if a:return {"active":self._view(*a,s)}
            ready=all((getattr(self,"review_only",False) or (self.stores[f]._view(v)["status"]=="COMPLETE" and self.stores[f]._view(v)["mastery"]=="MASTERED")) and not self._pending(self.stores[f],v) and len(v["attempts"])<100 for f,v in s.items())
            return {"active":None,"ready":ready,"balanced_remaining":min(len(self._fresh(f,v)) for f,v in s.items()) if ready else 0,"last_review_id":next(reversed(m["exams"]),None)}
        return self._run(u,run)
    def start(self,u):
        def run(m,s):
            active=self._active(m)
            if active:return self._view(*active,s)
            picks=[]
            for f,v in s.items():
                p=self.stores[f]._view(v)
                if (not getattr(self,"review_only",False) and (p["status"]!="COMPLETE" or p["mastery"]!="MASTERED")) or self._pending(self.stores[f],v) or len(v["attempts"])>=100:raise ValueError("route or attempt boundary")
                fresh=self._fresh(f,v)
                if not fresh:raise ValueError("balanced bank exhausted")
                picks.append((f,secrets.SystemRandom().choice(fresh)))
            key=uuid4().hex;entries=[]
            for f,i in picks:
                k=uuid4().hex;order=list(range(3));secrets.SystemRandom().shuffle(order)
                s[f]["attempts"][k]={"item":i["id"],"mode":"exam","batch":key,"order":order}
                entries.append([f,k])
            e={"entries":entries};m["exams"][key]=e
            return self._view(key,e,s)
        return self._run(u,run)
    def submit(self,u,exam,key,step,solution,reason):
        if not all(isinstance(v,str) and len(v)<=256 for v in (step,solution)) or type(reason) is not int or not 0<=reason<3:raise ValueError("answer")
        def run(m,s):
            e=m["exams"][exam];active=self._active(m)
            if active and active[0]!=exam:raise ValueError("active exam boundary")
            f=next((f for f,k in e["entries"] if k==key),None)
            if f is None:raise ValueError("attempt not in exam")
            self._validate_step(f,step)
            a=s[f]["attempts"][key];submission=[step,solution,reason]
            if "submission" in a:
                if a["submission"]!=submission:raise ValueError("conflicting replay")
            else:
                if "review" in e or not active or self._view(exam,e,s)["current"]["attempt_id"]!=key:raise ValueError("current attempt required")
                a.update(submission=submission,result={"status":"RECORDED"})
            return {"status":"RECORDED","exam":self._view(exam,e,s)}
        return self._run(u,run)
    def finish(self,u,exam):
        def run(m,s):
            e=m["exams"][exam];active=self._active(m)
            if active and active[0]!=exam:raise ValueError("active exam boundary")
            if "review" in e:return e["review"]
            if not self._view(exam,e,s)["ready_to_finish"]:raise ValueError("incomplete exam")
            reviews=[]
            for f,k in e["entries"]:
                a=s[f]["attempts"][k];i=self.index[a["item"]]
                p,q,r=a["submission"];v=self._grade(i,p,q,a["order"][r])
                review={**v,"eligible_evidence":False,"family":f,"id":i["id"],"expression":self._stimulus(i),"expected":i["expected"],"feedback":i["feedback"],"correct_reason":i["choices"][i["correct_reason"]]}
                a.update(result=review,reviewed=True);reviews.append(review)
            correct=sum(x.get("accepted") is True for x in reviews)
            inconclusive=sum(x["status"]=="RETRY" for x in reviews)
            e["review"]={"exam_id":exam,"maximum":len(reviews),"score":None if inconclusive else correct,"verified_correct":correct,"inconclusive":inconclusive,"reviews":reviews}
            return e["review"]
        return self._run(u,run)
