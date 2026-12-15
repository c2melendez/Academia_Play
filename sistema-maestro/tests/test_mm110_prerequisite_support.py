"""Trace the P1 advisory links to actual registered skills, never to invented grades."""
import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_course_http import Course
from mm110_prerequisite_support import TARGETS,recovery_plan,dependency_map,review_priorities
class PrerequisiteSupport(unittest.TestCase):
    def test_registered_links_and_scope(self):
        manifest=json.loads((ROOT/"docs/mm110/MM110_MANIFEST.json").read_text(encoding="utf8"))
        self.assertEqual({t["design_objective"] for t in TARGETS},
                         {o for m in manifest["modules"] for o in m["objective_ids"]})
        trace=json.loads((ROOT/"docs/mm110/MM110_DESIGN_TRACE.json").read_text(encoding="utf8"))
        rows={f["objective_id"]:f for f in trace["families"]}
        for t in TARGETS:
            self.assertEqual(rows[t["design_objective"]]["module_id"],t["module_id"])
            self.assertIn(t["design_anchor"],rows[t["design_objective"]]["design_requirements"])
        with tempfile.TemporaryDirectory() as tmp:
            course=Course(Path(tmp)/"test.sqlite")
            status=course.status("learner")
            targets=status["prerequisite_support"]["targets"]
            self.assertEqual(67,len(targets))
            self.assertEqual(276,sum(len(t["supports"]) for t in targets))
            for t in targets:
                for e in t["supports"]:
                    self.assertEqual("NOT_OBSERVED",e["state"],e)
                    if e["skill"] is None:
                        self.assertEqual("DIRECT_PROBE",e["action"])
                        self.assertEqual("/diagnostico#"+t["target"],e["href"])
                        self.assertTrue(e["components"])
            self.assertEqual(67,sum(bool(e.get("probe_group")) for t in targets for e in t["supports"]))
            self.assertEqual("ADVISORY_ONLY",status["prerequisite_support"]["authority"])
    def test_pure_projection_state_priority_and_directed_links(self):
        def view(required,observed=(),review=(),exhausted=(),status="EVIDENCE_COLLECTED"):
            return {"status":status,"subskill_coverage":{"required":required,"observed":observed,
                         "review_after_attempt":review,"exhausted":exhausted}}
        v={"F03":view(["Suma con fracciones","Resta con signos"],review=["Suma con fracciones"],exhausted=["Resta con signos"]),
           "F01":view(["foundation-fraction"],observed=["foundation-fraction"]),
           "F09":view(["Producto y exclusiones"],status="COMPLETE")}
        t=next(t for t in recovery_plan(v,{})["targets"] if t["target"]=="F10")
        e={e["skill"]:e for e in t["supports"]}
        self.assertEqual("OBSERVED",e["foundation-fraction"]["state"])
        self.assertIsNone(e["foundation-fraction"]["href"])
        self.assertEqual("REVIEW_AFTER_ATTEMPT",e["Suma con fracciones"]["state"])
        self.assertEqual("TARGETED_COVERAGE",e["Suma con fracciones"]["action"])
        self.assertEqual("/m1#F03/Suma%20con%20fracciones",e["Suma con fracciones"]["href"])
        self.assertEqual("EXHAUSTED",e["Resta con signos"]["state"])
        self.assertEqual("REVIEW_ONLY",e["Resta con signos"]["action"])
        self.assertEqual("/m2-f09#Producto%20y%20exclusiones",e["Producto y exclusiones"]["href"])
        later={"F54":{"status":"COMPLETE","coverage":{"required":["afin"],"observed":[],"missing":["afin"],"exhausted":[],"review_after_attempt":["afin"]}}}
        t=next(t for t in recovery_plan(later,{})["targets"] if t["target"]=="F63")
        edge=next(e for e in t["supports"] if e["source"]=="F54")
        self.assertEqual("TARGETED_COVERAGE",edge["action"])
        self.assertEqual("/m8-f54#afin",edge["href"])

    def test_reused_foundations_for_preimages_and_restricted_quadratics(self):
        views={
            "F02":{"status":"COMPLETE","coverage":{"required":["Grado tras reducción"],"observed":[]}},
            "F08":{"status":"COMPLETE","coverage":{"required":["Hueco tras cancelar"],"observed":[]}},
            "F12":{"status":"COMPLETE","coverage":{"required":["Raíz principal y valor absoluto"],"observed":[]}},
            "F60":{"status":"COMPLETE","coverage":{"required":["base"],"observed":[]}},
            "F14":{"status":"COMPLETE","coverage":{"required":["Aislar variable"],"observed":[]}},
            "F15":{"status":"COMPLETE","coverage":{"required":["Extraer dos raíces"],"observed":[]}},
            "F39":{"status":"COMPLETE","coverage":{"required":["extremos"],"observed":[]}},
            "F54":{"status":"COMPLETE","coverage":{"required":["reciproca"],"observed":[]}},
            "F62":{"status":"COMPLETE","coverage":{"required":["potencia"],"observed":[]}},
        }
        plan=recovery_plan(views,{})
        self.assertEqual("ADVISORY_ONLY",plan["authority"])
        targets={t["target"]:t for t in plan["targets"]}
        for target,source,skill,href in (
            ("F07","F02","Grado tras reducción","/m1#F02/Grado%20tras%20reducci%C3%B3n"),
            ("F10","F08","Hueco tras cancelar","/m2-f08#Hueco%20tras%20cancelar"),
            ("F20","F14","Aislar variable","/m3-f14#Aislar%20variable"),
            ("F37","F14","Aislar variable","/m3-f14#Aislar%20variable"),
            ("F37","F15","Extraer dos raíces","/m3-f15#Extraer%20dos%20ra%C3%ADces"),
            ("F42","F14","Aislar variable","/m3-f14#Aislar%20variable"),
            ("F42","F39","extremos","/m6-f39#extremos"),
            ("F44","F39","extremos","/m6-f39#extremos"),
            ("F55","F54","reciproca","/m8-f54#reciproca"),
            ("F64","F62","potencia","/m9-f62#potencia"),
            ("F56","F39","extremos","/m6-f39#extremos"),
            ("F58","F12","Raíz principal y valor absoluto","/m2-f12#Ra%C3%ADz%20principal%20y%20valor%20absoluto"),
            ("F67","F60","base","/m9-f60#base"),
        ):
            edge=next(e for e in targets[target]["supports"] if e["source"]==source and e["skill"]==skill)
            self.assertEqual(("NOT_OBSERVED","TARGETED_COVERAGE",href),(edge["state"],edge["action"],edge["href"]))
            self.assertIn(source,plan["dependency_map"]["by_family"][target]["direct_foundations"])

    def test_m2_m3_foundations_reuse_signed_domain_factorization_and_square(self):
        sources={
            "F05":{"status":"COMPLETE","coverage":{"required":["Cuadrado de binomio"],"observed":[]}},
            "F09":{"status":"COMPLETE","coverage":{"required":["Reducir factores cuadráticos"],"observed":[]}},
            "F12":{"status":"COMPLETE","coverage":{"required":["Dominio lineal decreciente"],"observed":[]}},
        }
        for target,source,skill,href in (
            ("F15","F05","Cuadrado de binomio","/m1#F05/Cuadrado%20de%20binomio"),
            ("F17","F09","Reducir factores cuadráticos","/m2-f09#Reducir%20factores%20cuadr%C3%A1ticos"),
            ("F19","F12","Dominio lineal decreciente","/m2-f12#Dominio%20lineal%20decreciente"),
        ):
            with self.subTest(target=target):
                def support(plan):
                    t=next(t for t in plan["targets"] if t["target"]==target)
                    return next(e for e in t["supports"] if e["source"]==source and e["skill"]==skill)
                plan=recovery_plan(sources,{})
                e=support(plan)
                self.assertEqual(("NOT_OBSERVED","TARGETED_COVERAGE",href),(e["state"],e["action"],e["href"]))
                self.assertEqual("ADVISORY_ONLY",plan["authority"])
                sources[source]["coverage"]["observed"]=[skill]
                e=support(recovery_plan(sources,{}))
                self.assertEqual(("OBSERVED","NONE",None),(e["state"],e["action"],e["href"]))
                sources[source]["coverage"]["observed"]=[]

    def test_m4_m5_reuse_existing_recovery_without_repeating_observed_skills(self):
        cases=(
            ("F26","F25","fixed","/m4-f25#fixed","TARGETED_COVERAGE"),
            ("F28","F24","union","/m4-f24#union","TARGETED_COVERAGE"),
            ("F31","F14","Aislar variable","/m3-f14#Aislar%20variable","TARGETED_COVERAGE"),
            ("F32","F01","foundation-fraction","/f01#fraction-case","PRACTICE"),
            ("F35","F32","negative","/m5-f32#negative","TARGETED_COVERAGE"),
        )
        for target,source,skill,href,action in cases:
            with self.subTest(target=target,source=source):
                views={source:{"status":"COMPLETE","coverage":{"required":[skill],"observed":[]}}}
                opts={"foundation-fraction":"fraction-case"}
                def support(plan):
                    t=next(t for t in plan["targets"] if t["target"]==target)
                    return next(e for e in t["supports"] if e["source"]==source and e["skill"]==skill)
                plan=recovery_plan(views,opts)
                self.assertEqual("ADVISORY_ONLY",plan["authority"])
                e=support(plan)
                self.assertEqual(("NOT_OBSERVED",action,href),(e["state"],e["action"],e["href"]))
                views[source]["coverage"]["observed"]=[skill]
                e=support(recovery_plan(views,opts))
                self.assertEqual(("OBSERVED","NONE",None),(e["state"],e["action"],e["href"]))

    def test_dependency_graph_transitive_scope_and_no_access_authority(self):
        graph=dependency_map(TARGETS)
        self.assertEqual("ADVISORY_ONLY",graph["authority"])
        self.assertEqual(67,graph["families"])
        self.assertEqual(180,graph["unique_links"])
        families=graph["by_family"]
        self.assertEqual(set(t["target"] for t in TARGETS),set(families))
        self.assertEqual(66,len(families["F01"]["reachable_dependents"]))
        self.assertEqual(["F02","F03","F04","F06","F10","F12","F14","F22","F29","F31","F32","F42","F45","F60"],families["F01"]["direct_dependents"])
        self.assertEqual([],families["F01"]["direct_foundations"])
        self.assertEqual(["F12","F14"],families["F20"]["direct_foundations"])
        self.assertIn("F20",families["F14"]["direct_dependents"])
        self.assertEqual(["F17","F63","F64"],families["F66"]["direct_foundations"])
        self.assertEqual([],families["F66"]["direct_dependents"])
        for f,d in families.items():
            self.assertNotIn(f,d["reachable_foundations"])
            self.assertNotIn(f,d["reachable_dependents"])
            self.assertTrue(set(d["direct_foundations"])<=set(d["reachable_foundations"]))
            for other in d["reachable_dependents"]:
                self.assertIn(f,families[other]["reachable_foundations"])
        self.assertEqual(graph,recovery_plan({}, {})["dependency_map"])
        bad=[{"target":"A","supports":[{"source":"B"}]},
             {"target":"B","supports":[{"source":"A"}]}]
        with self.assertRaises(ValueError):dependency_map(bad)
        with self.assertRaises(ValueError):dependency_map([{"target":"A","supports":[{"source":"X"}]}])

    def test_priorities_deduplicate_and_separate_observed_states(self):
        def groups(plan):return plan["review_priorities"]["groups"]
        def sign(rows):return [e for e in rows if e["source"]=="F01" and e["skill"]=="foundation-sign"]
        def v(state):
            return {"F01":{"status":"COMPLETE","coverage":{"required":["foundation-sign"],
                     "observed":["foundation-sign"] if state=="OBSERVED" else [],
                     "review_after_attempt":["foundation-sign"] if state=="REVIEW_AFTER_ATTEMPT" else [],
                     "exhausted":["foundation-sign"] if state=="EXHAUSTED" else []}}}
        options={"foundation-sign":"f01-a-sign-recovery"}
        for state,bucket in (("NOT_OBSERVED","CHECK_NOT_OBSERVED"),
                             ("REVIEW_AFTER_ATTEMPT","REVIEW_AFTER_ATTEMPT"),
                             ("EXHAUSTED","REVIEW_ONLY")):
            p=recovery_plan(v(state),options)
            g=groups(p)
            item,=sign(g[bucket])
            expected=sorted(t["target"] for t in TARGETS
                            if any(e["source"]=="F01" and e["skill"]=="foundation-sign" for e in t["supports"]))
            self.assertEqual(expected,item["targets"])
            self.assertEqual(len(expected),item["target_count"])
            self.assertEqual(66,item["family_reach"])
            self.assertEqual(state,item["state"])
            self.assertEqual("ADVISORY_ONLY",p["review_priorities"]["authority"])
            keys=[(e["source"],e["skill"],e["probe_group"]) for rows in g.values() for e in rows]
            self.assertEqual(len(keys),len(set(keys)))
            for rows in g.values():
                self.assertEqual(rows,sorted(rows,key=lambda e:(-e["target_count"],-e["family_reach"],
                                e["source"],e["skill"] or "",e["probe_group"] or "")))
        self.assertFalse(any(sign(rows) for rows in groups(recovery_plan(v("OBSERVED"),options)).values()))
        missing=groups(recovery_plan({},options))
        self.assertEqual("DIRECT_EVIDENCE_UNAVAILABLE",sign(missing["REVIEW_ONLY"])[0]["state"])
        self.assertEqual([],missing["REVIEW_AFTER_ATTEMPT"])
        p=recovery_plan(v("OBSERVED"),options,{"F01":{"state":"REVIEW_AFTER_ATTEMPT","components":[]}})
        probe=next(e for e in groups(p)["REVIEW_AFTER_ATTEMPT"] if e["probe_group"]=="F01")
        self.assertEqual("/diagnostico#F01",probe["href"])
        self.assertEqual(["F01"],probe["targets"])

    def test_f20_branch_recovery_is_advisory_and_observed_skill_not_repeated(self):
        for state,status,coverage,action,href in (
            ("NOT_OBSERVED","COMPLETE",{},"TARGETED_COVERAGE","/m3-f14#Aislar%20variable"),
            ("NOT_OBSERVED","IN_PROGRESS",{},"REVIEW_THEN_ROUTE","/m3-f14"),
            ("OBSERVED","COMPLETE",{"observed":["Aislar variable"]},"NONE",None),
            ("EXHAUSTED","COMPLETE",{"exhausted":["Aislar variable"]},"REVIEW_ONLY","/m3-f14"),
        ):
            with self.subTest(state=state,status=status):
                views={"F14":{"status":status,"coverage":{"required":["Aislar variable"],**coverage}}}
                plan=recovery_plan(views,{})
                t=next(t for t in plan["targets"] if t["target"]=="F20")
                edge=next(e for e in t["supports"] if e["source"]=="F14")
                self.assertEqual((state,action,href),(edge["state"],edge["action"],edge["href"]))
                self.assertEqual("ADVISORY_ONLY",plan["authority"])
