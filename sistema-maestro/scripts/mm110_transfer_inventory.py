"""Native runtime transfer census; exact signature screen, never academic PASS."""
from mm110_f01_activities import ITEMS as F01
from mm110_m1_activities import ITEMS as M1, RESERVED
from mm110_m2_f08 import POOLS as M2, SUBSKILLS
from mm110_m3_f14 import POOLS as M3
from mm110_m4_f22 import POOLS as M4
from mm110_m5_assess import POOLS as M5
from mm110_m6_assess import POOLS as M6
from mm110_m7_assess import POOLS as M7
from mm110_m8_assess import POOLS as M8
from mm110_m9_assess import POOLS as M9

def banks():
    yield "M0",[{"id":i.item_id,"stage":"E" if i.mode=="exam_preparation" else "practice","stimulus":i.prompt,"retired_from_new_attempts":i.retired_from_new_attempts} for i in F01]
    yield "M1",list(M1)+list(RESERVED)
    for n,pools in enumerate((M2,M3,M4,M5,M6,M7,M8,M9),2):
        yield "M"+str(n),[i for p in pools.values() for i in p]

def transfer_inventory(manifest,runtime,m0_transfer,m1_reserved):
    """Join native banks to roles and delivery channels; no learner acceptance."""
    from mm110_semantic_screen import screen,signature
    from collections import Counter
    owners={}
    roles={}
    expected={f"mm110-f{i:02d}" for i in range(1,68)}
    for a in manifest["activities"]:
        for v in a["variants"]:
            if v["item_id"] in roles:raise ValueError("duplicate role")
            roles[v["item_id"]]=v
            if v["role"]=="TRANSFER":
                if len(a["objective_ids"])!=1 or a["objective_ids"][0] not in expected:
                    raise ValueError("ambiguous transfer objective")
                owners[v["item_id"]]=a["objective_ids"][0]
    rows={f:{"objective_id":f,"active":0,"retired":0,"channels":Counter(),
             "representations":Counter(),"task_operations":Counter(),"active_ids":[],
             "autonomous_ids":[],"autonomous_operations":Counter(),"autonomous_representations":Counter(),
             "active_channels":{},
             "review":"REVIEW_REQUIRED"} for f in sorted(expected)}
    seen=set();active=set();guided=set();unresolved=[]
    for mod,pool in runtime:
        for i in pool:
            key=i["id"]
            if key in seen or key not in roles:raise ValueError("runtime identity mismatch")
            seen.add(key)
            declared=key in owners
            native=(key in m0_transfer) if mod=="M0" else i["stage"]=="T"
            if native!=declared:raise ValueError("transfer role/stage mismatch: "+key)
            if not declared:continue
            f=owners[key];row=rows[f]
            if mod=="M0":
                if f!="mm110-f01":raise ValueError("M0 transfer owner")
            elif key.split("-")[1]!=f[-3:]:
                raise ValueError("transfer family mismatch")
            if i.get("retired_from_new_attempts",False):
                row["retired"]+=1
                continue
            active.add(key);row["active"]+=1;row["active_ids"].append(key)
            row["representations"][roles[key]["representation"]]+=1
            if mod=="M1" and key not in m1_reserved:
                channel="GUIDED_ASSISTED";guided.add(key)
            elif i.get("coverage_only") is True:
                channel="COVERAGE_ONLY"
            elif mod=="M1":
                if i.get("slot")!="T":raise ValueError("reserved transfer slot mismatch")
                channel="RESERVED_AUTONOMOUS_CANDIDATE"
            else:
                channel="ROUTE_AUTONOMOUS_CANDIDATE"
            row["channels"][channel]+=1
            row["active_channels"][key]=channel
            autonomous=channel.endswith("AUTONOMOUS_CANDIDATE")
            if autonomous:
                row["autonomous_ids"].append(key)
                row["autonomous_representations"][roles[key]["representation"]]+=1
            try:
                sig=signature(mod,i)
                operation=str(sig[0])
                if f=="mm110-f21":
                    # F21's exact-signature key retains the family for collision
                    # screening. The review count needs the model form within it.
                    kind=sig[2][0]
                    if i.get("method")!="context-model" or kind not in ("cost","plans","perimeter","area","travel"):
                        raise ValueError("unknown F21 model form")
                    operation=kind
                elif f in ("mm110-f15","mm110-f16"):
                    method=i.get("method")
                    if method not in ("factor","square","formula"):
                        raise ValueError("unknown quadratic method")
                    operation=method
                row["task_operations"][operation]+=1
                if autonomous:row["autonomous_operations"][operation]+=1
            except (ValueError,ArithmeticError,TypeError,IndexError,KeyError):
                unresolved.append(key)
    if seen!=set(roles):raise ValueError("missing runtime item")
    exact=screen(runtime)
    collisions=[g for g in exact["same_operation_candidates"] if any(x["id"] in active for x in g)]
    counts=Counter()
    for row in rows.values():counts.update(row["channels"])
    eligible=sum(v for k,v in counts.items() if k.endswith("AUTONOMOUS_CANDIDATE"))
    return {"authority":"DIAGNOSTIC_ONLY_NO_PASS","registered_transfer":len(owners),
            "active_transfer":len(active),"retired_transfer":len(owners)-len(active),
            "channels":dict(counts),"autonomous_candidates":eligible,
            "families_with_autonomous_candidates":sum(any(k.endswith("AUTONOMOUS_CANDIDATE") for k in row["channels"]) for row in rows.values()),
            "exact_collision_candidates":collisions,"unresolved_ids":sorted(set(unresolved)|set(exact["unresolved_ids"])&active),
            "families":list(rows.values()),"accepted_curricular_units":None,
            "limitations":"Channel eligibility is conditional on actual unassisted first exposure and verified reasoning; exact signatures are not semantic originality or cognitive diversity certification."}

def native_transfer_inventory(manifest):
    from mm110_f01_session import ALL_TRANSFER
    return transfer_inventory(manifest,list(banks()),set(ALL_TRANSFER),{i["id"] for i in RESERVED})
