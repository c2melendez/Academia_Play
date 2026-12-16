"""Cross-course audit: inventory and literal stimulus separation, not certification.

No new PASS authority. Runtime banks are the source; manifest is reconciled.
Semantic equivalence, instructional quality and institutional coverage require
separate evidence, even if these checks pass.
"""
import json,sys,unittest
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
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
META={"retired_from_new_attempts","id","stage","slot","family","subskill","prompt","choices","correct_reason","expected","feedback","explanation","reasoning_prompt","coverage_only"}
def normalize(x):
    if isinstance(x,str):return "".join(x.split()).replace("−","-")
    if isinstance(x,list):return [normalize(a) for a in x]
    if isinstance(x,dict):return {k:normalize(v) for k,v in sorted(x.items())}
    return x
def fingerprint(i):
    fields={k:v for k,v in i.items() if k not in META}
    if not fields:raise ValueError("no stimulus")
    return json.dumps(normalize(fields),sort_keys=True,ensure_ascii=False)
from mm110_transfer_inventory import banks,transfer_inventory

def f28_native_cases(html):
    """One fail-closed extractor shared by both F28 exposure screens."""
    import re
    prefix="const feasibleCases=["
    if html.count(prefix)!=1:
        raise ValueError("missing or duplicate F28 case block")
    block=html.split(prefix,1)[1]
    if "\n];" not in block:
        raise ValueError("unterminated F28 case block")
    block=block.split("\n];",1)[0]
    rows=re.findall(r'kind:"(real|integer)",conn:"(AND|OR)",rels:(\[\[.*?\]\]),domain:"([^"]+)"',block)
    if not rows or len(rows)!=block.count('text:"'):
        raise ValueError("unmapped F28 native case")
    out=[]
    for kind,conn,raw,domain in rows:
        branches=json.loads(raw)
        if (len(branches)!=2 or any(len(b)!=3 or b[0] not in ("<","<=",">",">=")
                or type(b[1]) is not int or type(b[2]) is not int or b[2]<=0 for b in branches)):
            raise ValueError("invalid F28 rational branches")
        out.append((kind,conn,branches,domain))
    return out

# Macro receipt from native cross-course QA, not an acceptance ledger.
def macro_inventory(manifest, trace, support, probes, bridges, labs, runtime):
    def require(ok, message):
        if not ok:
            raise ValueError(message)
    def unique(rows, key):
        result={row[key]:row for row in rows}
        require(len(result)==len(rows),"duplicate "+key)
        return result
    objectives=unique(manifest["objectives"],"objective_id")
    course=unique(manifest["courses"],"course_id")["unah-mm110"]
    require(len(course["objective_ids"])==len(objectives) and set(course["objective_ids"])==set(objectives),"course objective coverage")
    modules=unique(manifest["modules"],"module_id")
    owner={}
    for mod,row in modules.items():
        for obj in row["objective_ids"]:
            require(obj in objectives and obj not in owner,"ambiguous module ownership")
            owner[obj]=mod
    require(set(owner)==set(objectives),"missing module ownership")
    maps=[unique(trace["families"],"objective_id"),unique(support["targets"],"design_objective"),
          unique(probes["groups"],"objective"),unique(bridges["groups"],"objective"),
          unique(labs["families"],"objective_id"),unique(manifest["routes"],"objective_id")]
    require(all(set(x)==set(objectives) for x in maps),"macro objective join gap")
    traced,supported,diagnosed,guided,lab,route=maps
    require(len(course["route_ids"])==len(route) and set(course["route_ids"])=={x["route_id"] for x in route.values()},"course route coverage")
    oracles=unique(manifest["oracles"],"oracle_id")
    scenario=unique(bridges["groups"]+bridges["supplements"],"family")
    grouped={x["family"]:{x["family"]} for x in guided.values()}
    for x in bridges["supplements"]:
        parent=x["parent_family"]
        require(parent in grouped,"orphan guided supplement")
        grouped[parent].add(x["family"])
    rows={mod:{"module":mod,"declared_state":m["status"],"objectives":0,"guided_scenarios":0,
               "support_links":0,"direct_probe_items":0,"lab_review_records":0,
               "diagnostic_oracle_links":0,"registered":Counter(),"active":Counter(),"retired":Counter()}
          for mod,m in modules.items()}
    for obj,mod in owner.items():
        row=rows[mod]; family=guided[obj]["family"]
        require(lab[obj]["family"]==family and lab[obj]["module_id"]==mod and
                traced[obj]["module_id"]==mod and supported[obj]["module_id"]==mod and
                diagnosed[obj]["id"]==family and supported[obj]["target"]==family,"objective/family/module drift")
        require(len(lab[obj]["scenario_ids"])==len(grouped[family]) and set(lab[obj]["scenario_ids"])==grouped[family],"lab scenario coverage drift")
        row["objectives"]+=1
        row["guided_scenarios"]+=len(grouped[family])
        row["support_links"]+=len(supported[obj]["supports"])
        row["direct_probe_items"]+=sum(len(c["items"]) for c in diagnosed[obj]["components"])
        row["lab_review_records"]+=lab[obj]["status"]=="REVIEW_REQUIRED"
        diagnostic=route[obj].get("diagnostic_oracle_id")
        if diagnostic:
            require(diagnostic in oracles,"unknown diagnostic oracle")
            row["diagnostic_oracle_links"]+=1
    registered={}
    for activity in manifest["activities"]:
        owners={owner[x] for x in activity["objective_ids"]}
        require(len(owners)==1,"ambiguous activity module")
        mod=next(iter(owners))
        for v in activity["variants"]:
            item=v["item_id"];role=v["role"]
            require(item not in registered and role in {"PRACTICE","TRANSFER","EXAM"},"duplicate/unknown bank role")
            registered[item]=(mod,role)
            rows[mod]["registered"][role]+=1
    seen=set()
    for mod,pool in runtime:
        for item in pool:
            key=item["id"]
            require(key in registered and key not in seen and registered[key][0]==mod,"runtime bank identity drift")
            role=registered[key][1]
            require((item["stage"]=="E")==(role=="EXAM"),"runtime exam role drift")
            retired=item.get("retired_from_new_attempts",False)
            require(type(retired) is bool,"invalid retirement flag")
            rows[mod]["retired" if retired else "active"][role]+=1
            seen.add(key)
    require(seen==set(registered),"missing runtime item")
    for row in rows.values():
        require(row["registered"]==row["active"]+row["retired"],"bank conservation mismatch")
    return {"authority":"OBSERVATION_ONLY_NO_GATE_PROMOTION","course":"unah-mm110",
            "course_review_status":course["review_status"],"scope":"CURRENT_DESIGN_INVENTORY_NOT_OFFICIAL_SYLLABUS",
            "contractual_course_denominator":None,"accepted_curricular_units":None,"portfolio_denominator":None,
            "modules":list(rows.values()),"objectives_inventoried":len(objectives),"scenarios_inventoried":len(scenario),
            "registered":len(registered),"active":sum(sum(x["active"].values()) for x in rows.values()),
            "retired":sum(sum(x["retired"].values()) for x in rows.values()),
            "active_exam":sum(x["active"]["EXAM"] for x in rows.values()),
            "diagnostic_oracle_links":sum(x["diagnostic_oracle_links"] for x in rows.values()),
            "limitations":"No semantic originality, local gate, teacher, empirical or deployment acceptance inferred."}

def depth_inventory(manifest, scope, batches):
    """Initial bibliographic coverage is not accepted curricular depth."""
    def require(ok,message):
        if not ok:raise ValueError(message)
    objectives={r["objective_id"] for r in manifest["objectives"]}
    require(scope["course_id"]=="unah-mm110" and scope["authority"]=="ADVISORY_ONLY_NO_SCOPE_CHANGE"
            and scope["official_denominator"]=="UNKNOWN","scope authority changed; reconcile local approval")
    families={r["objective_id"]:r for r in scope["families"]}
    require(len(families)==len(scope["families"]) and set(families)==objectives,"depth scope objective drift")
    policy=scope["depth_policy"]
    require(policy["authority"]=="OWNER_PEDAGOGICAL_POLICY_NO_GATE_PROMOTION"
            and policy["section_body_review_required"] is True
            and policy["scope_change_requires_existing_approval"] is True
            and policy["depth_ambiguity_alone_requires_approval"] is False
            and set(policy["classification"])=={"NUCLEO","ENRIQUECIMIENTO","NUEVO_ALCANCE"},
            "depth policy authority mismatch")
    book=policy["primary_text"];books={r["id"]:r for r in scope["books"]}
    require(book["available_book_id"] in books and policy["support_text"]["book_id"] in books,
            "unknown bibliographic source")
    require(book["assigned_edition"]==book["available_edition"] or
            book["edition_relationship"]=="COMPARATIVE_PROXY_NOT_VERIFIED_EQUIVALENT",
            "unverified edition equivalence")
    reviewed={}
    for batch in batches:
        require(batch["course_id"]=="unah-mm110" and batch["authority"]=="INITIAL_BODY_REVIEW_NO_GATE_PROMOTION"
                and batch["schema_version"]==1,"unsupported depth receipt")
        for row in batch["families"]:
            obj="mm110-"+row["family"].lower()
            require(obj in families and obj not in reviewed and families[obj]["module_id"] in batch["module_batch"],
                    "unknown, duplicate or misplaced depth family")
            require(all(isinstance(row.get(k),str) and row[k].strip() for k in ("anchors","finding","status")),
                    "depth receipt without section evidence")
            reviewed[obj]=row["status"]
    from collections import Counter
    return {"authority":"OBSERVATION_ONLY_NO_GATE_PROMOTION","design_families":len(families),
            "initial_body_review_minimum":len(reviewed),"initial_review_unobserved":len(families)-len(reviewed),
            "observed_statuses":dict(Counter(reviewed.values())),"full_depth_accepted":None,
            "official_denominator":None,"assigned_edition":book["assigned_edition"],
            "available_edition":book["available_edition"],"edition_relationship":book["edition_relationship"],
            "scope_change_requires_existing_approval":True,"same_scope_depth_requires_new_approval":False,
            "limitations":"Initial section receipts only; continuity prose and DONE_LOCAL do not certify depth."}


def macro_inputs():
    directory=ROOT/"docs/mm110"
    names=("MANIFEST","DESIGN_TRACE","PREREQUISITE_SUPPORT","DIRECT_PROBES","GUIDED_BRIDGES","LAB_APPLICABILITY")
    return [json.loads((directory/("MM110_"+n+".json")).read_text(encoding="utf8")) for n in names]

