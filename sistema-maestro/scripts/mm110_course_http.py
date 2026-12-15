"""Integrated local MM110 course entry. Reuse the three existing pilots.

One opaque local cookie and database; no migration or merge of standalone
browser identities. HTTPServer serializes requests; run this server alone
against its local database. No public binding, institutional auth or deployment.
"""
import argparse
import io
import json
import re
from contextlib import closing
from http.server import HTTPServer
from pathlib import Path
from mm110_f01_http import Handler as F01Handler, unambiguous_cookie
from mm110_f01_store import Store as F01Store
from mm110_m1_http import Handler as M1Handler
from mm110_m1_store import Store as M1Store
from mm110_m2_f08_http import Handler as M2Handler, PAGE, CUMULATIVE_PAGE
from mm110_m2_f08 import Store as M2Store, POOLS
from mm110_pilot_page import render_pilot_page
import mm110_expansion_foundations as expansions
import mm110_expansion_route as expansion_route
import mm110_expansion_exam as expansion_exam
from mm110_prerequisite_support import recovery_plan
from mm110_direct_probes import Store as DirectProbeStore
from mm110_guided_bridges import Store as GuidedBridgeStore
from mm110_lab_inequalities import explore as explore_inequalities
from mm110_lab_algebra import explore as explore_algebra
from mm110_lab_rationals import explore as explore_rationals
from mm110_lab_equations import explore as explore_equations
from mm110_lab_p19 import explore as explore_p19
from mm110_visual_labs import live_visual_page
from mm110_m3_f14 import Store as M3Store
from mm110_m3_f14_http import Handler as M3Handler
from mm110_m3_cumulative import Cumulative
from mm110_m3_cumulative_http import Handler as M3ExamHandler

from mm110_m4_f22 import Store as M4Store
from mm110_m4_f22_http import Handler as M4Handler
from mm110_m4_cumulative import Cumulative as M4Cumulative
from mm110_m5_store import Store as M5Store
from mm110_m5_assess import POOLS as M5POOLS
from mm110_m5_cumulative import Cumulative as M5Cumulative
from mm110_m6_store import Store as M6Store
from mm110_m7_store import Store as M7Store
from mm110_m8_store import Store as M8Store
from mm110_m9_store import Store as M9Store
from mm110_m6_assess import POOLS as M6POOLS
from mm110_m7_assess import POOLS as M7POOLS
from mm110_m8_assess import POOLS as M8POOLS
from mm110_m9_assess import POOLS as M9POOLS
from mm110_m6_cumulative import Cumulative as M6Cumulative
from mm110_m7_cumulative import Cumulative as M7Cumulative
from mm110_m8_cumulative import Cumulative as M8Cumulative
from mm110_m9_cumulative import Cumulative as M9Cumulative

HUB=PAGE.with_name("mm110_course.html")
FAMILIES=("F02","F03","F04","F05","F06","F07")
MODULE_PAGES={"M0":"/f01","M1":"/m1","M2":"/m2-f08","M3":"/m3-f14","M4":"/m4-f22","M5":"/m5-f29","M6":"/m6-f36","M7":"/m7-f44","M8":"/m8-f52","M9":"/m9-f60"}
SESSION_PATHS={"/api/mm110/session","/api/f01/session","/api/m1/session","/api/f08/session"}
REVISION="mm110-local-course-access-r1"