class MacroInventoryAudit(unittest.TestCase):
    def test_current_course_macro_inventory(self):
        import subprocess
        r=macro_inventory(*macro_inputs(),list(banks()))
        self.assertEqual(r["registered"],r["active"]+r["retired"])
        self.assertEqual(r["objectives_inventoried"],sum(x["objectives"] for x in r["modules"]))
        self.assertIsNone(r["accepted_curricular_units"])
        self.assertIsNone(r["contractual_course_denominator"])
        directory=ROOT/"docs/mm110"
        scope=json.loads((directory/"MM110_P11_SCOPE_RECONCILIATION.json").read_text(encoding="utf8"))
        batches=[json.loads(p.read_text(encoding="utf8")) for p in sorted(directory.glob("MM110_P11_DEPTH_*.json"))]
        r["bibliographic_depth"]=depth_inventory(macro_inputs()[0],scope,batches)
        self.assertIsNone(r["bibliographic_depth"]["full_depth_accepted"])
        r["checkout"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        print("STEM_UNI_MACRO "+json.dumps(r,ensure_ascii=False),flush=True)

    def test_depth_receipt_preserves_scope_and_edition_authority(self):
        from copy import deepcopy
        directory=ROOT/"docs/mm110"
        manifest=macro_inputs()[0]
        scope=json.loads((directory/"MM110_P11_SCOPE_RECONCILIATION.json").read_text(encoding="utf8"))
        batch=json.loads((directory/"MM110_P11_DEPTH_M0_M1.json").read_text(encoding="utf8"))
        result=depth_inventory(manifest,scope,[batch])
        self.assertEqual(result["initial_body_review_minimum"],len(batch["families"]))
        self.assertEqual(result["design_families"],len(manifest["objectives"]))
        self.assertIsNone(result["full_depth_accepted"])
        for mutate in (lambda x:x["depth_policy"].update(scope_change_requires_existing_approval=False),
                       lambda x:x["depth_policy"]["primary_text"].update(edition_relationship="EXACT"),
                       lambda x:x["families"].pop(),lambda x:x.update(official_denominator=67)):
            changed=deepcopy(scope);mutate(changed)
            with self.assertRaises(ValueError):depth_inventory(manifest,changed,[batch])
        for mutate in (lambda x:x["families"].append(deepcopy(x["families"][0])),
                       lambda x:x["families"][0].update(anchors=""),
                       lambda x:x.update(authority="PASS")):
            changed=deepcopy(batch);mutate(changed)
            with self.assertRaises(ValueError):depth_inventory(manifest,scope,[changed])

    def test_macro_rejects_missing_and_duplicate_evidence(self):
        from copy import deepcopy
        original=macro_inputs();runtime=list(banks())
        for mutate in (lambda x:x[1]["families"].pop(),
                       lambda x:x[2]["targets"].append(x[2]["targets"][0]),
                       lambda x:x[4]["supplements"][0].update(parent_family="UNKNOWN"),
                       lambda x:x[5]["families"][0]["scenario_ids"].clear(),
                       lambda x:x[0]["modules"][1]["objective_ids"].append(x[0]["modules"][0]["objective_ids"][0])):
            docs=deepcopy(original);mutate(docs)
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                macro_inventory(*docs,runtime)
        with self.assertRaisesRegex(ValueError,"missing runtime item"):
            macro_inventory(*original,[(m,p[1:] if m=="M0" else p) for m,p in runtime])

class CrossCourseAudit(unittest.TestCase):
    def test_runtime_global_ids_and_reservation(self):
        m=json.loads((ROOT/"docs/mm110/MM110_MANIFEST.json").read_text(encoding="utf8"))
        obj={o["objective_id"] for o in m["objectives"]}
        self.assertEqual(obj,{r["objective_id"] for r in m["routes"]})
        ids=[v["item_id"] for a in m["activities"] for v in a["variants"]]
        actual=[i for _,pool in banks() for i in pool]
        self.assertEqual(len(actual),len({i["id"] for i in actual}))
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(set(ids),{i["id"] for i in actual})
        exam={v["item_id"] for a in m["activities"] for v in a["variants"] if v["role"]=="EXAM"}
        practice={i for a in m["activities"] for mode,items in a["mode_item_ids"].items() if mode!="exam_preparation" for i in items}
        self.assertEqual(exam,{i["id"] for i in actual if i["stage"]=="E"})
        self.assertFalse(exam&practice)
        self.assertEqual(set(ids),exam|practice)
        print("MM110_GLOBAL_INVENTORY",len(obj),len(ids),len(exam),flush=True)
    def test_literal_stimulus_separation_and_coverage_floor(self):
        # Literal fingerprints are an inexpensive negative screen, not a
        # mathematical/semantic duplicate detector. Report all groups, including
        # non-exam reuse, rather than claiming uniqueness from IDs.
        cross=defaultdict(list)
        report={}
        for module,pool in banks():
            groups=defaultdict(list)
            for i in pool:
                key=fingerprint(i)
                groups[key].append(i)
                cross[key].append((module,i["id"],i["stage"]))
            collisions=[a for a in groups.values() if len(a)>1]
            exam_leaks=[[i["id"] for i in a] for a in collisions if any(i["stage"]=="E" for i in a) and any(i["stage"]!="E" for i in a)]
            self.assertFalse(exam_leaks,(module,exam_leaks))
            skills=defaultdict(set)
            for i in pool:
                skill=SUBSKILLS.get(i["id"]) if module=="M2" else i.get("subskill")
                if skill and i["stage"] in ("C1","C2"):
                    skills[(i["id"].split("-")[1],skill)].add(fingerprint(i))
            under=[k for k,v in skills.items() if len(v)<2]
            if module in ("M5","M6","M7","M8","M9"):self.assertFalse(under,(module,under))
            report[module]={"items":len(pool),"literal_collision_groups":len(collisions),"registered_skills":len(skills),"under_two_literal_variants":under}
        across=[a for a in cross.values() if len({i[0] for i in a})>1]
        print("MM110_LITERAL_AUDIT",json.dumps({"modules":report,"cross_module_collision_groups":across},ensure_ascii=False),flush=True)

class ExactStimulusAudit(unittest.TestCase):
    def test_exact_signature_preserves_domain_and_task(self):
        from mm110_semantic_screen import rational_key,signature
        self.assertEqual(rational_key("(x^2-9)/(x-3)"),rational_key("(x+3)*(x-3)/(x-3)"))
        self.assertNotEqual(rational_key("(x^2-9)/(x-3)"),rational_key("x+3"))
        self.assertNotEqual(rational_key("x/x"),rational_key("(x-1)/(x-1)"))
        self.assertEqual(rational_key("2/(2x-2)"),rational_key("1/(x-1)"))
        self.assertEqual(rational_key("x^-2"),rational_key("1/x^2"))
        self.assertEqual(rational_key("(x+1)^2"),rational_key("x^2+2x+1"))
        self.assertNotEqual(signature("M1",{"id":"m1-f02-a","operation":"degree","arguments":["x+1"]}),
                            signature("M1",{"id":"m1-f02-a","operation":"coefficient","arguments":["x+1",1]}))
        for op in ("distance","slope"):
            self.assertNotEqual(signature("M5",{"id":"m5-f30-a","operation":op,"stimulus":"1,2|3,4"}),
                                signature("M5",{"id":"m5-f30-b","operation":op,"stimulus":"3,4|1,2"}))
        self.assertEqual(signature("M5",{"id":"m5-f31-a","operation":"midpoint","stimulus":"1,2|3,4"}),
                         signature("M5",{"id":"m5-f31-b","operation":"midpoint","stimulus":"3,4|1,2"}))

    def test_extended_exact_contracts_keep_domain_units_and_order(self):
        from mm110_semantic_screen import signature,relation
        self.assertEqual(relation("2*x+1<=3"),relation("1+x+x≤3"))
        self.assertNotEqual(relation("abs(x)<2"),relation("x<2"))
        self.assertNotEqual(relation("(x^2-1)/(x-1)>0"),relation("x+1>0"))
        def key(m,op,s):return signature(m,{"id":m.lower()+"-f99-a","operation":op,"stimulus":s})
        self.assertEqual(key("M5","line_slope","2,3|2/4"),key("M5","line_slope","2,3|1/2"))
        self.assertNotEqual(key("M5","linear_context","2,8|6,20|2,6|5|min|L"),
                            key("M5","linear_context","2,8|6,20|2,6|5|h|L"))
        self.assertNotEqual(key("M6","projection","[0,3]|1|0"),key("M6","projection","[0,3)|1|0"))
        self.assertEqual(key("M7","residue","(x+1)^2|2"),key("M7","residue","x^2+2x+1|2"))
        self.assertNotEqual(key("M7","rational_structure","x-1|x-1;x-1"),key("M7","rational_structure","x-1|x-1"))
        self.assertNotEqual(key("M8","verify_branch","1,2,0|[2,5]|+|[0,9]"),
                            key("M8","verify_branch","1,2,0|[2,5]|-|[0,9]"))
        self.assertEqual(key("M9","log_domain","2|x^2+x-2"),key("M9","log_domain","2|(x-1)*(x+2)"))
        self.assertNotEqual(key("M9","log_domain","2|x"),key("M9","log_domain","3|x"))

    def test_reviewed_m0_models_and_radical_domains(self):
        from mm110_semantic_screen import M0_INPUTS,signature,radical_value_key
        from mm110_f01_oracle import normalize
        self.assertEqual(set(M0_INPUTS),{i.item_id for i in F01})
        self.assertEqual({"f01-exam-context-b"},{i.item_id for i in F01 if i.retired_from_new_attempts})
        for i in F01:
            op,expr,*rest=M0_INPUTS[i.item_id]
            self.assertEqual(normalize(expr),normalize(i.expected),i.item_id)
        self.assertEqual(signature("M0",{"id":"f01-exam-context-b"}),
                         signature("M0",{"id":"f01-transfer-balance"}))
        self.assertNotEqual(signature("M0",{"id":"f01-exam-context-c"}),
                            signature("M0",{"id":"f01-transfer-balance"}))
        self.assertEqual(radical_value_key("sqrt(8)"),radical_value_key("2*sqrt(2)"))
        self.assertNotEqual(radical_value_key("(-16)^(3/4)"),radical_value_key("(-81)^(1/2)"))
        def key(op,args):
            return signature("M2",{"id":"m2-f12-test","operation":op,"oracle_args":args})
        self.assertEqual(key("radical_abs",["x-3"]),key("radical_abs",["3-x"]))
        self.assertNotEqual(key("radical_domain",["x-3"]),key("radical_domain",["3-x"]))
        a={"id":"m8-f53-test","operation":"decompose","stimulus":"(x+1)^2|[0,3]"}
        self.assertNotEqual(signature("M8",a),signature("M8",{**a,"stimulus":"x^2+2x+1|[0,3)"}))

    def test_whole_course_exact_screen_and_repaired_exposure(self):
        from mm110_semantic_screen import screen
        result=screen(banks())
        rows=result["modules"]
        self.assertEqual(1395,sum(x["registered"] for x in rows.values()))
        self.assertEqual(1284,sum(x.get("active",0) for x in rows.values()))
        self.assertEqual(111,sum(x.get("historical",0) for x in rows.values()))
        self.assertEqual(1284,sum(x.get("normalized",0)+x.get("unresolved",0) for x in rows.values()))
        self.assertEqual(len(result["unresolved_ids"]),sum(x.get("unresolved",0) for x in rows.values()))
        self.assertEqual(206,rows["M1"]["registered"])
        self.assertEqual(204,rows["M1"]["normalized"])
        self.assertEqual(1284,sum(x.get("normalized",0) for x in rows.values()),result["unresolved_ids"])
        old={"m1-f02-reserve-c1-7","m1-f02-reserve-t-5"}
        new={"m1-f02-reserve-c1-8","m1-f02-reserve-t-8"}
        candidates={i["id"] for g in result["cross_module_input_reuse"] for i in g}
        self.assertFalse((old|new)&candidates)
        # All M1 zero-degree stimuli are intentionally different procedures:
        # monomial cancellation, subtract equal binomials, and expand identity.
        # Review candidate, not a general semantic PASS.
        zero={"m1-f02-e-6","m1-f02-reserve-c1-2","m1-f02-reserve-c1-4"}
        self.assertTrue(any(zero <= {i["id"] for i in g} for g in result["cross_role_candidates"]))
        self.assertFalse(any("m7-f45-e-3" in {i["id"] for i in g} for g in result["cross_role_candidates"]))
        print("MM110_EXACT_STIMULUS_SCREEN",json.dumps(result,ensure_ascii=False),flush=True)

    def test_cross_layer_exam_retirement(self):
        from mm110_m3_f14 import Store as M3Store
        from mm110_m3_cumulative import Cumulative as M3Cumulative
        from mm110_m7_store import Store as M7Store
        from mm110_m7_cumulative import Cumulative as M7Cumulative
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"retirement.sqlite"
            for store, cumulative, family, old, new in (
                (M3Store,M3Cumulative,"F18","m3-f18-e-2","m3-f18-e-4"),
                (M3Store,M3Cumulative,"F20","m3-f20-e-3","m3-f20-e-4"),
                (M7Store,M7Cumulative,"F49","m7-f49-e-2","m7-f49-e-4"),
            ):
                s=store(path,family)
                self.assertIn(old,s.index)
                self.assertTrue(s.index[old]["retired_from_new_attempts"])
                active={i["id"] for i in s.bank if i["stage"]=="E"}
                self.assertEqual(3,len(active))
                self.assertNotIn(old,active)
                self.assertIn(new,active)
                self.assertEqual(active,{i["id"] for i in cumulative.pools[family] if i["stage"]=="E"})
                self.assertIn(old,cumulative.index)

    def test_f20_independent_absolute_stimuli_and_preserved_history(self):
        from mm110_semantic_screen import side
        from mm110_m3_f14 import Store,assess
        from tempfile import TemporaryDirectory
        docs=ROOT/"docs/mm110"
        guides=json.loads((docs/"MM110_GUIDED_BRIDGES.json").read_text(encoding="utf8"))
        probes=json.loads((docs/"MM110_DIRECT_PROBES.json").read_text(encoding="utf8"))
        def key(eq):
            return tuple(side(s) for s in eq.split("="))
        exposed=set()
        def walk(node):
            if isinstance(node,list):
                if len(node)==4 and node[0]=="absolute_solutions":
                    _,a,b,c=node
                    exposed.add(key(f"abs({a}*x+({b}))={c}"))
                else:
                    for child in node:walk(child)
            elif isinstance(node,dict):
                for child in node.values():walk(child)
        for guide in guides["groups"]+guides["supplements"]:
            if guide.get("parent_family",guide["family"])=="F20":walk(guide)
        for group in probes["groups"]:
            if group["id"]=="F20":walk(group)
        # Base guide encodes its two roots with arithmetic rather than the
        # absolute_solutions AST. Transcribe the two visible equations exactly.
        exposed.update(map(key,("abs(x-3)=5","abs(x+2)=6")))
        historical=next(i for i in M3["F20"] if i["id"]=="m3-f20-c2-2")
        self.assertIn(key(historical["expression"]),exposed)
        active=[i for i in M3["F20"] if not i.get("retired_from_new_attempts") and i["stage"] in ("C1","C2","T","E")]
        self.assertFalse([(i["id"],i["expression"]) for i in active if key(i["expression"]) in exposed])
        with TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/"f20.sqlite","F20")
            self.assertIn(historical["id"],s.index)
            self.assertNotIn(historical["id"],{i["id"] for i in s.bank})
            self.assertTrue(assess(historical["id"],"5x+15;5x+15","-3",1)["accepted"])
            self.assertTrue(assess("m3-f20-c2-5","11x+55;11x+55","-5",1)["accepted"])
            self.assertEqual(3,sum(i["subskill"]=="Distancia cero" for i in s.bank))

    def test_m3_typed_equation_independence_from_guided_and_probes(self):
        # Compare original equation inputs, not merely coincident solution sets.
        # Keep domain restrictions and radical/absolute wrappers, and both sides
        # of linear equations (identities are not all the same exercise).
        from mm110_semantic_screen import side,polynomial
        from mm110_f01_oracle import normalize,add
        folder=Path(__file__).resolve().parents[1]/"docs/mm110"
        bridges=json.loads((folder/"MM110_GUIDED_BRIDGES.json").read_text(encoding="utf8"))
        probes=json.loads((folder/"MM110_DIRECT_PROBES.json").read_text(encoding="utf8"))
        def key(op,left,right):
            if op in ("quadratic","biquadratic_solutions"):
                return (op,polynomial(add(normalize(left),normalize(right),-1)))
            return (op,side(left),side(right))
        def linear(a,b):return str(a)+"*x+("+str(b)+")"
        def typed(e):
            if not isinstance(e,list) or not e:return None
            op,*v=e
            if op=="linear_solutions":return key(op,linear(*v[:2]),linear(*v[2:]))
            if op=="quadratic":return key(op,str(v[0])+"*x^2+"+linear(*v[1:]),"0")
            if op=="biquadratic_solutions":return key(op,str(v[0])+"*x^4+"+str(v[1])+"*x^2+("+str(v[2])+")","0")
            if op=="rational_solutions":return key(op,*v)
            if op=="radical_solutions":return key(op,"sqrt("+linear(*v[:2])+")",linear(*v[2:]))
            if op=="absolute_solutions":return key(op,"abs("+linear(*v[:2])+")",str(v[2]))
            return None
        supported={"F14":"linear_solutions","F15":"quadratic","F16":"quadratic",
                   "F17":"rational_solutions","F18":"biquadratic_solutions",
                   "F19":"radical_solutions","F20":"absolute_solutions"}
        exposed=defaultdict(set)
        for g in bridges["groups"]+bridges["supplements"]:
            if g["family"].split("-")[0] not in supported:continue
            for e in [g["prediction"],g["withdrawal"],*g["rows"]]:
                k=typed(e["expr"])
                if k is not None:exposed[k].add(g["family"])
            if g["family"]=="F19":
                # The base withdrawal uses nonnegative_roots to encode this
                # explicitly displayed radical equation, not an arbitrary square.
                self.assertEqual(["nonnegative_roots",1,-1,-6],g["withdrawal"]["expr"])
                exposed[key("radical_solutions","sqrt(x+6)","x")].add("F19")
        for g in probes["groups"]:
            if g["id"] not in supported:continue
            for c in g["components"]:
                for i in c["items"]:
                    if not i["args"]:continue
                    k=typed(i["args"][0])
                    if k is not None:exposed[k].add(i["id"])
        collisions=[];historical=[];compared=0
        for f,op in supported.items():
            for i in M3[f]:
                left,right=i["expression"].split("=")
                # Other higher-degree factorization problems are not a
                # bicuadratic contract; keep only even degree 4 here.
                if f=="F18":
                    powers=set(normalize(left))|set(normalize(right))
                    if max(powers,default=0)!=4 or powers-{0,2,4}:continue
                k=key(op,left,right);compared+=not i.get("retired_from_new_attempts",False)
                if k in exposed:
                    record=(i["id"],sorted(exposed[k]))
                    (historical if i.get("retired_from_new_attempts") else collisions).append(record)
        self.assertGreater(compared,90)
        self.assertFalse(collisions,collisions)
        self.assertTrue({"m3-f18-e-2","m3-f20-e-3","m3-f20-c2-2"} <= {i for i,_ in historical},historical)
        print("MM110_M3_TYPED_EXPOSURE",json.dumps({"active_compared":compared,"distinct_exposed_equations":len(exposed),"retired_matches":historical},ensure_ascii=False),flush=True)


    def test_f20_scaled_distance_equivalence(self):
        from mm110_f01_oracle import normalize
        from fractions import Fraction
        from mm110_m3_f14 import Store,assess
        from tempfile import TemporaryDirectory
        import re
        docs=ROOT/"docs/mm110"
        guides=json.loads((docs/"MM110_GUIDED_BRIDGES.json").read_text(encoding="utf8"))
        probes=json.loads((docs/"MM110_DIRECT_PROBES.json").read_text(encoding="utf8"))
        # Nonzero affine coefficient: divide distance equation by its
        # absolute scale. Negative radius retains its signed model rather
        # than collapsing every impossible question into one answer.
        def key(a,b,c):
            a,b,c=map(Fraction,(a,b,c))
            return (-b/a,c/abs(a))
        def equation(eq):
            inner,rhs=re.fullmatch(r"abs\((.*)\)=(.*)",eq).groups()
            co=normalize(inner);c=normalize(rhs)
            self.assertLessEqual(set(co),{0,1})
            self.assertLessEqual(set(c),{0})
            return key(co[1],co.get(0,0),c.get(0,0))
        exposed={key(1,-3,5),key(1,2,6)}
        def walk(node):
            if isinstance(node,list):
                if len(node)==4 and node[0]=="absolute_solutions":
                    exposed.add(key(*node[1:]))
                else:
                    for child in node:walk(child)
            elif isinstance(node,dict):
                for child in node.values():walk(child)
        for g in guides["groups"]+guides["supplements"]:
            if g.get("parent_family",g["family"])=="F20":walk(g)
        for g in probes["groups"]:
            if g["id"]=="F20":walk(g)
        historical=next(i for i in M3["F20"] if i["id"]=="m3-f20-c2-1")
        self.assertEqual(equation(historical["expression"]),key(5,-15,0))
        self.assertIn(equation(historical["expression"]),exposed)
        active=[i for i in M3["F20"] if not i.get("retired_from_new_attempts") and i["stage"] in ("C1","C2","T","E")]
        self.assertFalse([(i["id"],i["expression"]) for i in active if equation(i["expression"]) in exposed])
        with TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/"f20-scaled.sqlite","F20")
            self.assertIn(historical["id"],s.index)
            self.assertNotIn(historical["id"],{i["id"] for i in s.bank})
            self.assertTrue(assess(historical["id"],"4x-12;4x-12","3",0)["accepted"])
            self.assertTrue(assess("m3-f20-c2-6","6x-11;6x-11","11/6",0)["accepted"])
            self.assertEqual(3,sum(i["subskill"]=="Distancia cero" for i in s.bank))

    def test_m4_typed_inequality_exposure(self):
        """Compare exact mathematical inputs, not only answer sets.
        Affine comparisons normalize nonconstant scale and orientation;
        degenerate propositions retain their operands. Rational sign keys
        retain exclusions, and absolute values retain center/radius.
        """
        import re
        from fractions import Fraction as Q
        from mm110_f01_oracle import normalize,add
        from mm110_semantic_screen import rational_key,polynomial
        from mm110_interval_checks import parse
        from mm110_m4_f22 import Store,assess
        from mm110_m4_cumulative import Cumulative
        from tempfile import TemporaryDirectory
        docs=ROOT/"docs/mm110"
        guides=json.loads((docs/"MM110_GUIDED_BRIDGES.json").read_text(encoding="utf8"))
        probes=json.loads((docs/"MM110_DIRECT_PROBES.json").read_text(encoding="utf8"))
        flip={">":"<","<":">",">=":"<=","<=":">="}
        def affine(a,b,rel):
            a,b=Q(a),Q(b)
            if not a:return ("affine_constant",b,rel)
            return ("affine",-b/a,rel if a>0 else flip[rel])
        def absolute(a,b,c,rel):
            a,b,c=Q(a),Q(b),Q(c)
            return ("absolute",-b/a,c/abs(a),rel)
        def rational(expr,rel):
            # Canonical positive scaling preserves signs, roots and holes.
            n,d,ex=rational_key(expr)
            scale=abs(n[-1][1]) if n else Q(1)
            return ("sign",tuple((k,v/scale) for k,v in n),d,ex,rel)
        def relkey(expr,kind):
            left,rel,right=re.split(r"(<=|>=|<|>)",expr)
            if kind=="absolute_inequality":
                p=normalize(left.removeprefix("abs(").removesuffix(")"))
                c=normalize(right)
                return absolute(p[1],p.get(0,0),c.get(0,0),rel)
            if kind=="affine_inequality":
                p=add(normalize(left),normalize(right),-1)
                return affine(p.get(1,0),p.get(0,0),rel)
            return rational("("+left+")-("+right+")",rel)
        def setkey(op,x,y=None):
            if op in ("intersection","union"):return (op,frozenset((parse(x),parse(y))))
            return (op,parse(x))
        def typed(e):
            if not isinstance(e,list) or not e:return None
            op,*v=e
            if op=="affine":return affine(*v)
            if op=="absolute_inequality":return absolute(*v)
            if op=="rational_inequality":return rational(*v)
            if op in ("intersection","union") and len(v)==2 and all(isinstance(x,str) for x in v):
                return setkey(op,*v)
            if op=="sign_regions":
                roots,scale,rel=v
                n=[str(scale)];d=["1"]
                for x,i,j in roots:
                    n += ["(x-("+str(x)+"))"]*i
                    d += ["(x-("+str(x)+"))"]*j
                return rational("("+"*".join(n)+")/("+"*".join(d)+")",rel)
            return None
        exposed=defaultdict(set)
        def remember(f,e,source):
            k=typed(e)
            if k is not None:exposed[(f,k)].add(source)
        for g in guides["groups"]+guides["supplements"]:
            f=g.get("parent_family",g["family"])
            if f not in ("F22","F23","F25","F26","F27"):continue
            for e in [g["prediction"],g["withdrawal"],*g["rows"]]:
                remember(f,e["expr"],g["family"])
        for g in probes["groups"]:
            if g["id"] not in ("F22","F23","F25","F26","F27"):continue
            for c in g["components"]:
                for i in c["items"]:
                    if i["args"]:remember(g["id"],i["args"][0],i["id"])
        # Visible originals whose guided AST encodes only a partial calculation.
        for f,op,expr in [("F23","affine_inequality","-3x+6<=0"),
                          ("F27","absolute_inequality","abs(x-2)<3"),
                          ("F27","absolute_inequality","abs(x+1)>=4")]:
            exposed[(f,relkey(expr,op))].add(f+":visible")
        active=[];historical=[];compared=0
        for f in ("F22","F23","F25","F26","F27"):
            for i in M4[f]:
                if i["stage"] not in ("C1","C2","T","E"):continue
                op=i["operation"]
                k=setkey(op,i["left"],i.get("right")) if f=="F22" else relkey(i["expression"],op)
                # Constant affine propositions are not collapsed to R/vacio:
                # they can exercise distinct cancellation mechanisms.
                if k[0]=="affine_constant":continue
                compared+=not i.get("retired_from_new_attempts",False)
                if (f,k) in exposed:
                    rec=(i["id"],sorted(exposed[(f,k)]))
                    (historical if i.get("retired_from_new_attempts") else active).append(rec)
        self.assertGreater(compared,55)
        self.assertFalse(active,active)
        self.assertTrue({"m4-f23-e-2","m4-f27-c1-3"} <= {i for i,_ in historical},historical)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"m4.sqlite"
            for f,old,new in [("F23","m4-f23-e-2","m4-f23-e-4"),("F27","m4-f27-c1-3","m4-f27-c1-5")]:
                s=Store(path,f)
                self.assertIn(old,s.index)
                self.assertNotIn(old,{i["id"] for i in s.bank})
                self.assertIn(new,{i["id"] for i in s.bank})
                for ident in (old,new):
                    i=s.index[ident];p,z=i["expected"]
                    self.assertTrue(assess(ident,z,i["correct_reason"],p)["accepted"])
            self.assertIn("m4-f23-e-2",Cumulative.index)
            self.assertNotIn("m4-f23-e-2",{i["id"] for i in Cumulative.pools["F23"]})
            self.assertEqual(3,sum(i["stage"]=="E" for i in Cumulative.pools["F23"]))
        print("MM110_M4_TYPED_EXPOSURE",json.dumps({"active_compared":compared,"exposed_keys":len(exposed),"retired_matches":historical},ensure_ascii=False),flush=True)

    def test_m4_compound_and_contextual_exposure(self):
        """Preserve both branches and connective; compare budget thresholds
        conservatively, even where the full economic models differ.
        This is a transfer-risk screen, not an assertion of identical texts.
        """
        import re
        from fractions import Fraction as Q
        from mm110_f01_oracle import normalize,add
        from mm110_interval_checks import parse,Interval
        from mm110_m4_f22 import Store,assess
        from mm110_m4_cumulative import Cumulative
        from tempfile import TemporaryDirectory
        docs=ROOT/"docs/mm110"
        guides=json.loads((docs/"MM110_GUIDED_BRIDGES.json").read_text(encoding="utf8"))
        probes=json.loads((docs/"MM110_DIRECT_PROBES.json").read_text(encoding="utf8"))
        flip={">":"<","<":">",">=":"<=","<=":">="}
        def branch(a,b,rel):
            a,b=Q(a),Q(b)
            if not a:return ("constant",b,rel)
            x=-b/a
            if a<0:rel=flip[rel]
            return ("set",(Interval(x,None,rel==">=",False),)) if rel.startswith(">") else ("set",(Interval(None,x,False,rel=="<="),))
        def affine(expr):
            l,rel,r=re.split(r"(<=|>=|<|>)",expr)
            p=add(normalize(l),normalize(r),-1)
            return branch(p.get(1,0),p.get(0,0),rel)
        def ast_branch(e):
            if isinstance(e,str):return ("set",parse(e))
            if isinstance(e,list) and len(e)==4 and e[0]=="affine":return branch(*e[1:])
            return None
        def composite(op,l,r):
            return (op,frozenset((l,r)))
        exposed_compound=defaultdict(set);exposed_budget=defaultdict(set);exposed_tolerance=defaultdict(set)
        def exact(e):
            if isinstance(e,(int,str)):return Q(e)
            op,a,b=e
            if op=="-":return exact(a)-exact(b)
            if op=="/":return exact(a)/exact(b)
            raise ValueError("unsupported budget arithmetic")
        def walk(e,f,source):
            if isinstance(e,list):
                if e and f=="F24" and e[0] in ("intersection","union") and len(e)==3:
                    a,b=map(ast_branch,e[1:])
                    if a is not None and b is not None:exposed_compound[composite(e[0],a,b)].add(source)
                if e and f=="F28":
                    if e[0]=="integer_capacity" and len(e)==5:
                        _,budget,fixed,rate,strict=e
                        exposed_budget[((Q(budget)-Q(fixed))/Q(rate),"<" if strict else "<=")].add(source)
                    elif e[0]=="floor" and len(e)==2:
                        exposed_budget[(exact(e[1]),"<=")].add(source)
                    elif e[0]=="absolute_inequality" and len(e)==5:
                        _,a,b,c,rel=e
                        exposed_tolerance[(-Q(b)/Q(a),Q(c)/abs(Q(a)),rel)].add(source)
                for child in e:walk(child,f,source)
            elif isinstance(e,dict):
                for child in e.values():walk(child,f,source)
        for g in guides["groups"]+guides["supplements"]:
            f=g.get("parent_family",g["family"])
            if f in ("F24","F28"):walk(g,f,g["family"])
        for g in probes["groups"]:
            if g["id"] in ("F24","F28"):
                for c in g["components"]:
                    for i in c["items"]:walk(i["args"],g["id"],i["id"])
        # Native formative models are not in the guided/probe JSON.
        # Preserve the full pair and connective; deliberately ignore units
        # and domain for this conservative exposure screen.
        exposed_context_pairs=defaultdict(set)
        exposed_single=defaultdict(set)
        html=(ROOT/"pilot/mm110_m4_f22.html").read_text(encoding="utf8")
        cases=f28_native_cases(html)
        self.assertEqual(5,len(cases))
        native_keys=[]
        for n,(_,conn,rels,_) in enumerate(cases):
            left,right=rels
            def native_branch(row):
                rel,num,den=row
                return branch(den,-num,rel)
            key=composite("intersection" if conn=="AND" else "union",
                          native_branch(left),native_branch(right))
            native_keys.append(key)
            exposed_context_pairs[key].add("native-feasible-"+str(n))
        self.assertEqual(native_keys[0],native_keys[1]) # same model, different quantity kind
        self.assertEqual(4,len(exposed_context_pairs))
        self.assertEqual(composite("union",affine("3x<=13"),affine("2x>19")),native_keys[4])
        # Native budget selector: all six states, not just its default.
        budget_html=html.split('id="model-budget"',1)[1].split("</select>",1)[0]
        budgets=[int(v) for v in re.findall(r'<option value="(\d+)">',budget_html)]
        self.assertEqual([13,14,16],budgets)
        self.assertIn("const cost=4+3*x",html)
        for budget in budgets:
            for rel in ("<","<="):
                exposed_budget[(Q(budget-4,3),rel)].add("native-budget")
        # Existing A/B examples are also exposed before independent tasks.
        for i in M4["F28"]:
            if i["stage"] not in ("A","B"):continue
            model=json.loads(i["model"])
            self.assertEqual(1,len(model["constraints"]))
            l,rel,r=re.split(r"(<=|>=|<|>)",model["constraints"][0])
            p=add(normalize(l),normalize(r),-1)
            self.assertGreater(p.get(1,0),0)
            exposed_budget[(-p.get(0,0)/p[1],rel)].add(i["id"])
        for (boundary,rel),sources in exposed_budget.items():
            exposed_single[branch(1,-boundary,rel)].update(sources)
        def context(i):
            model=json.loads(i["model"])
            constraints=model["constraints"]
            if len(constraints)==2:
                self.assertIn(model["connective"],("AND","OR"))
                return exposed_context_pairs,composite(
                    "intersection" if model["connective"]=="AND" else "union",
                    *map(affine,constraints))
            self.assertEqual(1,len(constraints))
            exp=constraints[0];left,rel,right=re.split(r"(<=|>=|<|>)",exp)
            if left.startswith("abs(") and model["kind"]=="real":
                p=normalize(left[4:-1]);c=normalize(right)
                return exposed_tolerance,(-p.get(0,0)/p[1],c.get(0,0)/abs(p[1]),rel)
            if model["kind"]=="integer":
                p=add(normalize(left),normalize(right),-1)
                if p.get(1,0)>0 and rel in ("<","<="):
                    return exposed_budget,(-p.get(0,0)/p[1],rel)
            return exposed_single,affine(exp)
        # Mutation witnesses: scaling and reordering preserve the pair;
        # changing OR to AND or moving a strict endpoint changes it.
        self.assertIn(composite("union",affine("4x>38"),affine("6x<=26")),exposed_context_pairs)
        self.assertNotIn(composite("intersection",affine("3x<=13"),affine("2x>19")),exposed_context_pairs)
        self.assertNotIn(composite("union",affine("3x<13"),affine("2x>19")),exposed_context_pairs)
        active=[];historical=[];compared=Counter();uncovered=[]
        for f in ("F24","F28"):
            for i in M4[f]:
                if i["stage"] not in ("C1","C2","T","E"):continue
                if f=="F24":
                    source=exposed_compound;k=composite("intersection" if i["connective"]=="AND" else "union",affine(i["left"]),affine(i["right"]))
                else:source,k=context(i)
                if source is None:
                    if not i.get("retired_from_new_attempts"):uncovered.append(i["id"])
                    continue
                compared[f]+=not i.get("retired_from_new_attempts",False)
                if k in source:
                    rec=(i["id"],sorted(source[k]))
                    (historical if i.get("retired_from_new_attempts") else active).append(rec)
        # P15.9 added one autonomous transfer; check identity and exact
        # branch semantics, not just the cardinality of the audit.
        f24 = {i["id"]: i for i in M4["F24"]
               if i["stage"] in ("C1","C2","T","E")
               and not i.get("retired_from_new_attempts")}
        expected_f24 = {"m4-f24-" + suffix for suffix in (
            "c1-1","c1-3","c1-4","c1-5","c2-1","c2-2","c2-3","c2-4",
            "c2-5","c2-6","t-1","t-2","t-3","t-4","e-1","e-2","e-3")}
        self.assertEqual(expected_f24, set(f24))
        self.assertEqual(len(expected_f24), compared["F24"])
        new = f24["m4-f24-t-4"]
        self.assertEqual(("T","OR"), (new["stage"],new["connective"]))
        new_key = composite("union", affine(new["left"]), affine(new["right"]))
        self.assertEqual(composite("union", ("set",parse("(-inf,4]")),
                                   ("set",parse("(3,inf)"))), new_key)
        self.assertNotIn(new_key, exposed_compound)
        for ident, item in f24.items():
            if ident != new["id"]:
                key = composite("intersection" if item["connective"]=="AND" else "union",
                                affine(item["left"]),affine(item["right"]))
                self.assertNotEqual(new_key,key,ident)
        f28_active={i["id"] for i in M4["F28"] if i["stage"] in ("C1","C2","T","E")
                    and not i.get("retired_from_new_attempts")}
        self.assertEqual({"m4-f28-"+s for s in (
            "c1-1","c1-3","c1-4","c1-5","c2-1","c2-2","c2-3","c2-4",
            "t-1","t-2","t-3","t-4","e-2","e-3","e-4")},f28_active)
        self.assertEqual(len(f28_active),compared["F28"])
        self.assertFalse(uncovered,uncovered)
        self.assertFalse(active,active)
        self.assertEqual({"m4-f24-c1-2","m4-f28-c1-2","m4-f28-e-1"},{i for i,_ in historical},historical)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"m4-transfer.sqlite"
            for f,old,new in (("F24","m4-f24-c1-2","m4-f24-c1-5"),("F28","m4-f28-c1-2","m4-f28-c1-5"),("F28","m4-f28-e-1","m4-f28-e-4")):
                s=Store(path,f)
                self.assertIn(old,s.index);self.assertNotIn(old,{i["id"] for i in s.bank})
                self.assertIn(new,{i["id"] for i in s.bank})
                for ident in (old,new):
                    i=s.index[ident];p,z=i["expected"]
                    self.assertTrue(assess(ident,z,i["correct_reason"],p)["accepted"])
            self.assertIn("m4-f28-e-1",Cumulative.index)
            self.assertEqual(3,sum(i["stage"]=="E" for i in Cumulative.pools["F28"]))
            self.assertNotIn("m4-f28-e-1",{i["id"] for i in Cumulative.pools["F28"]})
        print("MM110_M4_COMPOUND_CONTEXT_EXPOSURE",json.dumps({"active_compared":compared,"exposed_compound":len(exposed_compound),"budget_boundaries":len(exposed_budget),"tolerance_models":len(exposed_tolerance),"historical_matches":historical,"uncovered_contexts":uncovered},ensure_ascii=False),flush=True)

    def test_m5_geometric_displacement_exposure(self):
        """A translated or reflected triangle may repeat the same
        Pythagorean computation. Slopes preserve both signed components up
        to simultaneous reversal, not just the quotient.
        """
        from fractions import Fraction as Q
        from mm110_m5_store import Store
        from mm110_m5_assess import assess
        from mm110_m5_cumulative import Cumulative
        from tempfile import TemporaryDirectory
        docs=ROOT/"docs/mm110"
        guides=json.loads((docs/"MM110_GUIDED_BRIDGES.json").read_text(encoding="utf8"))
        probes=json.loads((docs/"MM110_DIRECT_PROBES.json").read_text(encoding="utf8"))
        def pair(v):return tuple(map(Q,v))
        def displacement(a,b):
            return tuple(y-x for x,y in zip(pair(a),pair(b)))
        def key(f,d):
            d=pair(d)
            if f=="F30":return tuple(sorted(map(abs,d)))
            return min(d,tuple(-x for x in d))
        exposed=defaultdict(set)
        def remember(f,d,source):exposed[(f,key(f,d))].add(source)
        def walk(node,f,source):
            if isinstance(node,list):
                if len(node)>=4 and node[0]=="geometry" and node[1] in ("delta","distance_squared","slope","slope_class"):
                    remember(f,displacement(node[2],node[3]),source)
                for child in node:walk(child,f,source)
            elif isinstance(node,dict):
                for child in node.values():walk(child,f,source)
        for g in guides["groups"]+guides["supplements"]:
            f=g.get("parent_family",g["family"])
            if f in ("F30","F32"):walk(g,f,g["family"])
        for g in probes["groups"]:
            f=g["id"]
            if f not in ("F30","F32"):continue
            for c in g["components"]:
                for i in c["items"]:
                    walk(i["args"],f,i["id"])
                    if i["id"].startswith("probe-f30-pythagoras-"):
                        remember(f,i["args"],i["id"])
                    if i["id"].startswith("probe-f32-ratio-"):
                        dy,dx=i["args"];remember(f,(dx,dy),i["id"])
        # Base guides have arithmetic ASTs instead of explicit geometry.
        # Bind the reviewed visible inputs, not their final numerical answers.
        for f,a,b in [
            ("F30",(-2,1),(4,9)),("F30",(1,-2),(6,10)),
            ("F32",(-1,5),(3,-3)),("F32",(2,-1),(-4,2)),
        ]:remember(f,displacement(a,b),f+":base")
        active=[];historical=[];compared=Counter()
        for f in ("F30","F32"):
            for i in M5[f]:
                if i["stage"] not in ("C1","C2","T","E"):continue
                a,b=(x.split(",") for x in i["stimulus"].split("|"))
                k=(f,key(f,displacement(a,b)))
                retired=i.get("retired_from_new_attempts",False)
                compared[f]+=not retired
                if k in exposed:
                    (historical if retired else active).append((i["id"],sorted(exposed[k])))
        expected=["m5-f30-c1-1","m5-f30-c1-2","m5-f30-c1-3","m5-f30-c1-4","m5-f30-e-1","m5-f32-c1-3","m5-f32-c1-4","m5-f32-c2-4","m5-f32-e-1"]
        self.assertEqual({"F30":16,"F32":16},dict(compared))
        self.assertFalse(active,active)
        self.assertEqual(set(expected),{i for i,_ in historical},historical)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"m5.sqlite"
            for f,old,new in [["F30","m5-f30-c1-1","m5-f30-c1-5"],["F30","m5-f30-c1-2","m5-f30-c1-6"],["F30","m5-f30-c1-3","m5-f30-c1-7"],["F30","m5-f30-c1-4","m5-f30-c1-8"],["F30","m5-f30-e-1","m5-f30-e-4"],["F32","m5-f32-c1-3","m5-f32-c1-5"],["F32","m5-f32-c1-4","m5-f32-c1-6"],["F32","m5-f32-c2-4","m5-f32-c2-5"],["F32","m5-f32-e-1","m5-f32-e-4"]]:
                s=Store(path,f)
                self.assertIn(old,s.index);self.assertNotIn(old,{i["id"] for i in s.bank})
                self.assertIn(new,{i["id"] for i in s.bank})
                for ident in (old,new):
                    i=s.index[ident];p,z=i["expected"]
                    self.assertTrue(assess(ident,z,i["correct_reason"],p)["accepted"])
            for f in ("F30","F32"):
                self.assertEqual(3,sum(i["stage"]=="E" for i in Cumulative.pools[f]))
                self.assertFalse(set(expected)&{i["id"] for i in Cumulative.pools[f]})
        print("MM110_M5_DISPLACEMENT_EXPOSURE",json.dumps({"active_compared":compared,"exposed_keys":len(exposed),"retired_matches":historical},ensure_ascii=False),flush=True)

    def test_m5_remaining_geometry_exposure(self):
        """Exact geometric input checks. Line equality ignores nonzero scale;
        normal-vector probe checks retain the actual dot/determinant inputs.
        Model projection compares m,b as an intentionally conservative screen;
        it does not certify equivalence of units or physical domains.
        """
        from fractions import Fraction as Q
        from mm110_m5_store import Store
        from mm110_m5_assess import assess
        from mm110_m5_cumulative import Cumulative
        from tempfile import TemporaryDirectory
        docs=ROOT/"docs/mm110"
        guides=json.loads((docs/"MM110_GUIDED_BRIDGES.json").read_text(encoding="utf8"))
        probes=json.loads((docs/"MM110_DIRECT_PROBES.json").read_text(encoding="utf8"))
        def v(a):return tuple(map(Q,a))
        def line(a):
            a=v(a);k=next(x for x in a[:2] if x)
            return tuple(x/k for x in a)
        def from_points(a,b):
            x,y=v(a);u,w=v(b);A=w-y;B=x-u
            return line((A,B,A*x+B*y))
        def model(a,b):
            x,y=v(a);u,w=v(b);m=(w-y)/(u-x)
            return (m,y-m*x)
        def axis(a):return "origen" if a=="origin" else a
        exposed=defaultdict(set)
        def record(f,op,k,source):exposed[(f,op,k)].add(source)
        def walk(e,f,source):
            if isinstance(e,list):
                if len(e)>=3 and e[0]=="geometry":
                    op=e[1]
                    if f=="F29" and op=="quadrant":record(f,"locate",v(e[2]),source)
                    if f=="F29" and op=="reflection":record(f,"reflect",(v(e[2]),axis(e[3])),source)
                    if f=="F31" and op=="endpoint":record(f,"endpoint",(v(e[2]),v(e[3])),source)
                    if f=="F33" and op in ("slope","intercept"):record(f,"line",from_points(e[2],e[3]),source)
                    if f=="F35" and op in ("slope","intercept","zero","model_domain","line_value"):record(f,"model",model(e[2],e[3]),source)
                if len(e)>=3 and e[0]=="line_geometry":
                    op=e[1]
                    if f=="F29" and op=="residual":record(f,"member",(v(e[3]),line(e[2])),source)
                    if f=="F33" and op in ("intercept","residual"):record(f,"line",line(e[2]),source)
                    if f=="F34" and op in ("relation","det","dot"):record(f,"pair",frozenset((line(e[2]),line(e[3]))),source)
                for child in e:walk(child,f,source)
            elif isinstance(e,dict):
                for child in e.values():walk(child,f,source)
        families=("F29","F31","F33","F34","F35")
        for g in guides["groups"]+guides["supplements"]:
            f=g.get("parent_family",g["family"])
            if f in families:walk(g,f,g["family"])
        for g in probes["groups"]:
            f=g["id"]
            if f not in families:continue
            for c in g["components"]:
                for i in c["items"]:
                    args=i["args"];source=i["id"];walk(args,f,source)
                    if source.startswith("probe-f29-coordinates-"):record(f,"locate",v(args[:2]),source)
                    if source.startswith(("probe-f34-proportional-","probe-f34-dot-")):
                        record(f,"normal_pair",frozenset((v(args[:2]),v(args[2:]))),source)
        # Reviewed visible originals with arithmetic-only ASTs; preserve the
        # actual inputs rather than deriving them from a final answer.
        for p,ax in [((-3,2),"y"),((4,-7),"x")]:record("F29","reflect",(v(p),ax),"F29:base")
        record("F31","midpoint",frozenset((v((-5,4)),v((3,-2)))),"F31:base")
        record("F31","endpoint",(v((2,5)),v((6,1))),"F31:base")
        for a in [(2,3,12),(4,-2,10),(3,5,21),(4,-6,30)]:record("F33","line",line(a),"F33:visible")
        for a,b in [((1,2,4),(2,-1,3)),((3,1,5),(1,-3,8))]:record("F34","pair",frozenset((line(a),line(b))),"F34:base")
        # Visible construction inputs: the entire given line, point and requested relation.
        for a,p,rel in [((3,4,8),(2,-3),"perpendiculares"),((2,5,9),(-1,4),"perpendiculares")]:
            record("F34","construct",(line(a),v(p),rel),"F34-perpendicular")
        for a,b in [((2,18),(5,30)),((3,21),(7,33)),((2,14),(7,34)),((1,45),(4,27))]:record("F35","model",model(a,b),"F35:visible")
        def keys(f,i):
            op=i["operation"];s=i["stimulus"].split("|")
            if f=="F29":
                if op=="locate":return [(op,v(s[0].split(",")))]
                if op=="reflect":return [(op,(v(s[0].split(",")),axis(s[1])))]
                if op=="member":return [(op,(v(s[0].split(",")),line(s[1].split(","))))]
            if f=="F31":
                a,b=(v(x.split(",")) for x in s)
                return [(op,frozenset((a,b)) if op=="midpoint" else (a,b))]
            if f=="F33":
                if op=="line_points":k=from_points(*(x.split(",") for x in s))
                elif op=="line_slope":
                    x,y=v(s[0].split(","));m=Q(s[1]);k=line((m,-1,m*x-y))
                else:k=line(s[0].split(","))
                return [("line",k)]
            if f=="F34" and op in ("relation","intersection"):
                a,b=(v(x.split(",")) for x in s)
                return [("pair",frozenset((line(a),line(b)))),("normal_pair",frozenset((a[:2],b[:2])))]
            if f=="F34" and op=="related_line":
                return [("construct",(line(s[0].split(",")),v(s[1].split(",")),s[2]))]
            if f=="F35":return [("model",model(*(x.split(",") for x in s[:2])))]
            return []
        # F33 exam also may not repeat a line from any current non-exam item,
        # even when the given coordinates and signed displacement differ.
        practice_lines=defaultdict(set)
        for i in M5["F33"]:
            if i["stage"]!="E" and not i.get("retired_from_new_attempts"):
                for op,k in keys("F33",i):practice_lines[k].add(i["id"])
        active=[];historical=[];compared=Counter();uncovered=[]
        for f in families:
            for i in M5[f]:
                if i["stage"] not in ("C1","C2","T","E"):continue
                kk=keys(f,i);retired=i.get("retired_from_new_attempts",False)
                if not kk:
                    if not retired:uncovered.append(i["id"])
                    continue
                compared[f]+=not retired
                sources=set()
                for op,k in kk:
                    sources.update(exposed.get((f,op,k),()))
                    if f=="F33" and i["stage"]=="E":sources.update(practice_lines.get(k,()))
                if sources:(historical if retired else active).append((i["id"],sorted(sources)))
        self.assertEqual({"F29":16,"F31":16,"F33":16,"F34":16,"F35":16},dict(compared))
        self.assertFalse(active,active)
        self.assertFalse(uncovered,uncovered)
        self.assertEqual(set(["m5-f33-t-1","m5-f33-c2-edge-2","m5-f33-e-3","m5-f34-c1-1"]),{i for i,_ in historical},historical)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"m5-lines.sqlite"
            for f,old,new in [["F33","m5-f33-t-1","m5-f33-t-3"],["F33","m5-f33-c2-edge-2","m5-f33-c2-edge-3"],["F33","m5-f33-e-3","m5-f33-e-4"],["F34","m5-f34-c1-1","m5-f34-c1-5"]]:
                s=Store(path,f)
                self.assertIn(old,s.index);self.assertNotIn(old,{i["id"] for i in s.bank})
                self.assertIn(new,{i["id"] for i in s.bank})
                for ident in (old,new):
                    i=s.index[ident];p,z=i["expected"]
                    self.assertTrue(assess(ident,z,i["correct_reason"],p)["accepted"])
            self.assertEqual(3,sum(i["stage"]=="E" for i in Cumulative.pools["F33"]))
            self.assertIn("m5-f33-e-3",Cumulative.index)
            self.assertNotIn("m5-f33-e-3",{i["id"] for i in Cumulative.pools["F33"]})
        print("MM110_M5_LINE_EXPOSURE",json.dumps({"active_compared":compared,"exposed_keys":len(exposed),"retired_matches":historical,"uncovered":uncovered},ensure_ascii=False),flush=True)

    def test_f41_generator_transfer_retirement(self):
        from tempfile import TemporaryDirectory
        from mm110_m6_store import Store
        from mm110_m6_cumulative import Cumulative
        from mm110_m6_assess import assess
        from mm110_semantic_screen import signature
        # Bare templates explicitly taught in F41 and the A/B route.
        pairs=[["m6-f41-c1-1","m6-f41-c1-3"],["m6-f41-c1-2","m6-f41-c1-4"],["m6-f41-c2-1","m6-f41-c2-7"],["m6-f41-c2-3","m6-f41-c2-8"],["m6-f41-c2-4","m6-f41-c2-9"],["m6-f41-c2-6","m6-f41-c2-10"],["m6-f41-e-2","m6-f41-e-4"]]
        with TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"f41.sqlite","F41")
            active={i["id"] for i in store.bank}
            for old,new in pairs:
                self.assertNotIn(old,active)
                self.assertIn(new,active)
                self.assertTrue(store.index[old]["retired_from_new_attempts"])
                self.assertNotEqual(signature("M6",store.index[old]),signature("M6",store.index[new]))
                for ident in (old,new):
                    i=store.index[ident];p,z=i["expected"]
                    self.assertTrue(assess(ident,z,i["correct_reason"],p)["accepted"])
            self.assertIn("m6-f41-e-2",Cumulative.index)
            self.assertNotIn("m6-f41-e-2",{i["id"] for i in Cumulative.pools["F41"]})
            self.assertEqual(3,sum(i["stage"]=="E" for i in Cumulative.pools["F41"]))
        print("MM110_F41_RESTRICTED_TRANSFER",json.dumps({"historical":[p[0] for p in pairs],"replacements":[p[1] for p in pairs],"authority":"CANDIDATE_NOT_ACADEMIC_PASS"}),flush=True)

    def test_m7_cross_operation_exposure_and_history(self):
        """Compare input mathematics across operations, not stored answers.
        Equal polynomials or original-domain rational functions are review
        candidates; distinct operations can legitimately reuse an input.
        """
        from fractions import Fraction as Q
        from tempfile import TemporaryDirectory
        from mm110_m7_store import Store
        from mm110_m7_cumulative import Cumulative
        from mm110_m7_assess import ALL_INDEX,assess
        from mm110_semantic_screen import rational_key,polynomial
        from mm110_polygraph_checks import poly,factors
        from mm110_f01_oracle import Invalid,Budget,mul
        def poly_key(p):return ("polynomial",polynomial(p))
        def monic_key(p):
            return ("root-pattern",polynomial({k:v/p[max(p)] for k,v in p.items()})) if p else None
        def ratio(n,d):
            # Bounded exact extension: an irreducible real quadratic denominator
            # and a numerator of degree at most one cannot share a factor.
            # The negative discriminant proves that the original domain is R.
            # No sampling, approximate roots, or generic unsupported fallback.
            np,dp=poly(n),poly(d)
            if dp and max(dp)==2 and (not np or max(np)<=1):
                a,b,c=dp[2],dp.get(1,Q(0)),dp.get(0,Q(0))
                if b*b-4*a*c<0:
                    return ("rational",(polynomial({k:v/a for k,v in np.items()}),
                        polynomial({k:v/a for k,v in dp.items()}),()))
            return ("rational",rational_key("("+n+")/("+d+")"))
        def factor_expr(s):return "*".join("("+f+")" for f in s.split(";"))
        def keys(i):
            op,s=i["operation"],i["stimulus"]
            if op in ("rational_structure","asymptote","rational_sign","crossing"):
                n,d=s.split("|");return [ratio(factor_expr(n),factor_expr(d))]
            if op=="construct_rational":
                a,z,p,h=map(Q,s.split(","))
                return [ratio(f"({a})*(x-({z}))*(x-({h}))",f"(x-({p}))*(x-({h}))")]
            if op=="cost":
                fixed,variable,ds,ux,uy=s.split("|")
                # Compare the model independently of the finite decision set;
                # equal models under different constraints are review candidates.
                return [("cost-model",Q(fixed),Q(variable))]
            if op=="construct_poly":
                r,m,s,n,y=map(Q,s.split(","))
                a=y/((-r)**int(m)*(-s)**int(n));p={0:a}
                for root,count in ((r,m),(s,n)):
                    for _ in range(int(count)):p=mul(p,{1:Q(1),0:-root})
            elif op=="poly_sign":p=factors(s)[0]
            elif op in ("vertex","quad_zeros","end","constant","candidates","construct_quadratic"):p=poly(s)
            elif op in ("quad_interval","multiplicity","residue","ivt","area"):p=poly(s.split("|")[0])
            else:return []
            out=[poly_key(p)]
            if op in ("multiplicity","quad_zeros","poly_sign","construct_poly"):out.append(monic_key(p))
            return [k for k in out if k is not None]
        exposed=defaultdict(set)
        def put_poly(expr,source,root_pattern=False):
            p=poly(expr);exposed[poly_key(p)].add(source)
            if root_pattern and p:exposed[monic_key(p)].add(source)
        # Reviewed visible guided originals; this list is deliberately bounded.
        for expr,source,roots in [
            ("-2*(x-1)^2+8","F44:base",False),("(x+2)^2+3","F44:withdrawal",False),
            ("2*x^2-12*x+13","F44-extremo-frontera",False),
            ("-x^2+8*x-9","F44-extremo-frontera:withdrawal",False),
            ("3*x^2+18*x+27","F44-raiz-doble",True),("2*x^2-20*x+50","F44-raiz-doble:withdrawal",True),
            ("-3*x^5+2*x^2+1","F45:base",False),("4*x^8-x+2","F45:withdrawal",False),
            ("(x^3+2*x)^2-x^6-5*x^4+7","F45-grado-cancelado",False),
            ("(x^2-3)^2-x^4+4*x^2","F45-grado-cancelado:withdrawal",False),
            ("(x+2)^2*(x-3)","F46:base",True),("(x-4)^3*(x+1)^2","F46:withdrawal",True),
            ("(2*x-1)^3*(x+4)","F46-multiplicidad-residuo",True),("(x+2)^4*(x-5)","F46-multiplicidad-residuo:withdrawal",True),
            ("(x+3)*(x-1)*(x-4)","F47:base",True),("(x+1)^2*(x-2)","F47:withdrawal",True),
            ("-(x+2)^2*(x-1)*(x-3)","F47-signo-contacto",True),("(x-4)^2*(x+1)","F47-signo-contacto:withdrawal",True),
        ]:put_poly(expr,source,roots)
        for n,d,source in [
            ("(x-2)*(x+1)","(x-2)*(x-4)","F48:base"),
            ("(x+3)*(x-5)","(x+3)*(x-1)","F48:withdrawal"),
            ("(x-1)^2*(x+3)","(x-1)*(x+3)^2","F48-hueco-cero-excluido"),
            ("(x-2)^2","(x-2)*(x+1)","F48-hueco-cero-excluido:withdrawal"),
            ("2*x+5","x-1","F49:base"),("3*x-7","2*x+4","F49:withdrawal"),
            ("x^2+2*x+5","x-1","F49-asintota-oblicua"),("x^2+1","x+2","F49-asintota-oblicua:withdrawal"),
            ("x+2","x-2","F50:base"),("x-1","x+3","F50:withdrawal"),
            ("x^2+3*x+2","x^2-9","F50-cruce-asintota"),("x^2+2*x+3","x^2-1","F50-cruce-asintota:withdrawal"),
        ]:exposed[ratio(n,d)].add(source)
        # Explicitly reviewed F48 diagnostic originals and contextual F51 models.
        # Units and requested action may differ; shared model alone is a screen,
        # not a declaration of duplicate pedagogy.
        for n,d,source in [
            ("(x-3)*(x+2)","(x-3)*(x-1)","probe-f48-foundation-1"),
            ("(x+4)*(x-2)","(x+4)*(x+1)","probe-f48-foundation-2"),
            ("(x+7)*(x-2)","(x+7)*(x-5)","probe-f48-exclusion-original-1"),
            ("(x-6)^2","(x-6)*(x+3)","probe-f48-exclusion-original-2"),
        ]:exposed[ratio(n,d)].add(source)
        for perimeter,source in [(24,"F51:base"),(40,"F51:withdrawal"),
                (52,"probe-f51-foundation-1"),(36,"probe-f51-foundation-2")]:
            put_poly(f"-2*x^2+{perimeter}*x",source)
        for fixed,variable,source in [
            (240,6,"F51-costo-medio"),(180,8,"F51-costo-medio:withdrawal"),
            (175,9,"probe-f51-costo-por-unidad-1"),(132,7,"probe-f51-costo-por-unidad-2")
        ]:exposed[("cost-model",Q(fixed),Q(variable))].add(source)
        # P16.5 native F49 case: exact identity, original denominator and
        # signed local coefficients, independent of the select answers.
        from mm110_polygraph_checks import division,sides
        html=(ROOT/"pilot/mm110_m7.html").read_text(encoding="utf8")
        self.assertIn("(2x⁴−11x³−6x²+64x+26) / [(x−4)²(x+2)]",html)
        p=poly("2*x^4-11*x^3-6*x^2+64*x+26")
        d=poly("(x-4)^2*(x+2)")
        self.assertEqual((poly("2*x+1"),poly("-6")),division(p,d))
        self.assertEqual({Q(-2):"+-",Q(4):"--"},sides(p,d,{}, {Q(-2):1,Q(4):2}))
        self.assertEqual(Q(-6),sum(v*Q(-2)**k for k,v in p.items()))
        self.assertEqual(Q(-6),sum(v*Q(4)**k for k,v in p.items()))
        key49=ratio("2*x^4-11*x^3-6*x^2+64*x+26","(x-4)^2*(x+2)")
        self.assertNotIn(key49,exposed)
        exposed[key49].add("F49:native-two-poles")
        self.assertEqual(43,len({x for v in exposed.values() for x in v}))
        self.assertEqual(ratio("x-5","x^2+1"),ratio("2*x-10","2*x^2+2"))
        self.assertNotEqual(ratio("x-5","x^2+1"),ratio("x-5","x^2+4"))
        # A removable factor changes the original domain even when the
        # reduced expression is identical.
        self.assertNotEqual(ratio("x-5","x-1"),ratio("(x-5)*(x-2)","(x-1)*(x-2)"))
        active=defaultdict(list);historical={};uncovered=[]
        for f,pool in M7.items():
            for i in pool:
                try:kk=keys(i)
                except (Invalid,Budget,ValueError,ArithmeticError,TypeError,IndexError,KeyError):kk=[]
                if i.get("retired_from_new_attempts"):
                    historical[i["id"]]=kk;continue
                if not kk:uncovered.append(i["id"])
                for k in kk:
                    active[k].append(i)
                    if i["stage"] in ("A","B"):exposed[k].add(i["id"])
        self.assertFalse(uncovered,uncovered)
        self.assertNotIn(key49,active,"native F49 model repeats an active M7 stimulus")
        pairs=[["m7-f46-e-1","m7-f46-e-4"],["m7-f47-c2-graph-1","m7-f47-c2-graph-3"],["m7-f50-t-2","m7-f50-t-3"]]
        self.assertTrue(set(historical[pairs[0][0]])&set(historical[pairs[1][0]]))
        # P08 supersedes the P07 crossing item, without erasing either
        # historical mathematical stimulus or its grade. Check the active
        # successor independently rather than requiring the retired ID live.
        successors={"m7-f50-t-3":"m7-f50-t-7"}
        for old,new in pairs:
            self.assertTrue(any(k in exposed for k in historical[old]),old)
            nk=keys(ALL_INDEX[new]);self.assertTrue(nk,new)
            self.assertFalse(set(nk)&set(exposed),new)
            terminal=successors.get(new,new)
            if terminal!=new:
                self.assertIn(new,historical)
                self.assertFalse(any(i["id"]==new for k in nk for i in active[k]))
            tk=keys(ALL_INDEX[terminal]);self.assertTrue(tk,terminal)
            self.assertFalse(set(tk)&set(exposed),terminal)
            self.assertTrue(all({i["id"] for i in active[k]}=={terminal} for k in tk),terminal)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"m7.sqlite"
            for old,new in pairs:
                f=old.split("-")[1].upper();store=Store(path,f)
                self.assertIn(old,store.index);self.assertNotIn(old,{i["id"] for i in store.bank})
                terminal=successors.get(new,new)
                self.assertIn(terminal,{i["id"] for i in store.bank})
                if terminal!=new:
                    self.assertIn(new,store.index);self.assertNotIn(new,{i["id"] for i in store.bank})
                for ident in {old,new,terminal}:
                    i=store.index[ident];p,z=i["expected"]
                    self.assertTrue(assess(ident,z,i["correct_reason"],p)["accepted"])
            self.assertIn(pairs[0][0],Cumulative.index)
            self.assertNotIn(pairs[0][0],{i["id"] for i in Cumulative.pools["F46"]})
            self.assertEqual(3,sum(i["stage"]=="E" for i in Cumulative.pools["F46"]))
        candidates=[{"id":i["id"],"sources":sorted(exposed[k])} for k,rows in active.items()
                    if k in exposed for i in rows if i["stage"] in ("C1","C2","T","E")]
        cross_role=[sorted({i["id"] for i in rows}) for rows in active.values()
                    if any(i["stage"]=="E" for i in rows) and any(i["stage"]!="E" for i in rows)]
        contextual=["m7-f44-t-5","m7-f45-t-3","m7-f45-t-4","m7-f46-t-3","m7-f46-t-4","m7-f47-t-6","m7-f48-t-3","m7-f48-t-4","m7-f49-t-3","m7-f49-t-4","m7-f50-t-6","m7-f50-t-7","m7-f51-t-3","m7-f51-t-4"]
        for ident in contextual:
            kk=keys(ALL_INDEX[ident]);self.assertTrue(kk,ident)
            self.assertFalse(set(kk)&set(exposed),ident)
            self.assertTrue(all({i["id"] for i in active[k]}=={ident} for k in kk),ident)
        print("MM110_M7_INPUT_REVIEW",json.dumps({"active_count":sum(not i.get("retired_from_new_attempts") for p in M7.values() for i in p),
            "uncovered":uncovered,"guided_or_assisted_candidates":candidates,"cross_role_candidates":cross_role,
            "replacements":pairs,"authority":"SCREEN_ONLY_NO_ACADEMIC_PASS"},ensure_ascii=False),flush=True)

    def test_p07_residual_m7_m8_m9_transfer_and_history(self):
        from tempfile import TemporaryDirectory
        from mm110_m7_store import Store as S7
        from mm110_m8_store import Store as S8
        from mm110_m9_store import Store as S9
        from mm110_m7_cumulative import Cumulative as C7
        from mm110_m8_cumulative import Cumulative as C8
        from mm110_m9_cumulative import Cumulative as C9
        from mm110_semantic_screen import signature,rational_key
        from mm110_m7_assess import assess as a7
        from mm110_m8_assess import assess as a8
        from mm110_m9_assess import assess as a9
        cases=[[7,"m7-f47-t-2","m7-f47-t-3"],[7,"m7-f47-c2-4","m7-f47-c2-5"],[7,"m7-f48-e-1","m7-f48-e-4"],[7,"m7-f51-e-3","m7-f51-e-4"],[8,"m8-f52-c1-1","m8-f52-c1-3"],[8,"m8-f57-c1-1","m8-f57-c1-3"],[9,"m9-f60-c2-5","m9-f60-c2-7"],[9,"m9-f62-e-1","m9-f62-e-4"],[9,"m9-f64-c2-3","m9-f64-c2-9"],[9,"m9-f66-c2-1","m9-f66-c2-7"],[9,"m9-f67-e-1","m9-f67-e-4"]]
        modules={7:(S7,C7,a7,M7),8:(S8,C8,a8,M8),9:(S9,C9,a9,M9)}
        successors={"m7-f47-t-3":"m7-f47-t-5"}
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"p07.sqlite"
            for mod,old,new in cases:
                Store,Cumulative,assess,pools=modules[mod]
                f=old.split("-")[1].upper();s=Store(db,f)
                self.assertTrue(s.index[old]["retired_from_new_attempts"])
                active={i["id"] for i in s.bank}
                terminal=successors.get(new,new)
                self.assertNotIn(old,active);self.assertIn(terminal,active)
                if terminal!=new:
                    self.assertIn(new,s.index);self.assertNotIn(new,active)
                    self.assertTrue(s.index[new]["retired_from_new_attempts"])
                    self.assertNotEqual(signature("M"+str(mod),s.index[new]),signature("M"+str(mod),s.index[terminal]))
                self.assertNotEqual(signature("M"+str(mod),s.index[old]),signature("M"+str(mod),s.index[new]))
                self.assertEqual(3,sum(i["stage"]=="E" for i in Cumulative.pools[f]))
                self.assertIn(old,Cumulative.index)
                self.assertNotIn(old,{i["id"] for i in Cumulative.pools[f]})
                for ident in {old,new,terminal}:
                    i=s.index[ident];p,z=i["expected"]
                    self.assertTrue(assess(ident,z,i["correct_reason"],p)["accepted"],ident)
        docs=ROOT/"docs/mm110"
        guides=json.loads((docs/"MM110_GUIDED_BRIDGES.json").read_text(encoding="utf8"))
        probes=json.loads((docs/"MM110_DIRECT_PROBES.json").read_text(encoding="utf8"))
        gi={g["family"]:g for g in guides["groups"]+guides["supplements"]}
        pi={i["id"]:i for g in probes["groups"] for c in g["components"] for i in c["items"]}
        self.assertIn("x+4",gi["F52"]["stimulus"])
        self.assertIn("2u",gi["F52"]["stimulus"])
        self.assertIn("3,6,12,24",pi["probe-f60-factor-1"]["prompt"])
        self.assertEqual(["log_power","1/3",81],pi["probe-f62-base-invertida-1"]["args"][0])
        self.assertIn("log₄(8)",gi["F62-log-racional"]["stimulus"])
        self.assertIn("96",gi["F67"]["withdrawal"]["prompt"])
        self.assertEqual(rational_key("(x-1)^2/((x-1)*(x+3))"),
                         rational_key("((x-1)^2*(x+3))/((x-1)*(x+3)^2)"))
        self.assertNotEqual(rational_key("(x+4)^2/((x+4)*(x-6))"),
                            rational_key("(x-1)^2/((x-1)*(x+3))"))
        print("MM110_P07_RESIDUAL_TRANSFER",json.dumps({"replacements":cases,"authority":"SCREEN_ONLY_NO_ACADEMIC_PASS"},ensure_ascii=False),flush=True)

    def test_p08_m7_m9_full_curve_required_transfer(self):
        from tempfile import TemporaryDirectory
        from mm110_m7_store import Store as S7
        from mm110_m8_store import Store as S8
        from mm110_m9_store import Store as S9
        from mm110_m7_assess import assess as a7
        from mm110_m8_assess import assess as a8
        from mm110_m9_assess import assess as a9
        specs=[[7,"m7-f44-t-1","m7-f44-t-3","construct_quadratic","6,-3,-7"],[7,"m7-f44-t-2","m7-f44-t-4","construct_quadratic","2,5,7"],[7,"m7-f47-t-1","m7-f47-t-4","construct_poly","3,-6,1,1,2"],[7,"m7-f47-t-3","m7-f47-t-5","construct_poly","2,-1,3,4,1"],[7,"m7-f50-t-1","m7-f50-t-4","construct_rational","2,-3,1,5"],[7,"m7-f50-t-3","m7-f50-t-7","crossing","[8,8]"],[8,"m8-f56-t-1","m8-f56-t-3","construct_inverse","-3,1,-1,3,closed,closed;5,-2,11,-5,closed,closed"],[8,"m8-f56-t-2","m8-f56-t-4","construct_inverse","1,-3,9,1,open,closed"],[9,"m9-f61-t-1","m9-f61-t-3","construct_exp","2/5,5,7"],[9,"m9-f61-t-2","m9-f61-t-4","construct_exp","1/4,4,-6"],[9,"m9-f63-t-1","m9-f63-t-3","construct_log","3,8,1,-4,2"],[9,"m9-f63-t-2","m9-f63-t-4","construct_log","1/2,4,1,5,-3"]]
        by_family=defaultdict(list)
        for mod,old,new,op,wrong in specs:by_family[(mod,old.split("-")[1].upper())].append((old,new,op,wrong))
        classes={7:(S7,a7),8:(S8,a8),9:(S9,a9)}
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"full-curve.sqlite"
            for (mod,f),pairs in by_family.items():
                Store,assess=classes[mod];s=Store(db,f)
                def submit(a,z=None):
                    i=s.index[a["id"]];p,correct=i["expected"]
                    reason=a["choices"].index(i["choices"][i["correct_reason"]])
                    return s.submit("u",a["attempt_id"],correct if z is None else z,reason,p)
                for _ in range(4):self.assertTrue(submit(s.start("u"))["accepted"])
                self.assertEqual("T",s.progress("u")["stage"])
                if mod==7:
                    if f=="F44":
                        bounded=s.start("u")
                        self.assertEqual("m7-f44-t-6",bounded["id"])
                        bad=submit(bounded,"[7,25]")
                        self.assertEqual("ASSESSED",bad["status"])
                        self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                    contextual={"F44":("m7-f44-t-5","3,2,16"),"F47":("m7-f47-t-6","2,-3,2,5,1"),"F50":("m7-f50-t-6","2,-4,3,2")}
                    ident,wrong_context=contextual[f]
                    a=s.start("u");self.assertEqual(ident,a["id"])
                    bad=submit(a,wrong_context);self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                    self.assertEqual("T",s.progress("u")["stage"])
                if mod==8:
                    a=s.start("u");self.assertEqual("m8-f56-t-5",a["id"])
                    bad=submit(a,"-5,2,-1,4,closed,closed;1,6,1,6,closed,closed;5,-1,14,-4,closed,closed")
                    self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                    self.assertEqual("T",s.progress("u")["stage"])
                if mod==9:
                    contextual={"F61":("m9-f61-t-5","3,12,-9"),"F63":("m9-f63-t-5","4,9,-1,6,7")}
                    ident,wrong_context=contextual[f]
                    a=s.start("u");self.assertEqual(ident,a["id"])
                    bad=submit(a,wrong_context);self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                    self.assertEqual("T",s.progress("u")["stage"])
                old,new,op,wrong=pairs[0]
                a=s.start("u");self.assertEqual(new,a["id"]);self.assertEqual(op,a["operation"])
                self.assertFalse({"expected","feedback","stimulus","correct_reason"}&set(a))
                self.assertFalse(s.index[new].get("coverage_only"))
                bad=submit(a,wrong);self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                s=Store(db,f);a=s.start("u");self.assertEqual(pairs[1][1],a["id"])
                good=submit(a);self.assertTrue(good["accepted"]);self.assertTrue(good["eligible_evidence"])
                self.assertEqual("MASTERED",s.progress("u")["mastery"])
                self.assertEqual("COMPLETE",s.progress("u")["status"])
                self.assertEqual("A",s.progress("other")["stage"])
                active={i["id"] for i in s.bank}
                for old,new,op,wrong in pairs:
                    self.assertIn(old,s.index);self.assertNotIn(old,active);self.assertIn(new,active)
                    i=s.index[old];p,z=i["expected"]
                    self.assertTrue(assess(old,z,i["correct_reason"],p)["accepted"])
                if f=="F50":
                    predecessor=s.index["m7-f50-t-5"]
                    self.assertNotIn(predecessor["id"],active)
                    p,z=predecessor["expected"]
                    self.assertTrue(assess(predecessor["id"],z,predecessor["correct_reason"],p)["accepted"])
                transfers=[i for i in s.bank if i["stage"]=="T"]
                if f=="F56":
                    self.assertEqual([
                        ("m8-f56-t-5","construct_inverse"),
                        ("m8-f56-t-3","construct_inverse"),
                        ("m8-f56-t-4","construct_inverse"),
                        ("m8-f56-t-6","construct_inverse_relation"),
                    ],[(i["id"],i["operation"]) for i in transfers])
                else:
                    self.assertEqual(4 if f=="F44" else 3,len(transfers))
        print("MM110_P08_FULL_CURVE_TRANSFER",json.dumps({"families":len(by_family),"replacements":len(specs),"authority":"TECHNICAL_CANDIDATE_NO_ACADEMIC_PASS"}),flush=True)

    def test_p16_f54_reciprocal_empty_preimage(self):
        """Independent exact reciprocal preimage, then original domain."""
        from fractions import Fraction as Q
        from mm110_interval_checks import parse,intersection
        from mm110_composition_checks import verify
        html=(ROOT/"pilot/mm110_m8.html").read_text(encoding="utf8")
        self.assertIn("g(x)=1/(x−3), Dg=[4,6]; Df=[−2,−1].",html)
        self.assertIn('<option value="exact">[2,5/2]</option>',html)
        lo,hi=sorted(Q(3)+1/y for y in (Q(-2),Q(-1)))
        self.assertEqual((Q(2),Q(5,2)),(lo,hi))
        self.assertEqual((),intersection(parse("[2,5/2]"),parse("[4,6]")))
        stim="3|[4,6]|[-2,-1]"
        self.assertEqual("VERIFIED",verify("reciprocal_domain",stim,"[2,5/2]","vacio").status)
        for pre,dom in (("[7/2,4]","vacio"),("(2,5/2]","vacio"),
                        ("[4,6]","vacio"),("[2,5/2]","[2,5/2]"),
                        ("[2,5/2]","[4,6]")):
            self.assertEqual("REJECTED",verify("reciprocal_domain",stim,pre,dom).status)
        def model(s):
            c,gd,fd=s.split("|")
            return Q(c),parse(gd),parse(fd)
        active=[i for i in M8["F54"] if i["stage"] in ("C1","C2","T","E")
                and not i.get("retired_from_new_attempts")]
        self.assertEqual(16,len(active))
        comparable={i["id"]:model(i["stimulus"]) for i in active if i["operation"]=="reciprocal_domain"}
        self.assertEqual({"m8-f54-c2-7","m8-f54-c2-8","m8-f54-e-2","m8-f54-t-4"},set(comparable))
        self.assertEqual(len(comparable),len(set(comparable.values())))
        self.assertEqual((Q(5),parse("[1,8]"),parse("(-1/2,1/3]")),comparable["m8-f54-t-4"])
        self.assertNotIn(model(stim),comparable.values())
        # The transfer's preimage and final intersection are different:
        # the latter retains the single allowed endpoint 8.
        self.assertEqual(parse("[1,3) union [8,8]"),
                         intersection(parse("(-inf,3) union [8,inf)"),parse("[1,8]")))
        print("MM110_F54_RECIPROCAL_EXPOSURE",json.dumps({"active_f54":len(active),
            "reciprocal_compared":len(comparable),"collisions":0,
            "authority":"BOUNDED_SCREEN_ONLY"},ensure_ascii=False),flush=True)

    def test_p16_f58_mobius_inverse_exclusions(self):
        """Exact two-sided identity and original excluded domains."""
        from fractions import Fraction as Q
        from mm110_interval_checks import parse
        from mm110_composition_checks import verify,matmul,map_image,matrix
        html=(ROOT/"pilot/mm110_m8.html").read_text(encoding="utf8")
        self.assertIn("f(x)=(5x+7)/(x−2), Df=R sin 2; g(y)=(2y+7)/(y−5), Dg=R sin 5.",html)
        fs,gs="5,7,1,-2","2,7,1,-5"
        df,dg="(-inf,2)union(2,inf)","(-inf,5)union(5,inf)"
        f,g=matrix(fs),matrix(gs)
        identity=(Q(17),Q(0),Q(0),Q(17))
        self.assertEqual(identity,matmul(f,g))
        self.assertEqual(identity,matmul(g,f))
        self.assertEqual(parse(dg),map_image(f,parse(df)))
        self.assertEqual(parse(df),map_image(g,parse(dg)))
        def at(m,x):
            a,b,c,d=m;return (a*x+b)/(c*x+d)
        self.assertEqual(Q(3),at(g,at(f,Q(3))))
        self.assertEqual(Q(4),at(f,at(g,Q(4))))
        with self.assertRaises(ZeroDivisionError):at(f,Q(2))
        with self.assertRaises(ZeroDivisionError):at(g,Q(5))
        stim="|".join((fs,gs,df,dg));proof="17,0,0,17|17,0,0,17"
        self.assertEqual("VERIFIED",verify("verify_inverse",stim,proof,"si").status)
        for wrong in ("17,0,0,17|17,1,0,17","0,17,17,0|17,0,0,17"):
            self.assertEqual("REJECTED",verify("verify_inverse",stim,wrong,"si").status)
        cropped="|".join((fs,gs,df,"(-inf,5)union(5,10]"))
        self.assertEqual("REJECTED",verify("verify_inverse",cropped,proof,"si").status)
        self.assertEqual("VERIFIED",verify("verify_inverse",cropped,proof,"dominio").status)
        invalid="|".join((fs,gs,df,"R"))
        self.assertEqual("REJECTED",verify("verify_inverse",invalid,proof,"si").status)
        def key(s):
            m=tuple(map(Q,s.split(",")));k=next(v for v in m if v)
            return tuple(v/k for v in m)
        active={i["id"]:tuple(map(key,i["stimulus"].split("|")[:2]))
                for i in M8["F58"] if i["stage"] in ("C1","C2","T","E")
                and not i.get("retired_from_new_attempts") and i["operation"]=="verify_inverse"}
        self.assertEqual({"m8-f58-"+suffix for suffix in (
            "c1-1","c1-2","c2-1","c2-7","c2-8","c2-9","t-4","e-1","e-2")},set(active))
        self.assertFalse({key(fs),key(gs)}&{k for pair in active.values() for k in pair})
        print("MM110_F58_MOBIUS_EXPOSURE",json.dumps({"compared":len(active),"collisions":0,
            "authority":"BOUNDED_SCREEN_ONLY"}),flush=True)

    def test_p16_f66_extraneous_candidate(self):
        """Check original-domain filtering independently of native answer keys."""
        from fractions import Fraction as Q
        from mm110_exp_log_checks import verify
        from mm110_polygraph_checks import poly
        html=(ROOT/"pilot/mm110_m9.html").read_text(encoding="utf8")
        self.assertIn("log₃(x−30)+log₃(x−38)=2",html)
        self.assertEqual(poly("(x-30)*(x-38)-9"),poly("x^2-68*x+1131"))
        self.assertEqual(poly("(x-29)*(x-39)"),poly("x^2-68*x+1131"))
        self.assertEqual([(Q(-1),Q(-9)),(Q(9),Q(1))],
                         [(x-30,x-38) for x in (Q(29),Q(39))])
        stim="3|2|1:x-30;1:x-38"
        proof="(38,inf)|x^2-68*x+1131|29,39"
        self.assertEqual("VERIFIED",verify("log_eq",stim,proof,"39").status)
        for p,z in ((proof,"29,39"),(proof,"29"),(proof,"vacio"),
                    ("(38,inf)|x^2-68*x+1131|39","39"),
                    ("[38,inf)|x^2-68*x+1131|29,39","39"),
                    ("(-inf,30)union(38,inf)|x^2-68*x+1131|29,39","39")):
            self.assertEqual("REJECTED",verify("log_eq",stim,p,z).status)
        def args(s):
            return {tuple(sorted(poly(term.split(":",1)[1]).items()))
                    for term in s.split("|")[-1].split(";")}
        active={i["id"]:args(i["stimulus"]) for i in M9["F66"]
                if i["stage"] in ("C1","C2","T","E") and not i.get("retired_from_new_attempts")}
        self.assertEqual(15,len(active))
        self.assertFalse(args(stim)&{k for vals in active.values() for k in vals})
        print("MM110_F66_EXTRANEOUS_EXPOSURE",json.dumps({"active_compared":len(active),
            "collisions":0,"authority":"BOUNDED_SCREEN_ONLY"}),flush=True)

    def test_p16_f65_common_base_degeneracy(self):
        """Normalize dependent bases and preserve the zero-coefficient distinction."""
        from fractions import Fraction as Q
        from mm110_exp_log_checks import verify,logs
        html=(ROOT/"pilot/mm110_m9.html").read_text(encoding="utf8")
        cases=[("2x−4","3,-6,2,-4","R","vacio"),
               ("2x−3","3,-6,2,-3","vacio","R"),
               ("x+1","3,-6,1,1","5","7/2")]
        def key(stim):
            a,b,coefs=stim.split("|")
            m,n,u,v=map(Q,coefs.split(","))
            # Exact two-sided exponent vectors, retaining the individual
            # normalized powers, rather than merely equivalent solutions.
            def side(base,m,n):
                return tuple(sorted((p,k*m,k*n) for p,k in logs(Q(base)).items()))
            return tuple(sorted((side(a,m,n),side(b,u,v))))
        exposed=set()
        for rhs,proof,solution,wrong in cases:
            self.assertIn("25^(3x−6)=125^("+rhs+")",html)
            stim="25|125|"+proof
            m,n,u,v=map(Q,proof.split(","))
            D,N=2*m-3*u,3*v-2*n
            self.assertEqual(solution,("R" if not N else "vacio") if not D else str(N/D))
            self.assertEqual("VERIFIED",verify("exp_eq",stim,proof,solution).status)
            self.assertEqual("REJECTED",verify("exp_eq",stim,proof,wrong).status)
            self.assertEqual("REJECTED",verify("exp_eq",stim,"6,-12,6,-12",solution).status)
            exposed.add(key(stim))
        self.assertEqual(3,len(exposed))
        self.assertEqual(key("25|125|3,-6,2,-4"),key("5|5|6,-12,6,-12"))
        active=[i for i in M9["F65"] if i["stage"] in ("C1","C2","T","E")
                and not i.get("retired_from_new_attempts")]
        self.assertEqual(17,len(active))
        comparable={i["id"]:key(i["stimulus"]) for i in active if i["operation"]=="exp_eq"}
        self.assertEqual({"m9-f65-"+suffix for suffix in (
            "c1-1","c1-2","c2-1","c2-3","c2-4","t-4","e-1","e-3")},set(comparable))
        self.assertFalse(exposed&set(comparable.values()))
        print("MM110_F65_COMMON_BASE_EXPOSURE",json.dumps({"active_f65":len(active),
            "exp_eq_compared":len(comparable),"collisions":0,
            "authority":"BOUNDED_SCREEN_ONLY"}),flush=True)

    def test_p16_f67_recovery_preimage(self):
        """Recover a complete preimage, not a single arbitrary time."""
        from fractions import Fraction as Q
        from mm110_exp_log_checks import verify
        html=(ROOT/"pilot/mm110_m9.html").read_text(encoding="utf8")
        self.assertIn("M(t)=75·1^(t/5) g",html)
        self.assertIn("M(t)=75·4^(t/5) g",html)
        self.assertEqual([75,300,1200],[75*4**i for i in range(3)])
        self.assertEqual(Q(5,2),Q(5)*Q(1,2))
        cases=[
            ("recover","75,1,5","[0,15)","75","todo","0"),
            ("discrete_recover","75,1,5","0,5,10","75","0,5,10","5"),
            ("discrete_recover","75,1,5","0,5,10","76","vacio","0"),
            ("recover","75,4,5","[0,15)","150","5/2","5"),
            ("discrete_recover","75,4,5","0,5,10","150","vacio","5/2"),
        ]
        for op,params,dom,target,solution,wrong in cases:
            stim="|".join((params,dom,target,"h,g"))
            proof="|".join((params,dom,"h","g"))
            self.assertEqual("VERIFIED",verify(op,stim,proof,solution).status)
            self.assertEqual("REJECTED",verify(op,stim,proof,wrong).status)
            self.assertEqual("REJECTED",verify(op,stim,proof[:-1]+"L",solution).status)
        # Compare entire initial value/factor/period triples conservatively
        # across all bounded factor-model operations, irrespective of target.
        exposed={(Q(75),Q(b),Q(5)) for b in (1,4)}
        active=[i for i in M9["F67"] if i["stage"] in ("C1","C2","T","E")
                and not i.get("retired_from_new_attempts")]
        self.assertEqual(20,len(active))
        comparable={i["id"]:tuple(map(Q,i["stimulus"].split("|")[0].split(",")))
                    for i in active if i["operation"] in ("model","recover","recover_rounded",
                                                         "discrete_model","discrete_recover")}
        self.assertEqual(11,len(comparable))
        self.assertFalse(exposed&set(comparable.values()))
        print("MM110_F67_RECOVERY_EXPOSURE",json.dumps({"active_f67":len(active),
            "factor_models_compared":len(comparable),"collisions":0,
            "authority":"BOUNDED_SCREEN_ONLY"}),flush=True)

    def test_p07_m8_m9_cross_family_model_and_argument_independence(self):
        """Bounded cross-operation review: original models, not answer equivalence.
        Model-only collisions are conservative candidates; distinct domains
        and tasks are retained in the underlying contracts.
        """
        from fractions import Fraction as Q
        from tempfile import TemporaryDirectory
        from mm110_semantic_screen import polynomial
        from mm110_composition_checks import poly
        from mm110_f01_oracle import mul
        from mm110_m8_store import Store as S8
        from mm110_m9_store import Store as S9
        from mm110_m8_assess import assess as a8
        from mm110_m9_assess import assess as a9
        def matrix_key(s):
            v=tuple(map(Q,s.split(",")));k=next(x for x in v if x)
            return ("matrix",tuple(x/k for x in v))
        def arg_key(s):return ("argument",polynomial(poly(s)))
        def keys(mod,i):
            op,s=i["operation"],i["stimulus"].split("|")
            if mod==8:
                if op in ("inject_mobius","inverse_matrix"):return [matrix_key(s[0])]
                if op=="verify_inverse":return [matrix_key(s[0]),matrix_key(s[1])]
                if op in ("inject_affine","inverse_sets","recover_discrete"):
                    return [matrix_key(s[0]+",0,1")]
                if op=="inverse_point":return [matrix_key(s[1]+",0,1")]
                if op=="calibrate":
                    a,b,c,d=map(Q,s[0].split(","))
                    return [matrix_key(f"{a*c},{c*b+d},0,1")]
            else:
                if op in ("log_value","change_base","log_rounded"):
                    return [("log-value",s[0],Q(s[1]))]
                if op=="log_domain":return [arg_key(s[1])]
                if op=="log_square":return [("argument",polynomial(mul(poly(s[0]),poly(s[0]))))]
                if op=="log_expand":return [arg_key(s[1]),arg_key(s[2])]
                if op in ("log_laws","log_eq"):
                    terms=s[-1].split(";");n={0:Q(1)};d={0:Q(1)}
                    for term in terms:
                        exponent,expr=term.split(":",1);e=int(exponent);p=poly(expr)
                        for _ in range(abs(e)):
                            if e>0:n=mul(n,p)
                            else:d=mul(d,p)
                    return [("argument",polynomial(n)),("argument",polynomial(d))]
            return []
        cases=[[8,"m8-f55-c2-7","m8-f55-c2-9"],[8,"m8-f58-c2-2","m8-f58-c2-7"],[8,"m8-f58-c2-3","m8-f58-c2-8"],[8,"m8-f58-c2-4","m8-f58-c2-9"],[9,"m9-f63-c2-3","m9-f63-c2-5"],[9,"m9-f63-e-3","m9-f63-e-4"],[8,"m8-f58-a-1","m8-f58-a-2"],[8,"m8-f59-c2-3","m8-f59-c2-5"],[9,"m9-f64-e-1","m9-f64-e-4"],[9,"m9-f66-c2-3","m9-f66-c2-8"],[9,"m9-f66-c2-4","m9-f66-c2-9"],[9,"m9-f66-t-1","m9-f66-t-7"],[9,"m9-f66-t-3","m9-f66-t-7"],[9,"m9-f66-t-2","m9-f66-t-4"],[9,"m9-f66-e-3","m9-f66-e-4"],[9,"m9-f64-c2-7","m9-f64-c2-10"]]
        pools={8:M8,9:M9};classes={8:(S8,a8),9:(S9,a9)}
        active=defaultdict(set);by_id={};uncovered=Counter();compared=Counter()
        for mod,pool in pools.items():
            for rows in pool.values():
                for i in rows:
                    by_id[i["id"]]=i
                    if i.get("retired_from_new_attempts"):continue
                    kk=keys(mod,i)
                    if not kk:uncovered["M"+str(mod)]+=1;continue
                    compared["M"+str(mod)]+=1
                    for k in set(kk):
                        # Constant 1 is the trivial denominator, not a stimulus leak.
                        if k==arg_key("1"):continue
                        active[(mod,k)].add(i["id"])
        self.assertEqual(matrix_key("2,1,1,-3"),matrix_key("-4,-2,-2,6"))
        self.assertNotEqual(matrix_key("2,1,1,-3"),matrix_key("2,1,1,-4"))
        self.assertEqual(arg_key("(x-1)*(x+2)"),arg_key("x^2+x-2"))
        self.assertNotEqual(arg_key("(x-1)*(x+2)"),arg_key("(x-1)^2"))
        # Visible guided F54 model and reviewed M9 logarithmic argument originals.
        self.assertEqual(matrix_key("-1,4,0,1"),keys(8,by_id["m8-f58-c2-2"])[0])
        self.assertIn(arg_key("(x+1)^2"),keys(9,by_id["m9-f64-c2-7"]))
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"model-independence.sqlite"
            for mod,old,new in cases:
                Store,assess=classes[mod];f=old.split("-")[1].upper();store=Store(db,f)
                ids={i["id"] for i in store.bank}
                self.assertNotIn(old,ids);self.assertIn(new,ids)
                self.assertTrue(store.index[old]["retired_from_new_attempts"])
                # The unit denominator was already excluded from the active
                # index: apply the same rule to replacement comparisons.
                # Nontrivial arguments still require strict disjointness.
                old_keys=set(keys(mod,by_id[old]))-{arg_key("1")}
                new_keys=set(keys(mod,by_id[new]))-{arg_key("1")}
                self.assertTrue(old_keys and new_keys,(old,new))
                self.assertFalse(old_keys&new_keys,(old,new))
                for k in new_keys:
                    self.assertEqual({new},active[(mod,k)],(new,k))
                for ident in (old,new):
                    i=store.index[ident];p,z=i["expected"]
                    self.assertTrue(assess(ident,z,i["correct_reason"],p)["accepted"],ident)
        self.assertEqual({"m8-f57-t-4"},active[(8,matrix_key("3,5,1,-2"))])
        self.assertTrue(by_id["m8-f57-t-1"]["retired_from_new_attempts"])
        self.assertEqual({"m8-f55-t-4"},active[(8,matrix_key("5,-4,2,-6"))])
        self.assertTrue(by_id["m8-f55-t-2"]["retired_from_new_attempts"])
        for ident in ("m9-f62-t-4","m9-f64-t-4"):
            self.assertTrue(by_id[ident[:-1]+"1"]["retired_from_new_attempts"])
            for k in keys(9,by_id[ident]):
                self.assertEqual({ident},active[(9,k)])
        collisions=[{"module":mod,"ids":sorted(ids)} for (mod,k),ids in active.items() if len(ids)>1]
        # Even the earlier permissible partial-factor overlap is now separated.
        self.assertFalse(collisions,collisions)
        print("MM110_P07_M8_M9_MODEL_ARGUMENT_REVIEW",json.dumps({"compared":compared,
            "outside_bounded_scope":uncovered,"remaining_model_candidates":collisions,
            "replacements":cases,"authority":"SCREEN_ONLY_NO_ACADEMIC_PASS"},ensure_ascii=False),flush=True)

    def test_p07_m6_cross_family_graph_independence(self):
        """Compare the complete affine stimulus, not the requested answer.
        Preserve open endpoints; normalize reordering and adjacent identical
        rules. Singleton rules are normalized to their actual value.
        """
        from fractions import Fraction as Q
        from tempfile import TemporaryDirectory
        from mm110_function_checks import rules,canonical,endpoint_graph
        from mm110_m6_store import Store
        from mm110_m6_assess import assess
        from mm110_m6_cumulative import Cumulative
        def key(rr):
            grouped=defaultdict(list)
            for d,m,b in rr:
                for i in d:
                    if i.lo is not None and i.lo==i.hi:
                        grouped[(Q(0),m*i.lo+b)].append(i)
                    else:grouped[(m,b)].append(i)
            return frozenset((m,b,canonical(ds)) for (m,b),ds in grouped.items())
        def graph_key(s):return key(rules(s))
        def item_key(i):
            op=i["operation"];p=i["stimulus"].split("#")
            if op in ("relation_graph","construct_transform"):return graph_key(p[1])
            if op in ("preimage","projection","graph_read","rate","variation","extrema",
                      "local_extremum","variation_segments","piecewise","discrete_piecewise",
                      "construct_piecewise"):return graph_key(p[0])
            return None
        self.assertEqual(graph_key("[0,2]|1|0;(2,4]|1|0"),graph_key("[0,4]|1|0"))
        self.assertNotEqual(graph_key("[0,2)|1|0;(2,4]|1|0"),graph_key("[0,4]|1|0"))
        self.assertEqual(graph_key("[2,2]|3|1"),graph_key("[2,2]|0|7"))
        exposed=defaultdict(set)
        # Exact complete graphs reconstructed from reviewed F39/F40 guides
        # and diagnostic source prompts (explicit endpoint coordinates).
        for segments,source in [
            ("-4,2,0,-2,open,closed;0,-2,3,1,closed,closed","F39:base"),
            ("-2,-1,4,5,closed,open","F39:withdrawal"),
            ("-5,3,-1,3,open,closed;-1,3,2,-2,closed,open;3,1,5,4,closed,closed","F39-proyeccion-huecos"),
            ("-2,6,4,6,open,closed","F39-proyeccion-huecos:withdrawal"),
            ("-4,8,2,2,open,closed","probe-f39-proyeccion-tramo-1"),
            ("1,-6,5,-6,open,open","probe-f39-proyeccion-tramo-2"),
            ("-3,4,1,-4,closed,closed;1,-4,5,2,closed,closed","F40:base"),
            ("-6,2,-2,6,closed,closed;-2,6,1,6,closed,closed;1,6,5,-2,closed,open","F40-meseta-extremo"),
            ("-4,8,2,8,open,closed","F40-meseta-extremo:withdrawal"),
            ("-4,1,0,7,closed,closed;0,7,3,7,closed,closed;3,7,6,2,closed,closed","probe-f40-lugar-extremo-1"),
            ("-5,0,-2,6,closed,closed;-2,6,4,1,closed,closed","probe-f40-lugar-extremo-2"),
        ]:exposed[key(endpoint_graph(segments))].add(source)
        for rs,source in [
            ("[0,3)|2|12;[3,6]|1|20","F43:base"),
            ("[0,4)|5|0;[4,10]|2|15","F43:withdrawal"),
            ("[0,4)|2|6;[4,9]|-1|22","F43-frontera-salto"),
            ("[0,5)|3|2;[5,8]|-1|20","F43-frontera-salto:withdrawal"),
            ("[-3,0)|1|2;(0,4]|2|-1","F43-huecos-solapamientos:A"),
            ("[-2,2]|1|1;[1,4]|-1|5","F43-huecos-solapamientos:B"),
            ("[-4,1)|1|2;(1,7]|3|0","probe-f43-cobertura-frontera-1"),
            ("(-6,-2]|2|0;(-2,4]|1|-3","probe-f43-cobertura-frontera-2"),
        ]:exposed[graph_key(rs)].add(source)
        active=defaultdict(list);by_id={};compared=Counter();outside=Counter()
        for f,pool in M6.items():
            for i in pool:
                by_id[i["id"]]=i
                if i.get("retired_from_new_attempts"):continue
                k=item_key(i)
                if k is None:outside[f]+=1;continue
                compared[f]+=1;active[k].append(i)
                if i["stage"] in ("A","B"):exposed[k].add(i["id"])
        # New autonomous graphs must be novel as complete mathematical stimuli.
        for ident in ["m6-f36-t-3","m6-f37-t-3","m6-f39-t-3","m6-f39-t-4","m6-f40-t-3","m6-f40-t-4","m6-f42-t-5"]:
            k=item_key(by_id[ident]);self.assertNotIn(k,exposed)
            self.assertEqual({ident},{i["id"] for i in active[k]})
        pairs=[["m6-f37-c2-3","m6-f37-c2-5"],["m6-f40-e-2","m6-f40-e-4"]]
        self.assertEqual(item_key(by_id[pairs[0][0]]),item_key(by_id["m6-f40-a-1"]))
        self.assertEqual(item_key(by_id[pairs[1][0]]),item_key(by_id["m6-f39-c2-3"]))
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"m6-graph-independence.sqlite"
            for old,new in pairs:
                f=old.split("-")[1].upper();store=Store(db,f)
                ids={i["id"] for i in store.bank}
                self.assertNotIn(old,ids);self.assertIn(new,ids)
                self.assertIn(old,Cumulative.index)
                self.assertNotIn(old,{i["id"] for i in Cumulative.pools[f]})
                nk=item_key(by_id[new])
                self.assertNotEqual(item_key(by_id[old]),nk)
                self.assertNotIn(nk,exposed)
                self.assertEqual({new},{i["id"] for i in active[nk]})
                for ident in (old,new):
                    i=store.index[ident];p,z=i["expected"]
                    self.assertTrue(assess(ident,z,i["correct_reason"],p)["accepted"],ident)
        assisted=[{"id":i["id"],"sources":sorted(exposed[k])} for k,rows in active.items()
                  if k in exposed for i in rows if i["stage"] not in ("A","B")]
        cross_role=[sorted({i["id"] for i in rows}) for rows in active.values()
                    if any(i["stage"]=="E" for i in rows) and any(i["stage"]!="E" for i in rows)]
        print("MM110_P07_M6_GRAPH_REVIEW",json.dumps({"compared":compared,"outside_graph_scope":outside,
            "guided_or_assisted_candidates":assisted,"cross_role_candidates":cross_role,
            "replacements":pairs,"authority":"SCREEN_ONLY_NO_ACADEMIC_PASS"},ensure_ascii=False),flush=True)

    def test_p07_m6_non_graph_model_review(self):
        """Complement the 61 complete affine graphs with exact non-graph keys.
        A shared model, restriction, or transformation component is a review
        candidate, not mathematical task equivalence or academic acceptance.
        """
        from fractions import Fraction as Q
        from tempfile import TemporaryDirectory
        from mm110_interval_checks import parse
        from mm110_m6_store import Store
        from mm110_m6_assess import assess
        from mm110_m6_cumulative import Cumulative
        graph_ops={"relation_graph","construct_transform","preimage","projection","graph_read","rate",
            "variation","extrema","local_extremum","variation_segments","piecewise","discrete_piecewise",
            "construct_piecewise"}
        names={"x":"identidad","2":"constante_no_nula","0":"cero","abs(x)":"valor_absoluto",
            "x^2":"cuadratica","x^3":"cubica","sqrt(x)":"raiz","1/x":"reciproca"}
        def numbers(s):return tuple(map(Q,s.split(",")))
        def polynomial(s):
            c=list(numbers(s))
            while len(c)>1 and not c[-1]:c.pop()
            return ("polynomial-model",tuple(c))
        def relation(d,rows):
            return ("finite-relation",frozenset(d),frozenset(tuple(x) for x in rows))
        def radical(a,b,c):return ("radical-quotient",Q(a),Q(b),Q(c))
        def generator(name,ds="R"):return ("generator",names.get(name,name),parse(ds))
        def point_horizontal(b,h,u):return ("point-horizontal",Q(b),Q(h),Q(u))
        def set_horizontal(b,h,ds):return ("set-horizontal",Q(b),Q(h),parse(ds))
        def set_vertical(a,k,rs):return ("set-vertical",Q(a),Q(k),parse(rs))
        def keys(i):
            op,s=i["operation"],i["stimulus"]
            if op=="relation":
                d,rows=s.split("|")
                return [relation(numbers(d),[numbers(x) for x in rows.split(";")])]
            if op=="vertical":
                x,y,z=numbers(s);return [("vertical",x,frozenset((y,z)))]
            if op in ("evaluate","shift_evaluate"):return [polynomial(s.split("|")[0])]
            if op in ("restricted_domain","discrete_domain"):return [radical(*s.split("|")[:3])]
            if op=="hole_domain":
                x,ds=s.split("|");return [("hole-restriction",Q(x),parse(ds))]
            if op in ("generator","generator_match","generator_restricted"):
                parts=s.split("#");return [generator(*parts)]
            if op=="transform_point":
                a,b,h,k,u,v=numbers(s)
                return [("point-transform",a,b,h,k,u,v),point_horizontal(b,h,u)]
            if op=="transform_sets":
                coeff,ds,rs=s.split("#");a,b,h,k=numbers(coeff)
                return [set_horizontal(b,h,ds),set_vertical(a,k,rs)]
            return []
        exposed=defaultdict(set)
        def add(k,source):exposed[k].add(source)
        for d,rows,source in [
            ([-2,0,2,4],[[-2,3],[0,3],[2,1],[2,-1]],"F36:base"),
            ([1,2,3],[[1,0],[2,0],[3,0],[3,4]],"F36:withdrawal"),
            ([1,2,3],[[1,7],[2,7],[3,7]],"F36-unicidad:A"),
            ([1,2,3],[[1,7],[2,7],[2,9]],"F36-unicidad:B"),
            ([-1,0,1],[[-1,2],[0,4],[1,2],[1,2]],"F36-unicidad:withdrawal"),
            ([-2,4],[[-2,7],[4,7]],"probe-f36-unicidad-declarada-1"),
            ([1,3],[[1,2],[1,5],[3,2]],"probe-f36-unicidad-declarada-2")
        ]:add(relation(d,rows),source)
        for coeff,source in [
            ("0,-2,1","F37:base"),("-3,0,2","F37:withdrawal"),
            ("-8,0,2","F37-preimagen"),("-6,0,3","F37-preimagen:withdrawal"),
            ("0,3,1","probe-f37-foundation-1"),("0,-1,2","probe-f37-foundation-2"),
            ("25,10,1","probe-f37-preimagen-completa-1"),("3,-4","probe-f37-preimagen-completa-2")
        ]:add(polynomial(coeff),source)
        for a,b,c,source in [
            (1,3,2,"F38:base"),(-1,5,-1,"F38:withdrawal"),
            (3,12,6,"probe-f38-restricciones-conjuntas-1"),
            (-2,14,-5,"probe-f38-restricciones-conjuntas-2")
        ]:add(radical(a,b,c),source)
        # Pure radicals / reciprocal radicals are not quotient models.
        # A shared boundary alone is not an identical complete restriction.
        for name,ds,source in [
            ("abs(x)","R","F41:base"),("x^3","R","F41:withdrawal"),
            ("sqrt(x)","R","F41-generatrices:A"),("1/x","R","F41-generatrices:B"),
            ("x^2","R","F41-generatrices:C"),("x^3","R","F41-generatrices:D"),
            ("1/x","R","F41-generatrices:withdrawal"),("x^3","R","probe-f41-function-parity-2"),
            ("sqrt(x)","[-4,6]","probe-f41-generatrices-dominio-3"),
            ("1/x","[-3,5)","probe-f41-generatrices-dominio-4")
        ]:add(generator(name,ds),source)
        for b,h,u,source in [
            (2,1,-4,"F42:base:P"),(2,1,2,"F42:base:Q"),(3,-2,6,"F42:withdrawal"),
            (4,3,8,"probe-f42-foundation-1"),(3,-4,-6,"probe-f42-foundation-2")
        ]:add(point_horizontal(b,h,u),source)
        add(set_horizontal(-2,1,"[-4,2)"),"F42-escala-reflexion")
        add(set_vertical(-3,4,"(-1,5]"),"F42-escala-reflexion")
        add(set_horizontal(-4,-2,"[-8,4)"),"F42-escala-reflexion:withdrawal")
        add(set_vertical(-2,7,"[-3,5)"),"probe-f42-transformacion-rango-1")
        add(set_vertical(3,-8,"(1,6]"),"probe-f42-transformacion-rango-2")
        self.assertEqual(polynomial("1,2,0"),polynomial("1,2"))
        self.assertNotEqual(generator("x^2","[-2,2]"),generator("x^2","[-2,2)"))
        self.assertNotEqual(radical(3,6,2),radical(3,6,-2))
        active=defaultdict(list);by_id={};compared=Counter();uncovered=[]
        for f,pool in M6.items():
            for i in pool:
                by_id[i["id"]]=i
                if i.get("retired_from_new_attempts") or i["operation"] in graph_ops:continue
                kk=keys(i)
                if not kk:uncovered.append(i["id"]);continue
                compared[f]+=1
                for k in kk:
                    active[k].append(i)
                    if i["stage"] in ("A","B"):exposed[k].add(i["id"])
        self.assertFalse(uncovered,uncovered)
        self.assertEqual(66,sum(compared.values()))
        for ident in ["m6-f37-t-4","m6-f38-t-3","m6-f41-t-3"]:
            for k in keys(by_id[ident]):
                self.assertNotIn(k,exposed)
                self.assertEqual({ident},{i["id"] for i in active[k]})
        old,new="m6-f38-c2-6","m6-f38-c2-7"
        self.assertEqual(keys(by_id[old]),keys(by_id["m6-f38-c2-4"]))
        nk=keys(by_id[new])[0]
        self.assertNotIn(nk,exposed)
        self.assertEqual({new},{i["id"] for i in active[nk]})
        with TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"non-graph.sqlite","F38")
            ids={i["id"] for i in store.bank}
            self.assertNotIn(old,ids);self.assertIn(new,ids)
            self.assertIn(old,Cumulative.index)
            self.assertNotIn(old,{i["id"] for i in Cumulative.pools["F38"]})
            for ident in (old,new):
                i=store.index[ident];p,z=i["expected"]
                self.assertTrue(assess(ident,z,i["correct_reason"],p)["accepted"],ident)
        assisted=[{"id":i["id"],"sources":sorted(exposed[k])} for k,rows in active.items()
                  if k in exposed for i in rows if i["stage"] not in ("A","B")]
        cross_role=[sorted({i["id"] for i in rows}) for rows in active.values()
                    if any(i["stage"]=="E" for i in rows) and any(i["stage"]!="E" for i in rows)]
        print("MM110_P07_M6_NON_GRAPH_REVIEW",json.dumps({"compared":compared,"uncovered":uncovered,
            "guided_or_assisted_candidates":assisted,"cross_role_candidates":cross_role,
            "references":len({source for sources in exposed.values() for source in sources if not source.startswith("m6-")}),
            "replacements":[[old,new]],"authority":"SCREEN_ONLY_NO_ACADEMIC_PASS"},ensure_ascii=False),flush=True)

    def test_p07_m8_m9_remaining_operation_input_review(self):
        """Complement 38 M8 and 46 M9 earlier reviewed inputs.
        Compare exact complete models/domains or explicitly bounded components.
        Report shared components without equating distinct tasks.
        """
        from fractions import Fraction as Q
        from tempfile import TemporaryDirectory
        from mm110_semantic_screen import polynomial
        from mm110_composition_checks import poly
        from mm110_interval_checks import parse
        from mm110_function_checks import rules,canonical
        from mm110_m8_store import Store
        from mm110_m8_assess import assess
        from mm110_m8_cumulative import Cumulative
        prior8={"inject_mobius","inverse_matrix","verify_inverse","inject_affine","inverse_sets",
            "recover_discrete","inverse_point","calibrate"}
        prior9={"log_value","change_base","log_rounded","log_domain","log_square","log_expand","log_laws","log_eq"}
        def nums(s):return tuple(map(Q,s.split(",")))
        def pk(s):return polynomial(poly(s))
        def quadratic(a,h,k,ds):
            a,h,k=map(Q,(a,h,k))
            return ("quadratic-domain",(a,-2*a*h,a*h*h+k),parse(ds))
        def table(s):return frozenset(nums(t) for t in s.split(";"))
        def graph(s):
            groups=defaultdict(list)
            for ds,m,b in rules(s):
                for i in ds:
                    p=(Q(0),m*i.lo+b) if i.lo is not None and i.lo==i.hi else (m,b)
                    groups[p].append(i)
            return ("graph",frozenset((m,b,canonical(d)) for (m,b),d in groups.items()))
        def exp_model(base,A,h,k):
            a=base if base=="e" else Q(base)
            A,h,k=map(Q,(A,h,k))
            # For rational bases and bounded integral shift, normalize
            # A*a^(x-h)+k to C*a^x+k exactly; keep other cases symbolic.
            if a!="e" and h.denominator==1 and abs(h)<=16:
                return ("exponential",a,A*a**(-int(h)),Q(0),k)
            return ("exponential",a,A,h,k)
        def log_model(a,A,B,h,k):
            return ("log-graph",a if a=="e" else Q(a),Q(A),Q(B),Q(h),Q(k))
        def keys(mod,i):
            op,s=i["operation"],i["stimulus"]
            if mod==8:
                if op in ("chain","compose"):
                    v=s.split("|");return [("composition",pk(v[0]),pk(v[1]))]
                if op in ("table_chain","table_domain"):
                    v=s.split("|");return [("table-composition",table(v[0]),table(v[1]))]
                if op=="decompose":
                    expr,ds=s.split("|");return [("polynomial-domain",pk(expr),parse(ds))]
                if op=="affine_domain":
                    ab,gd,fd=s.split("|");return [("affine-preimage",nums(ab),parse(gd),parse(fd))]
                if op=="sqrt_domain":
                    ab,c,ds=s.split("|");return [("radical-preimage",nums(ab),Q(c),parse(ds))]
                if op=="reciprocal_domain":
                    c,gd,fd=s.split("|");return [("reciprocal-preimage",Q(c),parse(gd),parse(fd))]
                if op in ("quad_domain","inject_quad","inverse_quad","verify_branch","recover_quad"):
                    v=s.split("|");return [quadratic(*nums(v[0]),v[1])]
                if op in ("inject_table","inverse_pairs"):return [("finite-function",table(s))]
                if op in ("construct_inverse","construct_inverse_relation"):return [graph(s)]
            else:
                if op=="power":return [("power",nums(s))]
                if op=="base_valid":return [("base",Q(s))]
                if op=="sequence":return [("sequence",nums(s))]
                if op in ("exp_graph","exp_eval","exp_cut","exp_rounded"):
                    a,v=s.split("|")[:2];A,h,k=nums(v)[:3];return [exp_model(a,A,h,k)]
                if op=="construct_exp":
                    k,y0,y1=nums(s);A=y0-k;return [exp_model((y1-k)/A,A,0,k)]
                if op=="log_identity":
                    name,ds=s.split("|");return [("log-identity",name,parse(ds))]
                if op=="log_graph":
                    a,v=s.split("|");return [log_model(a,*nums(v))]
                if op=="construct_log":
                    a,v=s.split("|");h,B,y1,ya=nums(v);return [log_model(a,ya-y1,B,h,y1)]
                if op=="exp_eq":
                    a,b,v=s.split("|");m,n,u,w=nums(v)
                    base=lambda x:x if x=="e" else Q(x)
                    return [("exponential-equation",frozenset(((base(a),m,n),(base(b),u,w))))]
                if op in ("exp_level","exp_level_rounded"):
                    a,v=s.split("|")[:2];return [("exponential-level",a if a=="e" else Q(a),nums(v))]
                if op in ("model","recover","discrete_model","discrete_recover","recover_rounded"):
                    v=s.split("|");discrete=op.startswith("discrete")
                    ds=("finite",frozenset(nums(v[1]))) if discrete else ("interval",parse(v[1]))
                    return [("growth-model",nums(v[0]),ds)]
                if op=="compound":
                    P,r,n,t=nums(s);return [("compound-model",P,r,n,t),("rate-component",r,n)]
                if op=="continuous":return [("continuous-model",nums(s))]
                if op=="effective":return [("rate-component",*nums(s))]
            return []
        self.assertEqual(quadratic(2,1,3,"[1,4]"),quadratic(Q(2),Q(1),Q(3),"[1,4]"))
        self.assertNotEqual(quadratic(2,1,3,"[1,4]"),quadratic(2,1,3,"[1,4)"))
        self.assertEqual(exp_model("2",4,2,3),exp_model("2",1,0,3))
        self.assertNotEqual(exp_model("2",4,2,3),exp_model("2",4,2,4))
        self.assertEqual(table("1,2;3,4"),table("3,4;1,2"))
        self.assertEqual(graph("[0,1]|2|1;(1,2]|2|1"),graph("[0,2]|2|1"))
        exposed=defaultdict(set)
        def expose(mod,k,source):exposed[(mod,k)].add(source)
        # Reviewed visible examples and probes, with their actual original
        # model/domain. Where only a component is shared, report a candidate.
        for f,g,source in [
            ("2*x-1","x+4","F52:base"),("x^2","x-2","F52:withdrawal"),
            ("3*x+2","x-4","probe-f52-foundation-1"),("x^2","x+3","probe-f52-foundation-2"),
            ("x^2+1","3*x-2","F53:base"),("x^2-7","x-3","F53-descomposicion:withdrawal"),
            ("2*x^2-x","x-4","probe-f53-composicion-coef-1"),
            ("x^2+3*x","2*x-5","probe-f53-composicion-coef-2")
        ]:expose(8,("composition",pk(f),pk(g)),source)
        for a,h,k,ds,source in [
            (1,1,0,"R","F55:base"),(1,0,0,"[0,inf)","F55:withdrawal"),
            (1,-2,0,"R","F55-rama-inyectiva"),(1,1,0,"(-inf,1]","F55-rama-inyectiva:withdrawal"),
            (1,4,0,"(-inf,4]","probe-f55-rama-cuadratica-1"),(1,-3,0,"[-3,inf)","probe-f55-rama-cuadratica-2"),
            (1,0,0,"[0,inf)","F58-identidad-restringida"),(1,0,0,"(-inf,0]","F58-identidad-restringida:withdrawal"),
            (1,0,0,"(-inf,0]","probe-f58-identidad-rama-2")
        ]:expose(8,quadratic(a,h,k,ds),source)
        for a,A,h,k,source in [
            ("3",-2,0,5,"F61:base"),("1/2",4,0,-7,"F61:withdrawal"),
            ("1/2",-3,1,4,"F61-orientacion-doble"),("5",-2,0,1,"F61-orientacion-doble:withdrawal"),
            ("2",3,0,-8,"probe-f61-foundation-1"),("5",-4,0,9,"probe-f61-foundation-2"),
            ("1/3",5,0,6,"probe-f61-rango-exponencial-1"),("2",-7,0,-4,"probe-f61-rango-exponencial-2")
        ]:expose(9,exp_model(a,A,h,k),source)
        for a,A,B,h,k,source in [
            ("2",1,-2,3,0,"F63:base"),("5",1,3,-3,0,"F63:withdrawal"),
            ("2",1,5,4,0,"probe-f63-foundation-1"),("3",1,-4,3,0,"probe-f63-foundation-2")
        ]:expose(9,log_model(a,A,B,h,k),source)
        for seq,source in [
            ("3,6,12,24","probe-f60-factor-1"),("81,27,9,3","probe-f60-factor-2")
        ]:expose(9,("sequence",nums(seq)),source)
        for coeff,source in [
            ("25/4,-3/2","F60-exponente-racional:withdrawal"),("64,-2/3","probe-f60-potencia-fraccionaria-1"),
            ("9/16,-3/2","probe-f60-potencia-fraccionaria-2")
        ]:expose(9,("power",nums(coeff)),source)
        active=defaultdict(list);by_id={};compared=Counter();uncovered=[]
        for mod,pools,prior in [(8,M8,prior8),(9,M9,prior9)]:
            for pool in pools.values():
                for i in pool:
                    by_id[i["id"]]=i
                    if i.get("retired_from_new_attempts") or i["operation"] in prior:continue
                    kk=keys(mod,i)
                    if not kk:uncovered.append(i["id"]);continue
                    compared["M"+str(mod)]+=1
                    for k in kk:
                        active[(mod,k)].append(i)
                        if i["stage"] in ("A","B"):expose(mod,k,i["id"])
        self.assertFalse(uncovered,uncovered)
        self.assertEqual({"M8":86,"M9":92},dict(compared))
        for historical,ident in (("m9-f60-t-2","m9-f60-t-4"),("m9-f65-t-1","m9-f65-t-5"),("m9-f67-t-2","m9-f67-t-4")):
            self.assertTrue(by_id[historical]["retired_from_new_attempts"])
            k=keys(9,by_id[ident])[0]
            self.assertNotIn((9,k),exposed)
            self.assertEqual({ident},{i["id"] for i in active[(9,k)]})
        recovery=by_id["m8-f59-t-4"]
        recovery_key=keys(8,recovery)[0]
        self.assertTrue(by_id["m8-f59-t-2"]["retired_from_new_attempts"])
        self.assertNotIn((8,recovery_key),exposed)
        self.assertEqual({recovery["id"]},{i["id"] for i in active[(8,recovery_key)]})
        branch=by_id["m8-f58-t-5"]
        branch_key=keys(8,branch)[0]
        self.assertTrue(by_id["m8-f58-t-1"]["retired_from_new_attempts"])
        self.assertNotIn((8,branch_key),exposed)
        self.assertEqual({branch["id"]},{i["id"] for i in active[(8,branch_key)]})
        for ident in ("m8-f52-t-4","m8-f53-t-4"):
            candidate=by_id[ident]
            k=keys(8,candidate)[0]
            self.assertNotIn((8,k),exposed)
            self.assertEqual({ident},{i["id"] for i in active[(8,k)]})
            self.assertTrue(by_id[ident[:-1]+"2"]["retired_from_new_attempts"])
        candidate=by_id["m8-f54-t-4"]
        k=keys(8,candidate)[0]
        self.assertEqual(("reciprocal-preimage",Q(5),parse("[1,8]"),parse("(-1/2,1/3]")),k)
        self.assertNotIn((8,k),exposed)
        self.assertEqual({candidate["id"]},{i["id"] for i in active[(8,k)]})
        self.assertTrue(by_id["m8-f54-t-2"]["retired_from_new_attempts"])
        old,new="m8-f59-c2-1","m8-f59-c2-6"
        self.assertEqual(keys(8,by_id[old]),keys(8,by_id["m8-f57-c2-3"]))
        nk=keys(8,by_id[new])[0]
        self.assertNotIn((8,nk),exposed)
        self.assertEqual({new},{i["id"] for i in active[(8,nk)]})
        with TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"remaining.sqlite","F59")
            ids={i["id"] for i in store.bank}
            self.assertNotIn(old,ids);self.assertIn(new,ids)
            self.assertIn(old,Cumulative.index)
            self.assertNotIn(old,{i["id"] for i in Cumulative.pools["F59"]})
            for ident in (old,new):
                i=store.index[ident];p,z=i["expected"]
                self.assertTrue(assess(ident,z,i["correct_reason"],p)["accepted"],ident)
        assisted=[{"module":m,"id":i["id"],"sources":sorted(exposed[(m,k)])}
                  for (m,k),rows in active.items() if (m,k) in exposed
                  for i in rows if i["stage"] not in ("A","B")]
        cross_role=[{"module":m,"ids":sorted({i["id"] for i in rows})}
                    for (m,k),rows in active.items()
                    if any(i["stage"]=="E" for i in rows) and any(i["stage"]!="E" for i in rows)]
        candidates=[{"module":m,"kind":k[0],"ids":sorted({i["id"] for i in rows})}
                    for (m,k),rows in active.items() if len({i["id"] for i in rows})>1]
        from mm110_m9_store import Store as S9
        from mm110_m9_assess import assess as a9
        from mm110_m9_cumulative import Cumulative as C9
        pairs=[["m9-f67-c2-7","m9-f67-c2-11"],["m9-f67-c2-8","m9-f67-c2-12"]]
        with TemporaryDirectory() as tmp:
            store=S9(Path(tmp)/"rates.sqlite","F67")
            ids={i["id"] for i in store.bank}
            for historical,replacement in pairs:
                self.assertNotIn(historical,ids);self.assertIn(replacement,ids)
                self.assertIn(historical,C9.index)
                self.assertNotIn(historical,{i["id"] for i in C9.pools["F67"]})
                self.assertFalse(set(keys(9,by_id[historical]))&set(keys(9,by_id[replacement])))
                for k in keys(9,by_id[replacement]):
                    self.assertEqual({replacement},{i["id"] for i in active[(9,k)]})
                for ident in (historical,replacement):
                    i=store.index[ident];p,z=i["expected"]
                    self.assertTrue(a9(ident,z,i["correct_reason"],p)["accepted"],ident)
        self.assertFalse(assisted,assisted)
        self.assertFalse(cross_role,cross_role)
        self.assertFalse(candidates,candidates)
        print("MM110_P07_M8_M9_REMAINING_REVIEW",json.dumps({"compared":compared,"uncovered":uncovered,
            "guided_or_assisted_candidates":assisted,"cross_role_candidates":cross_role,
            "shared_model_candidates":candidates,"replacements":[[old,new]]+pairs,
            "authority":"SCREEN_ONLY_NO_ACADEMIC_PASS"},ensure_ascii=False),flush=True)



class TransferInventoryAudit(unittest.TestCase):
    def test_course_transfer_channels_and_exact_screen(self):
        import subprocess
        from mm110_f01_session import ALL_TRANSFER
        r=transfer_inventory(macro_inputs()[0],list(banks()),set(ALL_TRANSFER),{i["id"] for i in RESERVED})
        self.assertEqual(333,r["registered_transfer"])
        self.assertEqual(285,r["active_transfer"])
        self.assertEqual(48,r["retired_transfer"])
        self.assertEqual(18,r["channels"]["GUIDED_ASSISTED"])
        self.assertEqual(41,r["channels"]["RESERVED_AUTONOMOUS_CANDIDATE"])
        self.assertEqual(67,r["families_with_autonomous_candidates"])
        self.assertEqual(267,r["autonomous_candidates"])
        self.assertEqual(267,sum(len(f["autonomous_ids"]) for f in r["families"]))
        self.assertTrue(all(len(f["autonomous_ids"])>=3 for f in r["families"]))
        for f in r["families"]:
            self.assertEqual(len(f["autonomous_ids"]),sum(f["autonomous_operations"].values()))
            self.assertEqual(len(f["autonomous_ids"]),sum(f["autonomous_representations"].values()))
            self.assertEqual(set(f["active_ids"]),set(f["active_channels"]))
            self.assertEqual(set(f["autonomous_ids"]),{i for i,c in f["active_channels"].items() if c.endswith("AUTONOMOUS_CANDIDATE")})
        f33=next(f for f in r["families"] if f["objective_id"]=="mm110-f33")
        self.assertEqual({"line_points":2,"line_cuts":1},dict(f33["autonomous_operations"]))
        self.assertEqual({"m5-f33-t-3","m5-f33-t-4","m5-f33-t-5"},set(f33["autonomous_ids"]))
        f34=next(f for f in r["families"] if f["objective_id"]=="mm110-f34")
        self.assertEqual({"intersection":1,"related_line":1,"relation":1},dict(f34["autonomous_operations"]))
        self.assertEqual({"m5-f34-t-1","m5-f34-t-3","m5-f34-t-4"},set(f34["autonomous_ids"]))
        f29=next(f for f in r["families"] if f["objective_id"]=="mm110-f29")
        self.assertEqual({"member":1,"locate":1,"reflect":1},dict(f29["autonomous_operations"]))
        self.assertEqual({"m5-f29-t-2","m5-f29-t-3","m5-f29-t-4"},set(f29["autonomous_ids"]))
        f40=next(f for f in r["families"] if f["objective_id"]=="mm110-f40")
        self.assertEqual({"rate":1,"extrema":1,"local_extremum":1},dict(f40["autonomous_operations"]))
        self.assertEqual({"m6-f40-t-2","m6-f40-t-3","m6-f40-t-4"},set(f40["autonomous_ids"]))
        f44=next(f for f in r["families"] if f["objective_id"]=="mm110-f44")
        self.assertEqual({"quad_interval":1,"construct_quadratic":3},dict(f44["autonomous_operations"]))
        self.assertEqual({"m7-f44-t-6","m7-f44-t-5","m7-f44-t-3","m7-f44-t-4"},set(f44["autonomous_ids"]))
        f37=next(f for f in r["families"] if f["objective_id"]=="mm110-f37")
        self.assertEqual({"preimage":1,"evaluate":1,"shift_evaluate":1},dict(f37["autonomous_operations"]))
        self.assertEqual({"m6-f37-t-2","m6-f37-t-3","m6-f37-t-4"},set(f37["autonomous_ids"]))
        f39=next(f for f in r["families"] if f["objective_id"]=="mm110-f39")
        self.assertEqual({"projection":2,"graph_read":1},dict(f39["autonomous_operations"]))
        self.assertEqual({"m6-f39-t-2","m6-f39-t-3","m6-f39-t-4"},set(f39["autonomous_ids"]))
        f43=next(f for f in r["families"] if f["objective_id"]=="mm110-f43")
        self.assertEqual({"construct_piecewise":3,"discrete_piecewise":2},dict(f43["autonomous_operations"]))
        self.assertEqual({"m6-f43-t-3","m6-f43-t-4","m6-f43-t-5","m6-f43-t-6","m6-f43-t-7"},set(f43["autonomous_ids"]))
        f45=next(f for f in r["families"] if f["objective_id"]=="mm110-f45")
        self.assertEqual({"end":2,"constant":1},dict(f45["autonomous_operations"]))
        self.assertEqual({"m7-f45-t-2","m7-f45-t-3","m7-f45-t-4"},set(f45["autonomous_ids"]))
        for family,ops in (("f52",{"chain":1,"table_chain":2}),("f53",{"compose":1,"decompose":2})):
            row=next(f for f in r["families"] if f["objective_id"]=="mm110-"+family)
            self.assertEqual(ops,dict(row["autonomous_operations"]))
            self.assertEqual({"m8-"+family+"-t-"+n for n in ("1","3","4")},set(row["autonomous_ids"]))
        for family,ops in (("f62",{"log_value":2,"log_identity":1}),("f64",{"log_laws":1,"log_expand":1,"change_base":1})):
            row=next(f for f in r["families"] if f["objective_id"]=="mm110-"+family)
            self.assertEqual(ops,dict(row["autonomous_operations"]))
            self.assertEqual({"m9-"+family+"-t-"+n for n in ("2","3","4")},set(row["autonomous_ids"]))
        for family,ops,ids in (("f65",{"exp_level":2,"exp_eq":1,"exp_level_rounded":1},("2","3","4","5")),("f67",{"compound":1,"recover":1,"recover_rounded":1},("1","3","4"))):
            row=next(f for f in r["families"] if f["objective_id"]=="mm110-"+family)
            self.assertEqual(ops,dict(row["autonomous_operations"]))
            self.assertEqual({"m9-"+family+"-t-"+n for n in ids},set(row["autonomous_ids"]))
        f55=next(f for f in r["families"] if f["objective_id"]=="mm110-f55")
        self.assertEqual({"inject_quad":2,"inject_mobius":1},dict(f55["autonomous_operations"]))
        self.assertEqual({"m8-f55-t-1","m8-f55-t-3","m8-f55-t-4"},set(f55["autonomous_ids"]))
        f54=next(f for f in r["families"] if f["objective_id"]=="mm110-f54")
        self.assertEqual({"quad_domain":1,"sqrt_domain":1,"reciprocal_domain":1},dict(f54["autonomous_operations"]))
        self.assertEqual({"m8-f54-t-1","m8-f54-t-3","m8-f54-t-4"},set(f54["autonomous_ids"]))
        f66=next(f for f in r["families"] if f["objective_id"]=="mm110-f66")
        self.assertEqual({"log_eq":4},dict(f66["autonomous_operations"]))
        self.assertEqual({"m9-f66-t-"+n for n in ("4","5","6","7")},set(f66["autonomous_ids"]))
        f59=next(f for f in r["families"] if f["objective_id"]=="mm110-f59")
        self.assertEqual({"recover_quad":2,"calibrate":1},dict(f59["autonomous_operations"]))
        self.assertEqual({"m8-f59-t-"+n for n in ("1","3","4")},set(f59["autonomous_ids"]))
        f58=next(f for f in r["families"] if f["objective_id"]=="mm110-f58")
        self.assertEqual({"verify_branch":3,"verify_inverse":1},dict(f58["autonomous_operations"]))
        self.assertEqual({"m8-f58-t-"+n for n in ("2","3","4","5")},set(f58["autonomous_ids"]))
        f57=next(f for f in r["families"] if f["objective_id"]=="mm110-f57")
        self.assertEqual({"inverse_matrix":2,"inverse_quad":1},dict(f57["autonomous_operations"]))
        self.assertEqual({"m8-f57-t-2","m8-f57-t-3","m8-f57-t-4"},set(f57["autonomous_ids"]))
        f50=next(f for f in r["families"] if f["objective_id"]=="mm110-f50")
        self.assertEqual({"construct_rational":2,"crossing":1},dict(f50["autonomous_operations"]))
        self.assertEqual({"m7-f50-t-4","m7-f50-t-6","m7-f50-t-7"},set(f50["autonomous_ids"]))
        f49=next(f for f in r["families"] if f["objective_id"]=="mm110-f49")
        self.assertEqual({"asymptote":3},dict(f49["autonomous_operations"]))
        self.assertEqual({"m7-f49-t-1","m7-f49-t-3","m7-f49-t-4"},set(f49["autonomous_ids"]))
        f48=next(f for f in r["families"] if f["objective_id"]=="mm110-f48")
        self.assertEqual({"rational_structure":3},dict(f48["autonomous_operations"]))
        self.assertEqual({"m7-f48-t-2","m7-f48-t-3","m7-f48-t-4"},set(f48["autonomous_ids"]))
        f51=next(f for f in r["families"] if f["objective_id"]=="mm110-f51")
        self.assertEqual({"cost":1,"area":2},dict(f51["autonomous_operations"]))
        self.assertEqual({"m7-f51-t-1","m7-f51-t-3","m7-f51-t-4"},set(f51["autonomous_ids"]))
        f46=next(f for f in r["families"] if f["objective_id"]=="mm110-f46")
        self.assertEqual({"candidates":1,"residue":1,"multiplicity":1},dict(f46["autonomous_operations"]))
        self.assertEqual({"m7-f46-t-2","m7-f46-t-3","m7-f46-t-4"},set(f46["autonomous_ids"]))
        self.assertFalse(r["exact_collision_candidates"])
        self.assertFalse(r["unresolved_ids"])
        self.assertIsNone(r["accepted_curricular_units"])
        r["checkout"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        print("STEM_UNI_TRANSFER "+json.dumps(r,ensure_ascii=False),flush=True)

    def test_transfer_role_drift_fails_closed(self):
        from mm110_f01_session import ALL_TRANSFER
        from copy import deepcopy
        manifest=macro_inputs()[0]
        runtime=list(banks())
        reserved={i["id"] for i in RESERVED}
        for role in ("PRACTICE","EXAM"):
            broken=deepcopy(manifest)
            next(v for a in broken["activities"] for v in a["variants"] if v["item_id"]=="f01-route-transfer")["role"]=role
            with self.assertRaisesRegex(ValueError,"transfer role/stage mismatch"):
                transfer_inventory(broken,runtime,set(ALL_TRANSFER),reserved)
        with self.assertRaisesRegex(ValueError,"transfer role/stage mismatch"):
            transfer_inventory(manifest,runtime,set(ALL_TRANSFER)-{"f01-route-transfer"},reserved)


class RecentFormativeExposureAudit(unittest.TestCase):
    """Bounded exact checks against P13.1–3 source cases, not semantic certification."""

    def test_f28_native_extractor_fails_closed(self):
        html=(ROOT/"pilot/mm110_m4_f22.html").read_text(encoding="utf8")
        rows=f28_native_cases(html)
        self.assertEqual(5,len(rows))
        self.assertEqual(("integer","OR",[["<=",13,3],[">",19,2]],"[1,12]"),rows[-1])
        for bad in (html.replace('conn:"OR",rels:', 'conn:"UNKNOWN",rels:',1),
                    html.replace('["<=",13,3]', '["<=",13,0]',1),
                    html.replace("const feasibleCases=[","const missingCases=[",1)):
            with self.subTest(),self.assertRaises(ValueError):
                f28_native_cases(bad)

    def test_context_signature_is_order_independent_not_scope_independent(self):
        from mm110_semantic_screen import signature
        def key(constraints,kind="real",unit="s",connective="AND",domain="[0,9]"):
            return signature("M4",{"id":"m4-f28-test","operation":"context_inequality",
                "model":json.dumps(dict(constraints=constraints,kind=kind,unit=unit,connective=connective,domain=domain))})
        a=["2x+1>=6","2x+1<14"]
        self.assertEqual(key(a),key(a[::-1]))
        self.assertNotEqual(key(a),key(a,connective="OR"))
        self.assertNotEqual(key(a),key(a,kind="integer"))
        self.assertNotEqual(key(a),key(a,unit="min"))
        self.assertNotEqual(key(a),key(a,domain="(0,9]"))
        self.assertNotEqual(key(a),key(["2x+1>6","2x+1<14"]))

    def test_p13_formative_cases_against_active_transfer_and_exam(self):
        from fractions import Fraction as Q
        from mm110_interval_checks import parse
        from mm110_f01_oracle import normalize,add
        from mm110_function_checks import rules,canonical
        from mm110_polygraph_checks import poly
        import re
        # Pin the transcribed cases to the actual visible source. Changed
        # coefficients, restrictions or cases require renewed review.
        h4=(ROOT/"pilot/mm110_m4_f22.html").read_text(encoding="utf8")
        h6=(ROOT/"pilot/mm110_m6.html").read_text(encoding="utf8").split("const pieceContexts=[",1)[1].split("];",1)[0]
        h7=(ROOT/"pilot/mm110_m7.html").read_text(encoding="utf8").split("const candidateCases=[",1)[1].split("];",1)[0]
        def key28(kind,conn,ds,branches):
            return (kind,conn,parse(ds),frozenset(branches))
        def affine(s):
            l,rel,r=re.split(r"(<=|>=|<|>)",s)
            p=add(normalize(l),normalize(r),-1)
            if set(p)-{0,1} or not p.get(1):raise ValueError("not nonconstant affine")
            a=p[1];b=p.get(0,Q(0))
            if a<0:rel={">":"<","<":">",">=":"<=","<=":">="}[rel]
            return (rel,-b/a)
        exposed28=set()
        # The JS arrays are JSON-compatible despite the enclosing JS object.
        # Derive the exact boundary pairs directly, not from stored answers.
        for kind,conn,rs,ds in f28_native_cases(h4):
            exposed28.add(key28(kind,conn,ds,[(rel,Q(n,d)) for rel,n,d in rs]))
        self.assertEqual(5,len(exposed28))
        self.assertIn(key28("integer","OR","[1,12]",[("<=",Q(13,3)),(">",Q(19,2))]),exposed28)
        self.assertIn(key28("real","OR","[0,10]",[("<",Q(5,2)),(">=",Q(8))]),exposed28)
        def graph_key(rs):
            grouped=defaultdict(list)
            for d,m,b in rules(rs):
                for it in d:
                    if it.lo is not None and it.lo==it.hi:
                        grouped[(Q(0),m*it.lo+b)].append(it)
                    else:grouped[(m,b)].append(it)
            return frozenset((m,b,canonical(ds)) for (m,b),ds in grouped.items())
        # Conservative screen: also compare the underlying rules of a
        # discrete example, even though its physical domain is smaller.
        exposed43={graph_key(";".join(f"{ds}|{m}|{b}" for ds,m,b in json.loads(rs)))
                   for rs in re.findall(r'rules:(\[\[.*?\]\]),domain:',h6)}
        self.assertEqual(5,len(exposed43))
        self.assertIn(graph_key("[0,2)|2|1;[3,3]|0|8;(4,7]|-1|10"),exposed43)
        self.assertNotIn(graph_key("[0,2)|2|1;[3,3]|0|8;[4,7]|-1|10"),exposed43)
        self.assertNotEqual(graph_key("[0,2)|1|0;(2,4]|1|0"),graph_key("[0,4]|1|0"))
        def monic(s):
            p=poly(s)
            if not p:raise ValueError("zero polynomial")
            return tuple(sorted((k,v/p[max(p)]) for k,v in p.items()))
        # Exact visible polynomial text and independently transcribed formulas.
        cases46=[("4x³−x","4*x^3-x"),("9x²−6x+1","9*x^2-6*x+1"),
                 ("3x²−7","3*x^2-7"),("2x²+5","2*x^2+5"),
                 ("2x³−3x²−10x+15","2*x^3-3*x^2-10*x+15")]
        self.assertEqual(5,h7.count('text:"P(x)='))
        for visible,_ in cases46:self.assertIn('text:"P(x)='+visible,h7)
        exposed46={monic(s) for _,s in cases46}
        self.assertEqual(5,len(exposed46))
        self.assertEqual(poly("2*x^3-3*x^2-10*x+15"),poly("(2*x-3)*(x^2-5)"))
        self.assertNotEqual(poly("2*x^3-3*x^2-10*x+15"),poly("(2*x-3)*(x^2+5)"))
        # Enumerate candidates independently using divisors and exact Horner.
        candidates={Q(sign*p,q) for p in (1,3,5,15) for q in (1,2) for sign in (-1,1)}
        self.assertEqual(16,len(candidates))
        self.assertEqual({Q(3,2)},{x for x in candidates if ((2*x-3)*x-10)*x+15==0})
        self.assertEqual(monic("8*x^3-2*x"),monic("4*x^3-x"))
        self.assertNotEqual(monic("4*x^3-x"),monic("4*x^3+x"))
        counts=Counter();other=[];collisions=[];discrete_transfer43=set()
        for f,pool in (("F28",M4["F28"]),("F43",M6["F43"]),("F46",M7["F46"])):
            for i in pool:
                if i.get("retired_from_new_attempts") or i["stage"] not in ("T","E"):continue
                if f=="F28":
                    model=json.loads(i["model"])
                    if any("abs(" in s for s in model["constraints"]):
                        # No absolute model in these four affine-only labs.
                        other.append(i["id"]);continue
                    k=key28(model["kind"],model["connective"],model["domain"],map(affine,model["constraints"]))
                    matched=k in exposed28
                elif f=="F43":
                    op=i["operation"];p=i["stimulus"].split("#")
                    if op=="discrete_piecewise" and i["stage"]=="T":
                        discrete_transfer43.add(i["id"])
                    if op=="relation_graph":rs=p[1]
                    elif op in ("piecewise","discrete_piecewise","construct_piecewise"):rs=p[0]
                    else:raise ValueError("unmapped F43 task")
                    matched=graph_key(rs) in exposed43
                else:
                    if i["operation"] not in ("candidates","residue","multiplicity"):raise ValueError("unmapped F46 task")
                    matched=monic(i["stimulus"].split("|")[0]) in exposed46
                counts[f]+=1
                if matched:collisions.append(i["id"])
        self.assertEqual({"F28":6,"F43":8,"F46":6},dict(counts))
        self.assertEqual({"m6-f43-t-6","m6-f43-t-7"},discrete_transfer43)
        # Include F43 practice as well as transfer and exam in the bounded
        # native context exposure comparison. Preserve every existing ID.
        practice43={}
        for i in M6["F43"]:
            if i.get("retired_from_new_attempts") or i["stage"] not in ("C1","C2"):continue
            op=i["operation"];p=i["stimulus"].split("#")
            if op=="relation_graph":rs=p[1]
            elif op in ("piecewise","discrete_piecewise","construct_piecewise"):rs=p[0]
            else:raise ValueError("unmapped F43 practice")
            practice43[i["id"]]=graph_key(rs)
        self.assertEqual({"m6-f43-"+s for s in ("c1-1","c1-2","c2-1","c2-2","c2-3","c2-4",
                         "c2-5","c2-6","c2-graph-1","c2-graph-2")},set(practice43))
        self.assertFalse([i for i,k in practice43.items() if k in exposed43])
        practice46={i["id"]:monic(i["stimulus"].split("|")[0]) for i in M7["F46"]
                    if not i.get("retired_from_new_attempts") and i["stage"] in ("C1","C2")}
        self.assertEqual({"m7-f46-"+s for s in ("c1-1","c1-2","c2-1","c2-2","c2-3","c2-4")},set(practice46))
        self.assertFalse([i for i,k in practice46.items() if k in exposed46])
        self.assertEqual(["m4-f28-e-2"],other)
        self.assertFalse(collisions,collisions)
        print("STEM_UNI_P13_EXPOSURE "+json.dumps({"formative_cases":len(exposed28)+len(exposed43)+len(exposed46),"compared":counts,
            "outside_affine_scope":other,"collisions":collisions,"f43_practice_compared":len(practice43),"f46_practice_compared":len(practice46),"authority":"SCREEN_ONLY_NO_ACADEMIC_PASS"},ensure_ascii=False),flush=True)