class Course:
    def __init__(self,path,*,review_only=False):
        self.review_only=review_only
        self.f01=F01Store(path)
        self.direct_probes=DirectProbeStore(path)
        self.bridges=GuidedBridgeStore(path)
        self.expansion_routes=expansion_route.Store(path)
        self.expansion_exam=expansion_exam.Store(path)
        self.m1=M1Store(path)
        self.m2=M2Store(path)
        self.m3=M3Store(path)
        self.m3_stores={"F14":self.m3,"F15":M3Store(path,"F15"),"F16":M3Store(path,"F16"),"F17":M3Store(path,"F17"),"F18":M3Store(path,"F18"),"F19":M3Store(path,"F19"),"F20":M3Store(path,"F20"),"F21":M3Store(path,"F21")}
        self.m3_exam=Cumulative(self.m3_stores)
        self.m4=M4Store(path)
        self.m4_stores={"F22":self.m4,"F23":M4Store(path,"F23"),"F24":M4Store(path,"F24"),"F25":M4Store(path,"F25"),"F26":M4Store(path,"F26"),"F27":M4Store(path,"F27"),"F28":M4Store(path,"F28")}
        self.m4_exam=M4Cumulative(self.m4_stores)
        self.m5_stores={f:M5Store(path,f) for f in M5POOLS}
        self.m5_exam=M5Cumulative(self.m5_stores)
        self.m6_stores={f:M6Store(path,f) for f in M6POOLS}
        self.m7_stores={f:M7Store(path,f) for f in M7POOLS}
        self.m8_stores={f:M8Store(path,f) for f in M8POOLS}
        self.m9_stores={f:M9Store(path,f) for f in M9POOLS}
        self.m6_exam=M6Cumulative(self.m6_stores)
        self.m7_exam=M7Cumulative(self.m7_stores)
        self.m8_exam=M8Cumulative(self.m8_stores)
        self.m9_exam=M9Cumulative(self.m9_stores)
        self.m2.review_only=review_only
        for exam in (self.m3_exam,self.m4_exam,self.m5_exam,self.m6_exam,self.m7_exam,self.m8_exam,self.m9_exam):
            exam.review_only=review_only
        with closing(self.m1.connect()) as db:
            db.execute("CREATE TABLE IF NOT EXISTS mm110_access (learner TEXT NOT NULL, module TEXT NOT NULL, revision TEXT NOT NULL, PRIMARY KEY(learner,module))")

    def active_module(self,learner):
        # Existing exam/attempt boundaries are the authority. Do not expose
        # cross-module results while an examination or autonomous item is open.
        if self.f01.active_exam_set(learner) or self.f01.pending_individual_exams(learner):
            return "M0"
        if self.m1.active_exam(learner) or self.m1.reserved_active(learner):
            return "M1"
        if self.m2.cumulative_active(learner) or self.m2.active(learner):
            return "M2"
        if self.m3_active(learner):return "M3"
        if self.m4_active(learner):return "M4"
        if self.m5_active(learner):return "M5"
        if self.m6_active(learner):return "M6"
        if self.m7_active(learner):return "M7"
        if self.m8_active(learner):return "M8"
        if self.m9_active(learner):return "M9"
        if self.expansion_exam.active(learner):return "EXPANSION_EXAM"
        if self.expansion_routes.active(learner):return "EXPANSION"
        return None

    def m2_resume(self,learner):
        if self.m2.cumulative_active(learner):return "/m2-exam"
        a=self.m2.active(learner)
        return "/m2-"+a["family"].lower() if a else MODULE_PAGES["M2"]

    def m9_active(self,learner):
        if self.m9_exam.active(learner):return "M9-EXAM"
        return next((f for f,store in self.m9_stores.items() if store.active(learner)),None)

    def m9_ready(self,learner,family):
        if family=="F60":return True
        prior=self.m9_stores["F"+str(int(family[1:])-1)].progress(learner)
        return prior["status"]=="COMPLETE" and prior["mastery"]=="MASTERED"

    def m9_resume(self,learner):
        f=self.m9_active(learner)
        return "/m9-exam" if f=="M9-EXAM" else "/m9-"+f.lower()

    def m8_active(self,learner):
        if self.m8_exam.active(learner):return "M8-EXAM"
        return next((f for f,store in self.m8_stores.items() if store.active(learner)),None)

    def m8_ready(self,learner,family):
        if family=="F52":return True
        prior=self.m8_stores["F"+str(int(family[1:])-1)].progress(learner)
        return prior["status"]=="COMPLETE" and prior["mastery"]=="MASTERED"

    def m8_resume(self,learner):
        f=self.m8_active(learner)
        return "/m8-exam" if f=="M8-EXAM" else "/m8-"+f.lower()

    def m7_active(self,learner):
        if self.m7_exam.active(learner):return "M7-EXAM"
        return next((f for f,store in self.m7_stores.items() if store.active(learner)),None)

    def m7_ready(self,learner,family):
        if family=="F44":return True
        prior=self.m7_stores["F"+str(int(family[1:])-1)].progress(learner)
        return prior["status"]=="COMPLETE" and prior["mastery"]=="MASTERED"

    def m7_resume(self,learner):
        f=self.m7_active(learner)
        return "/m7-exam" if f=="M7-EXAM" else "/m7-"+f.lower()

    def m6_active(self,learner):
        if self.m6_exam.active(learner):return "M6-EXAM"
        return next((f for f,store in self.m6_stores.items() if store.active(learner)),None)

    def m6_ready(self,learner,family):
        if family=="F36":return True
        prior=self.m6_stores["F"+str(int(family[1:])-1)].progress(learner)
        return prior["status"]=="COMPLETE" and prior["mastery"]=="MASTERED"

    def m6_resume(self,learner):
        f=self.m6_active(learner)
        return "/m6-exam" if f=="M6-EXAM" else "/m6-"+f.lower()

    def m5_active(self,learner):
        if self.m5_exam.active(learner):return "M5-EXAM"
        return next((f for f,store in self.m5_stores.items() if store.active(learner)),None)

    def m5_ready(self,learner,family):
        if family=="F29":return True
        prior=self.m5_stores["F"+str(int(family[1:])-1)].progress(learner)
        return prior["status"]=="COMPLETE" and prior["mastery"]=="MASTERED"

    def m5_resume(self,learner):
        f=self.m5_active(learner)
        return "/m5-exam" if f=="M5-EXAM" else "/m5-"+f.lower()

    def m4_active(self,learner):
        if self.m4_exam.active(learner):return "M4-EXAM"
        return next((f for f,store in self.m4_stores.items() if store.active(learner)),None)

    def m4_ready(self,learner,family):
        if family=="F22":return True
        before=self.m4_stores[{"F23":"F22","F24":"F23","F25":"F24","F26":"F25","F27":"F26","F28":"F27"}[family]].progress(learner)
        return before["status"]=="COMPLETE" and before["mastery"]=="MASTERED"

    def m4_resume(self,learner):
        f=self.m4_active(learner)
        return "/m4-exam" if f=="M4-EXAM" else "/m4-"+f.lower()

    def m3_active(self,learner):
        if self.m3_exam.active(learner):return "M3-EXAM"
        return next((f for f,store in self.m3_stores.items() if store.active(learner)),None)

    def m3_ready(self,learner,family):
        if family=="F14":return True
        before=self.m3_stores[{"F15":"F14","F16":"F15","F17":"F16","F18":"F17","F19":"F18","F20":"F19","F21":"F20"}[family]].progress(learner)
        return before["status"]=="COMPLETE" and before["mastery"]=="MASTERED"

    def m3_resume(self,learner):
        f=self.m3_active(learner)
        return "/m3-exam" if f=="M3-EXAM" else "/m3-"+f.lower()

    def expansion_readiness(self,learner,family):
        if family not in expansion_route.FAMILIES:raise ValueError("family")
        if self.review_only:return []
        f=next(x for x in expansions.design()["families"] if x["id"]==family)
        requirements=tuple(sorted(f["prerequisites"]))+tuple(f["dependencies"])
        def mastered(f):
            if f=="F01":return bool(self.f01.snapshot(learner)["access_grants"])
            if f.startswith("P19-"):return self.expansion_routes.progress(learner,f)["completed"]
            n=int(f[1:])
            if 2<=n<=7:
                p=self.m1.reserved_progress(learner,f)
                return p["status"]=="EVIDENCE_COLLECTED" and p["mastery"]=="MASTERED"
            if 8<=n<=13:p=self.m2.progress(learner,f)
            elif 14<=n<=21:p=self.m3_stores[f].progress(learner)
            elif 22<=n<=28:p=self.m4_stores[f].progress(learner)
            elif 29<=n<=35:p=self.m5_stores[f].progress(learner)
            elif 44<=n<=51:p=self.m7_stores[f].progress(learner)
            else:raise ValueError("unsupported prerequisite")
            return p["status"]=="COMPLETE" and p["mastery"]=="MASTERED"
        return [f for f in requirements if not mastered(f)]

    def expansion_exam_ready(self,learner):
        return self.review_only or all(self.expansion_routes.progress(learner,f)["completed"] for f in expansion_route.FAMILIES)

    def expansion_status(self,learner):
        active=self.expansion_routes.active(learner)
        if active:return {"active":active}
        families=[]
        for f,title in (("P19-C1","Aritmética compleja"),("P19-C2","Cuadráticas en C"),("P19-C3","Ceros complejos"),("P19-S1","Sistemas 2 × 2"),("P19-S2","Sistemas 3 × 3"),("P19-S3","Recta y parábola"),("P19-S4","Sistemas de inecuaciones")):
            missing=self.expansion_readiness(learner,f)
            families.append({**self.expansion_routes.progress(learner,f),"title":title,"ready":not missing,"missing":missing})
        return {"active":None,"families":families,"authority":"TEACHER_REVIEW_ONLY" if self.review_only else "LOCAL_PROGRESS_ONLY"}

    def status(self,learner):
        active=self.active_module(learner)
        if active=="EXPANSION_EXAM":return {"active_module":active,"resume":"/ampliaciones-examen"}
        if active=="EXPANSION":return {"active_module":active,"resume":"/ampliaciones-ruta"}
        if active:return {"active_module":active,"resume":self.m3_resume(learner) if active=="M3" else self.m4_resume(learner) if active=="M4" else self.m5_resume(learner) if active=="M5" else self.m6_resume(learner) if active=="M6" else self.m7_resume(learner) if active=="M7" else self.m8_resume(learner) if active=="M8" else self.m9_resume(learner) if active=="M9" else self.m2_resume(learner) if active=="M2" else MODULE_PAGES[active]}
        f01=self.f01.snapshot(learner)
        m0={"F01":{"subskill_coverage":self.f01.diagnostic_coverage(learner)}}
        m0_ready=bool(f01["access_grants"])
        m1={f:self.m1.reserved_progress(learner,f) for f in FAMILIES}
        m1_complete=all(v["status"]=="EVIDENCE_COLLECTED" and v["mastery"]=="MASTERED" for v in m1.values())
        m2={f:self.m2.progress(learner,f) for f in POOLS}
        m2_complete=all(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m2.values())
        m3={f:s.progress(learner) for f,s in self.m3_stores.items()}
        m3_complete=all(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m3.values())
        m5={f:s.progress(learner) for f,s in self.m5_stores.items()}
        m5_complete=all(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m5.values())
        m6={f:s.progress(learner) for f,s in self.m6_stores.items()}
        m6_complete=all(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m6.values())
        m7={f:s.progress(learner) for f,s in self.m7_stores.items()}
        m7_complete=all(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m7.values())
        m8={f:s.progress(learner) for f,s in self.m8_stores.items()}
        m8_complete=all(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m8.values())
        # Append-only grants; estimates are never promoted by the access record.
        with closing(self.m1.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            if m0_ready:
                db.execute("INSERT OR IGNORE INTO mm110_access VALUES (?,?,?)",(learner,"M1",REVISION))
                db.execute("INSERT OR IGNORE INTO mm110_access VALUES (?,?,?)",(learner,"M5",REVISION))
            if m0_ready and m5_complete:
                db.execute("INSERT OR IGNORE INTO mm110_access VALUES (?,?,?)",(learner,"M6",REVISION))
            if m0_ready and m6_complete:
                db.execute("INSERT OR IGNORE INTO mm110_access VALUES (?,?,?)",(learner,"M7",REVISION))
            if m0_ready and m7_complete:
                db.execute("INSERT OR IGNORE INTO mm110_access VALUES (?,?,?)",(learner,"M8",REVISION))
            if m0_ready and m8_complete:
                db.execute("INSERT OR IGNORE INTO mm110_access VALUES (?,?,?)",(learner,"M9",REVISION))
            if m0_ready and m1_complete:
                db.execute("INSERT OR IGNORE INTO mm110_access VALUES (?,?,?)",(learner,"M2",REVISION))
            if m0_ready and m1_complete and m2_complete:
                db.execute("INSERT OR IGNORE INTO mm110_access VALUES (?,?,?)",(learner,"M3",REVISION))
            if m0_ready and m1_complete and m2_complete and m3_complete:
                db.execute("INSERT OR IGNORE INTO mm110_access VALUES (?,?,?)",(learner,"M4",REVISION))
            grants={row[0] for row in db.execute("SELECT module FROM mm110_access WHERE learner=? AND revision=?",(learner,REVISION))}
            db.commit()
        m4={f:s.progress(learner) for f,s in self.m4_stores.items()}
        m9={f:s.progress(learner) for f,s in self.m9_stores.items()}
        result={"active_module":None,"modules":{
            "M0":{"access":"AVAILABLE","mastery":f01["mastery_estimate"],"completed":int(m0_ready),"maximum":1},
            "M1":{"access":"AVAILABLE" if "M1" in grants else "LOCKED","completed":sum(v["status"]=="EVIDENCE_COLLECTED" and v["mastery"]=="MASTERED" for v in m1.values()),"maximum":len(FAMILIES)},
            "M2":{"access":"AVAILABLE" if "M2" in grants else "LOCKED","completed":sum(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m2.values()),"maximum":len(POOLS)},
            "M3":{"access":"AVAILABLE" if "M3" in grants else "LOCKED","completed":sum(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m3.values()),"maximum":8,"implemented":8,"family_ready":{f:self.m3_ready(learner,f) for f in m3}},
            "M4":{"access":"AVAILABLE" if "M4" in grants else "LOCKED","completed":sum(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m4.values()),"maximum":7,"implemented":7,"family_ready":{f:self.m4_ready(learner,f) for f in m4}},
            "M5":{"access":"AVAILABLE" if "M5" in grants else "LOCKED","completed":sum(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m5.values()),"maximum":7,"implemented":7,"family_ready":{f:self.m5_ready(learner,f) for f in m5}},
            "M6":{"access":"AVAILABLE" if "M6" in grants else "LOCKED","completed":sum(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m6.values()),"maximum":8,"implemented":8,"family_ready":{f:self.m6_ready(learner,f) for f in m6}},
            "M7":{"access":"AVAILABLE" if "M7" in grants else "LOCKED","completed":sum(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m7.values()),"maximum":8,"implemented":8,"family_ready":{f:self.m7_ready(learner,f) for f in m7}},
            "M8":{"access":"AVAILABLE" if "M8" in grants else "LOCKED","completed":sum(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m8.values()),"maximum":8,"implemented":8,"family_ready":{f:self.m8_ready(learner,f) for f in m8}},
            "M9":{"access":"AVAILABLE" if "M9" in grants else "LOCKED","completed":sum(v["status"]=="COMPLETE" and v["mastery"]=="MASTERED" for v in m9.values()),"maximum":8,"implemented":8,"family_ready":{f:self.m9_ready(learner,f) for f in m9}}},
            "authority":"LOCAL_PROGRESS_ONLY"}
        # Report subskill evidence separately from access grants and route mastery.
        # A missing coverage contract is unknown, not zero or full coverage.
        for name,views in (("M0",m0),("M1",m1),("M2",m2),("M3",m3),("M4",m4),("M5",m5),("M6",m6),("M7",m7),("M8",m8),("M9",m9)):
            data=[v.get("coverage",v.get("subskill_coverage")) for v in views.values()]
            known=[d for d in data if isinstance(d,dict) and "required" in d and "observed" in d]
            result["modules"][name]["subskill_coverage"]={
                "scope":"REGISTERED_BANK_ONLY",
                "families_reported":len(known),"families_total":len(views),
                "required":sum(len(d["required"]) for d in known) if len(known)==len(views) else None,
                "observed":sum(len(d["observed"]) for d in known),
                "fully_observed_families":sum(bool(d["required"]) and set(d["required"])<=set(d["observed"]) for d in known),
                "exhausted":sum(len(d.get("exhausted",[])) for d in known)}
        options=self.f01.foundation_recovery_options(learner)
        if self.review_only:
            result["authority"]="TEACHER_REVIEW_ONLY"
            for module in result["modules"].values():
                module["student_access"]=module["access"]
                module["access"]="AVAILABLE"
                if "family_ready" in module:
                    module["student_family_ready"]=module["family_ready"]
                    module["family_ready"]={family:True for family in module["family_ready"]}
        result["prerequisite_support"]=recovery_plan({**m0,**m1,**m2,**m3,**m4,**m5,**m6,**m7,**m8,**m9},options,self.direct_probes.report(learner))
        return result

    def permitted(self,learner,module,path):
        active=self.active_module(learner)
        if active:return active==module
        if self.review_only:return module in MODULE_PAGES
        if module=="M0":return True
        # Formative support remains accessible without granting route credit.
        if module=="M1" and path in ("/api/m1/predict","/api/m1/assess"):return True
        if module in ("M2","M3","M4","M5","M6","M7","M8","M9") and path.endswith("/tutor-start"):return True
        allowed=self.status(learner)["modules"][module]["access"]=="AVAILABLE"
        if module=="M3" and path.startswith("/api/m3-exam/"):return allowed
        if module=="M4" and path.startswith("/api/m4-exam/"):return allowed
        if module=="M9":return allowed and (path.startswith("/api/m9-exam/") or self.m9_ready(learner,path.split("/")[2].upper()))
        if module=="M8":return allowed and (path.startswith("/api/m8-exam/") or self.m8_ready(learner,path.split("/")[2].upper()))
        if module=="M7":return allowed and (path.startswith("/api/m7-exam/") or self.m7_ready(learner,path.split("/")[2].upper()))
        if module=="M6":return allowed and (path.startswith("/api/m6-exam/") or self.m6_ready(learner,path.split("/")[2].upper()))
        if module=="M5":return allowed and (path.startswith("/api/m5-exam/") or self.m5_ready(learner,path.split("/")[2].upper()))
        if module=="M4":return allowed and self.m4_ready(learner,path.split("/")[2].upper())
        return allowed and (module!="M3" or self.m3_ready(learner,path.split("/")[2].upper()))

class Handler(M2Handler,F01Handler):
    session_cookie="mm110"

    def send_data(self,status,data,kind="application/json",token=None):
        # A browser may navigate away while the response is being written.
        # Never replay a completed store operation or try to send a second
        # response on that closed socket. Other errors must remain visible.
        try:
            return super().send_data(status,data,kind,token)
        except (BrokenPipeError,ConnectionResetError):
            self.close_connection=True

    def learner(self):
        token=unambiguous_cookie(self.headers,self.session_cookie)
        return self.server.course.m2.learner_for_token(token) if token else None

    def _learner(self):
        return self.learner()

    def _send(self,status,payload,cookie=None):
        return self.send_data(status,payload,token=cookie)

    def _redirect(self,path):
        self.send_response(303)
        self.send_header("Location",path)
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length","0")
        self.end_headers()

    def _module(self):
        if self.path=="/f01" or self.path.startswith("/api/f01/") and self.path not in ("/api/f01/session",):
            return "M0"
        if self.path=="/m1" or self.path.startswith("/api/m1/"):return "M1"
        if re.fullmatch(r"/m2-(?:f0[89]|f1[0-3]|exam)",self.path) or re.match(r"^/api/(?:f0[89]|f1[0-3]|m2-exam)/",self.path):return "M2"
        if re.fullmatch(r"/m3-(?:f1[456789]|f2[01]|exam)",self.path) or re.match(r"^/api/(?:f1[456789]|f2[01]|m3-exam)/",self.path):return "M3"
        if self.path in ("/m4-f22","/m4-f23","/m4-f24","/m4-f25","/m4-f26","/m4-f27","/m4-f28","/m4-exam") or re.match(r"^/api/(?:f2[2345678]|m4-exam)/",self.path):return "M4"
        if re.fullmatch(r"/m5-(?:f29|f3[0-5]|exam)",self.path) or re.match(r"^/api/(?:f29|f3[0-5]|m5-exam)/",self.path):return "M5"
        if re.fullmatch(r"/m6-(?:f3[6-9]|f4[0-3]|exam)",self.path) or re.match(r"^/api/(?:f3[6-9]|f4[0-3]|m6-exam)/",self.path):return "M6"
        if re.fullmatch(r"/m7-(?:f4[4-9]|f5[01]|exam)",self.path) or re.match(r"^/api/(?:f4[4-9]|f5[01]|m7-exam)/",self.path):return "M7"
        if re.fullmatch(r"/m8-(?:f5[2-9]|exam)",self.path) or re.match(r"^/api/(?:f5[2-9]|m8-exam)/",self.path):return "M8"
        if re.fullmatch(r"/m9-(?:f6[0-7]|exam)",self.path) or re.match(r"^/api/(?:f6[0-7]|m9-exam)/",self.path):return "M9"
        return None

    def _page(self,module,learner):
        course=self.server.course
        active=course.active_module(learner) if learner else None
        if active=="M3" and self.path!=course.m3_resume(learner):return self._redirect(course.m3_resume(learner))
        if active=="M4" and self.path!=course.m4_resume(learner):return self._redirect(course.m4_resume(learner))
        if active=="M5" and self.path!=course.m5_resume(learner):return self._redirect(course.m5_resume(learner))
        if active=="M6" and self.path!=course.m6_resume(learner):return self._redirect(course.m6_resume(learner))
        if active=="M7" and self.path!=course.m7_resume(learner):return self._redirect(course.m7_resume(learner))
        if active=="M8" and self.path!=course.m8_resume(learner):return self._redirect(course.m8_resume(learner))
        if active=="M9" and self.path!=course.m9_resume(learner):return self._redirect(course.m9_resume(learner))
        if active=="EXPANSION_EXAM":return self._redirect("/ampliaciones-examen")
        if active=="EXPANSION":return self._redirect("/ampliaciones-ruta")
        if active=="M2" and self.path!=course.m2_resume(learner):return self._redirect(course.m2_resume(learner))
        if active and active!=module:
            return self._redirect(MODULE_PAGES[active])
        raw=render_pilot_page("mm110_m9_exam.html" if self.path=="/m9-exam" else "mm110_m9.html") if module=="M9" else render_pilot_page("mm110_m8_exam.html" if self.path=="/m8-exam" else "mm110_m8.html") if module=="M8" else render_pilot_page("mm110_m7_exam.html" if self.path=="/m7-exam" else "mm110_m7.html") if module=="M7" else render_pilot_page("mm110_m6_exam.html" if self.path=="/m6-exam" else "mm110_m6.html") if module=="M6" else (PAGE.with_name("mm110_m5_exam.html").read_bytes() if self.path=="/m5-exam" else render_pilot_page("mm110_m5.html")) if module=="M5" else render_pilot_page("mm110_m4_exam.html" if self.path=="/m4-exam" else "mm110_m4_f22.html") if module=="M4" else render_pilot_page("mm110_f01.html") if module=="M0" else render_pilot_page("mm110_m1.html") if module=="M1" else PAGE.with_name("mm110_m3_exam.html" if self.path=="/m3-exam" else "mm110_m3_f14.html").read_bytes() if module=="M3" else render_pilot_page("mm110_m2_exam.html" if self.path=="/m2-exam" else "mm110_m2_f08.html")
        # One shared entry link in the trusted local templates. No student data.
        banner=b'<nav aria-label="Curso MM-110" style="padding:0.75rem;background:white;color:#142438"><a style="color:#174c7c" href="/">Volver al curso MM-110</a></nav>'
        if learner and not active and module!="M0" and course.status(learner)["modules"][module]["access"]=="LOCKED":
            banner+=b'<p role="status" style="padding:0.75rem">Ruta y examen bloqueados hasta completar los prerrequisitos. El repaso voluntario sigue disponible.</p>'
        return self.send_data(200,raw.replace(b"<body>",b"<body>"+banner,1),"text/html")

    def _delegate(self,module,method):
        # Only one request at a time; native handlers retain their full
        # validation and store-level first-exposure controls.
        self.server.store={"M0":self.server.course.f01,"M1":self.server.course.m1,"M2":self.server.course.m2,"M3":self.server.course.m3,"M4":self.server.course.m4,"M5":self.server.course.m5_stores["F29"],"M6":self.server.course.m6_stores["F36"],"M7":self.server.course.m7_stores["F44"],"M8":self.server.course.m8_stores["F52"],"M9":self.server.course.m9_stores["F60"]}[module]
        if (module=="M3" and self.path.startswith("/api/m3-exam/")) or (module=="M4" and self.path.startswith("/api/m4-exam/")) or (module=="M5" and self.path.startswith("/api/m5-exam/")) or (module=="M6" and self.path.startswith("/api/m6-exam/")) or (module=="M7" and self.path.startswith("/api/m7-exam/")) or (module=="M8" and self.path.startswith("/api/m8-exam/")) or (module=="M9" and self.path.startswith("/api/m9-exam/")):
            try:return getattr(M3ExamHandler,method)(self)
            finally:self.server.store=self.server.course.m2
        if module=="M3":self.server.store=self.server.course.m3_stores[self.path.split("/")[2].upper()]
        if module=="M4":self.server.store=self.server.course.m4_stores[self.path.split("/")[2].upper()]
        if module=="M5":self.server.store=self.server.course.m5_stores[self.path.split("/")[2].upper()]
        if module=="M6":self.server.store=self.server.course.m6_stores[self.path.split("/")[2].upper()]
        if module=="M7":self.server.store=self.server.course.m7_stores[self.path.split("/")[2].upper()]
        if module=="M8":self.server.store=self.server.course.m8_stores[self.path.split("/")[2].upper()]
        if module=="M9":self.server.store=self.server.course.m9_stores[self.path.split("/")[2].upper()]
        handler={"M0":F01Handler,"M1":M1Handler,"M2":M2Handler,"M3":M3Handler,"M4":M4Handler,"M5":M4Handler,"M6":M4Handler,"M7":M4Handler,"M8":M4Handler,"M9":M4Handler}[module]
        try:return getattr(handler,method)(self)
        finally:self.server.store=self.server.course.m2

    def do_GET(self):
        if not self.host_ok():return self.send_data(403,{"error":"host"})
        if self.path=="/":return self.send_data(200,HUB.read_bytes(),"text/html")
        if self.path=="/puentes":return self.send_data(200,HUB.with_name("mm110_guided_bridges.html").read_bytes(),"text/html")
        if self.path=="/diagnostico":return self.send_data(200,HUB.with_name("mm110_direct_probes.html").read_bytes(),"text/html")
        learner=self.learner()
        if self.path in ("/laboratorio-inecuaciones","/laboratorio-algebra","/laboratorio-racionales","/laboratorio-ecuaciones"):
            if learner and self.server.course.active_module(learner):return self._redirect("/")
            name={"/laboratorio-inecuaciones":"mm110_lab_inequalities.html","/laboratorio-algebra":"mm110_lab_algebra.html","/laboratorio-racionales":"mm110_lab_rationals.html","/laboratorio-ecuaciones":"mm110_lab_equations.html"}[self.path]
            return self.send_data(200,HUB.with_name(name).read_bytes(),"text/html")
        if self.path in ("/laboratorio-complejos","/laboratorio-sistemas"):
            if learner and self.server.course.active_module(learner):return self._redirect("/")
            return self.send_data(200,HUB.with_name("mm110_lab_p19.html").read_bytes(),"text/html")
        if self.path.startswith("/laboratorio-visual/"):
            if learner and self.server.course.active_module(learner):return self._redirect("/")
            try:
                page=live_visual_page(self.path.removeprefix("/laboratorio-visual/"))
            except (OSError,ValueError,KeyError):
                return self.send_data(503,{"error":"visual lab unavailable"})
            return self.send_data(200,page,"text/html") if page is not None else self.send_data(404,{"error":"not found"})
        page_path=self.path.partition("?")[0]
        if page_path in ("/ampliaciones-ruta","/ampliaciones-examen") and (self.path==page_path or page_path=="/ampliaciones-ruta"):return self.send_data(200,HUB.with_name("mm110_expansion_route.html").read_bytes(),"text/html")
        if self.path=="/api/mm110/expansion-exam/status":
            if not learner:return self.send_data(401,{"error":"session required"})
            course=self.server.course
            if course.active_module(learner) not in (None,"EXPANSION_EXAM"):return self.send_data(403,{"error":"active module boundary"})
            return self.send_data(200,course.expansion_exam.status(learner,course.expansion_exam_ready(learner)))
        if self.path=="/api/mm110/expansion-route/status":
            if not learner:return self.send_data(401,{"error":"session required"})
            if self.server.course.active_module(learner) not in (None,"EXPANSION"):return self.send_data(403,{"error":"active module boundary"})
            return self.send_data(200,self.server.course.expansion_status(learner))
        if page_path=="/ampliaciones":
            return self.send_data(200,HUB.with_name("mm110_expansion_foundations.html").read_bytes(),"text/html")
        if self.path=="/api/mm110/expansion-foundations":
            if not learner:return self.send_data(401,{"error":"session required"})
            if self.server.course.active_module(learner):return self.send_data(403,{"error":"active module boundary"})
            try:return self.send_data(200,expansions.catalog())
            except (OSError,ValueError,KeyError,TypeError):return self.send_data(503,{"error":"expansion unavailable"})
        if self.path=="/api/mm110/bridges":
            if not learner:return self.send_data(401,{"error":"session required"})
            if self.server.course.active_module(learner):return self.send_data(403,{"error":"active module boundary"})
            return self.send_data(200,self.server.course.bridges.report(learner))
        if self.path=="/api/mm110/probes":
            if not learner:return self.send_data(401,{"error":"session required"})
            if self.server.course.active_module(learner):return self.send_data(403,{"error":"active module boundary"})
            return self.send_data(200,self.server.course.direct_probes.report(learner))
        if self.path=="/api/mm110/status":
            return self.send_data(200,self.server.course.status(learner)) if learner else self.send_data(401,{"error":"session required"})
        module=self._module()
        if not module:return self.send_data(404,{"error":"not found"})
        if not self.path.startswith("/api/"):return self._page(module,learner)
        if not learner:return self.send_data(401,{"error":"session required"})
        active=self.server.course.active_module(learner)
        if active and active!=module:return self.send_data(403,{"error":"active module boundary"})
        if active=="M3" and self.server.course.m3_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M4" and self.server.course.m4_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M5" and self.server.course.m5_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M6" and self.server.course.m6_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M7" and self.server.course.m7_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M8" and self.server.course.m8_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M9" and self.server.course.m9_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        return self._delegate(module,"do_GET")

    def _strict_json(self,raw):
        def unique(pairs):
            out={}
            for key,value in pairs:
                if key in out:raise ValueError("duplicate JSON key")
                out[key]=value
            return out
        def invalid_constant(value):raise ValueError("nonfinite JSON constant")
        def finite_float(value):
            import math
            number=float(value)
            if not math.isfinite(number):raise ValueError("nonfinite JSON number")
            return number
        data=json.loads(raw,object_pairs_hook=unique,parse_constant=invalid_constant,parse_float=finite_float)
        if not isinstance(data,dict):raise ValueError("object")
        return data

    def _session(self,*,reset_review=False):
        if self.headers.get_content_type()!="application/json":return self.send_data(415,{"error":"JSON required"})
        try:
            lengths=self.headers.get_all("Content-Length",[])
            if len(lengths)!=1 or self.headers.get("Transfer-Encoding") is not None:raise ValueError("framing")
            n=int(lengths[0])
            if not 0<n<=4096:raise ValueError("length")
            raw=self.rfile.read(n)
            if len(raw)!=n or self._strict_json(raw)!={}:raise ValueError("body")
        except (ValueError,TypeError,OverflowError,RecursionError):
            return self.send_data(400,{"error":"invalid request"})
        except TimeoutError:
            self.close_connection=True
            return self.send_data(408,{"error":"timeout"})
        if reset_review:
            if not self.server.course.review_only:return self.send_data(403,{"error":"teacher review only"})
            old=unambiguous_cookie(self.headers,self.session_cookie)
            token=self.server.course.m2.rotate_review_token(old) if self.learner() else self.server.course.m2.create_token()
            return self.send_data(201,{"status":"new disposable review session","authority":"TEACHER_REVIEW_ONLY"},token=token) if token else self.send_data(503,{"error":"session limit"})
        if self.learner():return self.send_data(200,{"status":"session active"})
        token=self.server.course.m2.create_token()
        return self.send_data(201,{"status":"session active"},token=token) if token else self.send_data(503,{"error":"session limit"})

    def _direct_probe(self):
        learner=self.learner()
        if not learner:return self.send_data(401,{"error":"session required"})
        course=self.server.course
        active=course.active_module(learner)
        if active and not (active=="EXPANSION" and self.path.startswith("/api/mm110/expansion-route/") or active=="EXPANSION_EXAM" and self.path.startswith("/api/mm110/expansion-exam/")):return self.send_data(403,{"error":"active module boundary"})
        if self.headers.get_content_type()!="application/json":return self.send_data(415,{"error":"JSON required"})
        try:
            lengths=self.headers.get_all("Content-Length",[])
            if len(lengths)!=1 or self.headers.get("Transfer-Encoding") is not None:raise ValueError("framing")
            n=int(lengths[0])
            if not 0<n<=4096:raise ValueError("length")
            raw=self.rfile.read(n)
            if len(raw)!=n:raise ValueError("body")
            data=self._strict_json(raw)
            if not isinstance(data,dict):raise ValueError("object")
            if self.path=="/api/mm110/lab/inequalities":
                result=explore_inequalities(data)
            elif self.path=="/api/mm110/lab/algebra":
                result=explore_algebra(data)
            elif self.path=="/api/mm110/lab/rationals":
                result=explore_rationals(data)
            elif self.path=="/api/mm110/lab/equations":
                result=explore_equations(data)
            elif self.path=="/api/mm110/lab/p19":
                result=explore_p19(data)
            elif self.path=="/api/mm110/expansion-exam/start" and not data:
                if not course.expansion_exam_ready(learner):return self.send_data(403,{"error":"prerequisites"})
                result=course.expansion_exam.start(learner,True)
            elif self.path=="/api/mm110/expansion-exam/submit" and set(data)=={"exam_id","item_id","values","reason"}:
                result=course.expansion_exam.submit(learner,data["exam_id"],data["item_id"],data["values"],data["reason"])
            elif self.path=="/api/mm110/expansion-exam/finish" and set(data)=={"exam_id"}:
                result=course.expansion_exam.finish(learner,data["exam_id"])
            elif self.path=="/api/mm110/expansion-route/start" and set(data)=={"family"}:
                family=data["family"]
                if type(family) is not str or family not in expansion_route.FAMILIES:raise ValueError("family")
                if course.expansion_readiness(learner,family):return self.send_data(403,{"error":"prerequisites"})
                result=course.expansion_routes.start(learner,family,True)
            elif self.path=="/api/mm110/expansion-route/submit" and set(data)=={"attempt_id","values","reason"}:
                result=course.expansion_routes.submit(learner,data["attempt_id"],data["values"],data["reason"])
            elif self.path=="/api/mm110/expansion-foundations/check" and set(data)=={"id","values"}:
                expansions.design()
                result=expansions.check(data["id"],data["values"])
            elif self.path=="/api/mm110/bridges/start" and set(data)=={"family"}:
                result=course.bridges.start(learner,data["family"])
            elif self.path=="/api/mm110/bridges/submit" and set(data)=={"family","phase","data"}:
                family,phase=data["family"],data["phase"]
                count=course.direct_probes.accepted_count(learner,family[:3]) if phase=="BUILD" and isinstance(family,str) else None
                result=course.bridges.submit(learner,family,phase,data["data"],probe_accepted_count=count)
            elif self.path=="/api/mm110/probes/start" and set(data)=={"group"}:
                result=course.direct_probes.start(learner,data["group"])
            elif self.path=="/api/mm110/probes/submit" and set(data)=={"attempt_id","answer","reason"}:
                result=course.direct_probes.submit(learner,data["attempt_id"],data["answer"],data["reason"])
            else:raise ValueError("request")
        except (ValueError,KeyError,TypeError,OverflowError,RecursionError):
            return self.send_data(400,{"error":"invalid or unavailable diagnostic request"})
        except TimeoutError:
            self.close_connection=True
            return self.send_data(408,{"error":"timeout"})
        return self.send_data(200,result)

    def do_POST(self):
        origin="http://127.0.0.1:"+str(self.server.server_port)
        if not self.host_ok() or self.headers.get_all("Origin",[])!=[origin]:
            return self.send_data(403,{"error":"origin"})
        if self.path=="/api/mm110/teacher/reset":return self._session(reset_review=True)
        if self.path in SESSION_PATHS:return self._session()
        if self.path in ("/api/mm110/lab/inequalities","/api/mm110/lab/algebra","/api/mm110/lab/rationals","/api/mm110/lab/equations","/api/mm110/lab/p19","/api/mm110/probes/start","/api/mm110/probes/submit","/api/mm110/bridges/start","/api/mm110/bridges/submit","/api/mm110/expansion-foundations/check","/api/mm110/expansion-route/start","/api/mm110/expansion-route/submit","/api/mm110/expansion-exam/start","/api/mm110/expansion-exam/submit","/api/mm110/expansion-exam/finish"):
            return self._direct_probe()
        module=self._module()
        if not module or not self.path.startswith("/api/"):return self.send_data(404,{"error":"not found"})
        learner=self.learner()
        if not learner:return self.send_data(401,{"error":"session required"})
        course=self.server.course
        active=course.active_module(learner)
        if active and active!=module:return self.send_data(403,{"error":"active module boundary"})
        if active=="M3" and self.server.course.m3_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M4" and self.server.course.m4_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M5" and self.server.course.m5_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M6" and self.server.course.m6_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M7" and self.server.course.m7_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M8" and self.server.course.m8_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        if active=="M9" and self.server.course.m9_active(learner)!=self.path.split("/")[2].upper():return self.send_data(403,{"error":"active family boundary"})
        # Allow submission of an already started voluntary tutor item in M2.
        # With no active item, the existing native store also rejects bogus IDs.
        if not course.permitted(learner,module,self.path):
            return self.send_data(403,{"error":"module prerequisite"})
        if self.headers.get_content_type()!="application/json":
            return self.send_data(415,{"error":"JSON required"})
        try:
            lengths=self.headers.get_all("Content-Length",[])
            if len(lengths)!=1 or self.headers.get("Transfer-Encoding") is not None:raise ValueError("framing")
            n=int(lengths[0])
            if not 0<n<=4096:raise ValueError("length")
            raw=self.rfile.read(n)
            if len(raw)!=n:raise ValueError("body")
            self._strict_json(raw)
        except (ValueError,TypeError,OverflowError,RecursionError):
            return self.send_data(400,{"error":"invalid request"})
        except TimeoutError:
            self.close_connection=True
            return self.send_data(408,{"error":"timeout"})
        original=self.rfile
        self.rfile=io.BytesIO(raw)
        try:return self._delegate(module,"do_POST")
        finally:self.rfile=original

class Server(HTTPServer):
    def __init__(self,address,path,*,review_only=False):
        if address[0]!="127.0.0.1":raise ValueError("loopback only")
        self.course=Course(path,review_only=review_only)
        self.store=self.course.m2
        self.staging_origin=None
        self.staging_access=None
        self.commit_sha=None
        super().__init__(address,Handler)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True)
    p.add_argument("--port",type=int,default=8768)
    args=p.parse_args()
    with Server(("127.0.0.1",args.port),args.db) as server:
        print("MM110 local course:",server.server_port,flush=True)
        server.serve_forever()
