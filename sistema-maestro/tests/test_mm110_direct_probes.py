"""Independent literal fixtures and exhaustive adversarial probe checks."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_direct_probes import Store,INDEX,GROUPS,grade,exact,answer_text
import json
FIXTURES={
  "probe-f02-exponent-1": "si",
  "probe-f02-exponent-2": "no",
  "probe-f04-product-1": "7",
  "probe-f04-product-2": "8",
  "probe-f07-divisor-1": "no",
  "probe-f07-divisor-2": "si",
  "probe-f08-zero-1": "no",
  "probe-f08-zero-2": "si",
  "probe-f09-reciprocal-1": "-5/3",
  "probe-f09-reciprocal-2": "2/7",
  "probe-f12-power-1": "-8",
  "probe-f12-power-2": "9",
  "probe-f12-parity-1": "no",
  "probe-f12-parity-2": "si",
  "probe-f12-absolute-1": "8",
  "probe-f12-absolute-2": "7",
  "probe-f12-principal-1": "7",
  "probe-f12-principal-2": "9",
  "probe-f14-reversible-1": "no",
  "probe-f14-reversible-2": "si",
  "probe-f15-zero-product-1": "0",
  "probe-f15-zero-product-2": "no",
  "probe-f20-distance-1": "7",
  "probe-f20-distance-2": "0",
  "probe-f22-endpoint-1": "no",
  "probe-f22-endpoint-2": "si",
  "probe-f25-sign-1": "no",
  "probe-f25-sign-2": "si",
  "probe-f29-coordinates-1": "-4",
  "probe-f29-coordinates-2": "-5",
  "probe-f30-pythagoras-1": "5",
  "probe-f30-pythagoras-2": "13",
  "probe-f31-mean-1": "5/2",
  "probe-f31-mean-2": "3/2",
  "probe-f32-ratio-1": "-3/2",
  "probe-f32-ratio-2": "-5/2",
  "probe-f32-nonzero-1": "no",
  "probe-f32-nonzero-2": "si",
  "probe-f34-proportional-1": "si",
  "probe-f34-proportional-2": "no",
  "probe-f34-dot-1": "0",
  "probe-f34-dot-2": "10",
  "probe-f36-mapping-1": "7",
  "probe-f36-mapping-2": "8",
  "probe-f41-function-parity-1": "par",
  "probe-f41-function-parity-2": "impar",
  "probe-f55-preimage-1": "no",
  "probe-f55-preimage-2": "si",
  "probe-f60-factor-1": "2",
  "probe-f60-factor-2": "1/3",
  "probe-f64-power-law-1": "12",
  "probe-f64-power-law-2": "10",
  "probe-f64-log-domain-1": "no",
  "probe-f64-log-domain-2": "si"
}
FIXTURES.update({
  "probe-f01-foundation-1": "-21",
  "probe-f01-foundation-2": "-30",
  "probe-f03-foundation-1": "9",
  "probe-f03-foundation-2": "-7",
  "probe-f05-foundation-1": "24",
  "probe-f05-foundation-2": "-36",
  "probe-f06-foundation-1": "4",
  "probe-f06-foundation-2": "-3",
  "probe-f10-foundation-1": "5",
  "probe-f10-foundation-2": "6",
  "probe-f11-foundation-1": "2/3",
  "probe-f11-foundation-2": "-3/16",
  "probe-f13-foundation-1": "8",
  "probe-f13-foundation-2": "4",
  "probe-f16-foundation-1": "9",
  "probe-f16-foundation-2": "-44",
  "probe-f17-foundation-1": "-7",
  "probe-f17-foundation-2": "3",
  "probe-f18-foundation-1": "0",
  "probe-f18-foundation-2": "0",
  "probe-f19-foundation-1": "14",
  "probe-f19-foundation-2": "18",
  "probe-f21-foundation-1": "11",
  "probe-f21-foundation-2": "13",
  "probe-f23-foundation-1": "6",
  "probe-f23-foundation-2": "-5",
  "probe-f24-foundation-1": "2",
  "probe-f24-foundation-2": "-1",
  "probe-f26-foundation-1": "-1",
  "probe-f26-foundation-2": "1",
  "probe-f27-foundation-1": "-3",
  "probe-f27-foundation-2": "-3",
  "probe-f28-foundation-1": "11",
  "probe-f28-foundation-2": "9",
  "probe-f33-foundation-1": "7",
  "probe-f33-foundation-2": "-5",
  "probe-f35-foundation-1": "4",
  "probe-f35-foundation-2": "-6",
  "probe-f37-foundation-1": "4",
  "probe-f37-foundation-2": "10",
  "probe-f38-foundation-1": "7",
  "probe-f38-foundation-2": "-4",
  "probe-f39-foundation-1": "4",
  "probe-f39-foundation-2": "-5",
  "probe-f40-foundation-1": "-2",
  "probe-f40-foundation-2": "5/2",
  "probe-f42-foundation-1": "5",
  "probe-f42-foundation-2": "-6",
  "probe-f43-foundation-1": "13",
  "probe-f43-foundation-2": "-6",
  "probe-f44-foundation-1": "11",
  "probe-f44-foundation-2": "7",
  "probe-f45-foundation-1": "6",
  "probe-f45-foundation-2": "9",
  "probe-f46-foundation-1": "4",
  "probe-f46-foundation-2": "5",
  "probe-f47-foundation-1": "1",
  "probe-f47-foundation-2": "-1",
  "probe-f48-foundation-1": "5/2",
  "probe-f48-foundation-2": "2",
  "probe-f49-foundation-1": "7/2",
  "probe-f49-foundation-2": "-4/5",
  "probe-f50-foundation-1": "4",
  "probe-f50-foundation-2": "-5",
  "probe-f51-foundation-1": "13",
  "probe-f51-foundation-2": "162",
  "probe-f52-foundation-1": "8",
  "probe-f52-foundation-2": "12",
  "probe-f53-foundation-1": "-24",
  "probe-f53-foundation-2": "44",
  "probe-f54-foundation-1": "1",
  "probe-f54-foundation-2": "-1",
  "probe-f56-foundation-1": "-8",
  "probe-f56-foundation-2": "5",
  "probe-f57-foundation-1": "5",
  "probe-f57-foundation-2": "-4",
  "probe-f58-foundation-1": "-4",
  "probe-f58-foundation-2": "12",
  "probe-f59-foundation-1": "12",
  "probe-f59-foundation-2": "16",
  "probe-f61-foundation-1": "-5",
  "probe-f61-foundation-2": "5",
  "probe-f62-foundation-1": "-3",
  "probe-f62-foundation-2": "3",
  "probe-f63-foundation-1": "4",
  "probe-f63-foundation-2": "3",
  "probe-f65-foundation-1": "2",
  "probe-f65-foundation-2": "2",
  "probe-f66-foundation-1": "-7",
  "probe-f66-foundation-2": "-5",
  "probe-f67-foundation-1": "60",
  "probe-f67-foundation-2": "18"
})
FIXTURES.update({
  "probe-f01-fraccion-signo-1": "-35/99",
  "probe-f01-fraccion-signo-2": "-12/35",
  "probe-f44-extremo-acotado-1": "6",
  "probe-f44-extremo-acotado-2": "5",
  "probe-f45-grado-real-1": "2",
  "probe-f45-grado-real-2": "3",
  "probe-f46-residuo-candidato-1": "18",
  "probe-f46-residuo-candidato-2": "-17",
  "probe-f47-signo-estricto-1": "(-2,6) union (6,inf)",
  "probe-f47-signo-estricto-2": "(-inf,5]",
  "probe-f48-exclusion-original-1": "(-inf,-7) union (-7,5) union (5,inf)",
  "probe-f48-exclusion-original-2": "(-inf,-3) union (-3,6) union (6,inf)",
  "probe-f49-cociente-oblicuo-1": "9",
  "probe-f49-cociente-oblicuo-2": "-11",
  "probe-f50-corte-admisible-1": "[-2,-2]",
  "probe-f50-corte-admisible-2": "[4,4]",
  "probe-f51-costo-por-unidad-1": "16",
  "probe-f51-costo-por-unidad-2": "18",
  "probe-f52-cadena-definida-1": "[-3,-3]",
  "probe-f52-cadena-definida-2": "vacio",
  "probe-f53-composicion-coef-1": "-17",
  "probe-f53-composicion-coef-2": "10",
  "probe-f54-dominio-interior-1": "[4,9]",
  "probe-f54-dominio-interior-2": "[-5,1) union (1,3]",
  "probe-f55-rama-cuadratica-1": "[-1,-1]",
  "probe-f55-rama-cuadratica-2": "[3,3]",
  "probe-f56-imagen-inversa-1": "(-13,-1]",
  "probe-f56-imagen-inversa-2": "(-15,-3]",
  "probe-f57-mobius-inversa-1": "17/3",
  "probe-f57-mobius-inversa-2": "-3",
  "probe-f58-identidad-rama-1": "11",
  "probe-f58-identidad-rama-2": "-11",
  "probe-f59-calibracion-dominio-1": "[26,68]",
  "probe-f59-calibracion-dominio-2": "[2,12)",
  "probe-f60-potencia-fraccionaria-1": "1/16",
  "probe-f60-potencia-fraccionaria-2": "64/27",
  "probe-f61-rango-exponencial-1": "(6,inf)",
  "probe-f61-rango-exponencial-2": "(-inf,-4)",
  "probe-f62-base-invertida-1": "-4",
  "probe-f62-base-invertida-2": "2",
  "probe-f63-argumento-positivo-1": "(-inf,-2) union (7,inf)",
  "probe-f63-argumento-positivo-2": "(-6,4)",
  "probe-f64-potencia-dominio-1": "(-inf,8) union (8,inf)",
  "probe-f64-potencia-dominio-2": "(-9,inf)",
  "probe-f65-bases-relacionadas-1": "[8,8]",
  "probe-f65-bases-relacionadas-2": "[-5,-5]",
  "probe-f66-filtro-candidatos-1": "[4,4]",
  "probe-f66-filtro-candidatos-2": "[6,6]",
  "probe-f67-factor-porcentual-1": "2904/5",
  "probe-f67-factor-porcentual-2": "384"
})

class DirectProbes(unittest.TestCase):
    def test_exact_set_probe_contract(self):
        i=INDEX['probe-f48-exclusion-original-1']
        self.assertTrue(grade(i,'(5,inf) union (-inf,-7) union (-7,5)',0)['accepted'])
        self.assertFalse(grade(i,'(-inf,5) union (5,inf)',0)['accepted'])
        self.assertEqual('INVALID_INPUT',grade(i,'999',0)['status'])
        self.assertEqual('INCONCLUSIVE',grade({'operation':'exact_set','args':[['+',1,2]]},'R',0)['status'])

    def test_scalar_probes_require_derivation_and_mutants(self):
        self.assertFalse([i["id"] for i in INDEX.values() if i["operation"]=="exact_expr" and not isinstance(i["args"][0],list)])
        self.assertEqual("INCONCLUSIVE",grade({"operation":"exact_expr","args":[5]},"5",0)["status"])
        for op,args,want in [
            ("lcd_exponent",[9,3],9),("linear_zero",[2,6],-3),
            ("bound_intersection",["upper",8,2],2),
            ("vertex_coordinate",[2,-12,21,"y"],3),
            ("root_multiplicity",["(x-4)^3*(x+1)",4],3),
            ("inverse_lookup",[[[2,7],[5,9]],9],5),
            ("lookup",[[[1,8],[3,6]],3],6),
        ]:
            self.assertEqual(want,exact({"operation":op,"args":args}))
        self.assertEqual("INCONCLUSIVE",grade({"operation":"inverse_lookup","args":[[[1,4],[2,4]],4]},"1",0)["status"])
        self.assertEqual("INCONCLUSIVE",grade({"operation":"root_multiplicity","args":["x-x",0]},"0",0)["status"])


    def test_approved_trace_and_separate_inventory(self):
        root=Path(__file__).resolve().parents[1]/"docs/mm110"
        trace=json.loads((root/"MM110_DESIGN_TRACE.json").read_text(encoding="utf8"))
        support=json.loads((root/"MM110_PREREQUISITE_SUPPORT.json").read_text(encoding="utf8"))
        manifest=json.loads((root/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        rows={f["objective_id"]:f for f in trace["families"]}
        refs={e["probe_group"]:t for t in support["targets"] for e in t["supports"] if e.get("probe_group")}
        self.assertEqual(set(GROUPS),set(refs))
        self.assertEqual(98,sum(len(g["components"]) for g in GROUPS.values()))
        for g in GROUPS.values():
            self.assertEqual(g["objective"],refs[g["id"]]["design_objective"])
            self.assertIn(g["design_anchor"],rows[g["objective"]]["design_requirements"])
            for c in g["components"]:self.assertEqual(2,len(c["items"]))
        self.assertEqual({g["objective"] for g in GROUPS.values()},{r["objective_id"] for r in manifest["routes"]})
        oracle=next(o for o in manifest["oracles"] if o["oracle_id"]=="mm110-direct-foundation-exact")
        self.assertIn("test_mm110_direct_probes",oracle["fixture_ids"])
        for r in manifest["routes"]:
            self.assertEqual(oracle["oracle_id"],r["diagnostic_oracle_id"])
            self.assertEqual("MASTERY",r["unlock_policy"])
            self.assertFalse(r["diagnostic_evidence_required"])
        self.assertFalse(set(INDEX)&{v["item_id"] for a in manifest["activities"] for v in a["variants"]})

    def test_all_independent_answers_and_rationale(self):
        self.assertEqual(set(FIXTURES),set(INDEX))
        self.assertEqual(67,len(GROUPS))
        self.assertEqual(196,len(INDEX))
        self.assertEqual(len(INDEX),len({i["prompt"] for i in INDEX.values()}))
        for key,answer in FIXTURES.items():
            with self.subTest(key=key):
                i=INDEX[key]
                self.assertEqual(answer,answer_text(exact(i)))
                self.assertTrue(grade(i,answer,0)["accepted"])
                self.assertFalse(grade(i,answer,1)["accepted"])
                wrong=("[999,999]" if i["operation"]=="exact_set" else {"si":"no","no":"si","par":"impar","impar":"par"}.get(answer,"999"))
                self.assertFalse(grade(i,wrong,0)["accepted"])
                self.assertFalse(grade(i,answer,0)["eligible_evidence"])
                self.assertEqual("INVALID_INPUT",grade(i,"__import__('os')",0)["status"])
    def test_invalid_authored_stimulus_is_inconclusive(self):
        for expr in (["/",1,0],["log_power",1,3],["interval","[0,1]"],["unknown",2,3]):
            result=grade({"operation":"exact_expr","args":[expr]},"1",0)
            self.assertEqual("INCONCLUSIVE",result["status"])
            self.assertFalse(result["eligible_evidence"])

    def test_all_new_groups_recovery_without_credit(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/"probes.sqlite")
            for f in GROUPS:
                if GROUPS[f]["components"][0]["id"]!="foundation":continue
                with self.subTest(f=f):
                    for component in GROUPS[f]["components"]:
                        a=s.start("u",f)
                        self.assertEqual(component["id"],a["component"])
                        self.assertFalse(s.submit("u",a["attempt_id"],FIXTURES[a["id"]],a["choices"].index(INDEX[a["id"]]["choices"][1]))["accepted"])
                        self.assertEqual("REVIEW_AFTER_ATTEMPT",s.report("u")[f]["state"])
                        b=s.start("u",f);self.assertNotEqual(a["id"],b["id"])
                        result=s.submit("u",b["attempt_id"],FIXTURES[b["id"]],b["choices"].index(INDEX[b["id"]]["choices"][0]))
                        self.assertTrue(result["accepted"]);self.assertFalse(result["eligible_evidence"])
                    self.assertEqual("OBSERVED",s.report("u")[f]["state"])
                    self.assertEqual("NOT_OBSERVED",s.report("other")[f]["state"])

    def test_fresh_recovery_isolation_and_compound_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"probes.sqlite";s=Store(path)
            a=s.start("u","F12")
            self.assertEqual(a,Store(path).start("u","F12"))
            self.assertNotIn("args",a);self.assertNotIn("feedback",a)
            self.assertEqual("INVALID_INPUT",s.submit("u",a["attempt_id"],"bad",0)["status"])
            self.assertEqual(a,s.start("u","F12"))
            key=a["choices"].index(INDEX[a["id"]]["choices"][0])
            self.assertFalse(s.submit("u",a["attempt_id"],"999",key)["accepted"])
            self.assertEqual("REVIEW_AFTER_ATTEMPT",s.report("u")["F12"]["state"])
            b=s.start("u","F12")
            self.assertNotEqual(a["id"],b["id"])
            with self.assertRaises(KeyError):s.submit("other",b["attempt_id"],"9",0)
            for _ in range(4):
                b=s.start("u","F12")
                key=b["choices"].index(INDEX[b["id"]]["choices"][0])
                r=s.submit("u",b["attempt_id"],FIXTURES[b["id"]],key)
                self.assertTrue(r["accepted"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual("OBSERVED",Store(path).report("u")["F12"]["state"])
            self.assertEqual("NOT_OBSERVED",s.report("other")["F12"]["state"])
            with self.assertRaises(ValueError):s.start("u","F12")
    def test_exhaustion_does_not_promote(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/"probes.sqlite")
            for _ in range(2):
                a=s.start("u","F02")
                key=a["choices"].index(INDEX[a["id"]]["choices"][1])
                self.assertFalse(s.submit("u",a["attempt_id"],FIXTURES[a["id"]],key)["accepted"])
            self.assertEqual("EXHAUSTED",s.report("u")["F02"]["state"])
            self.assertTrue(s.report("u")["F02"]["components"][0]["review"])
            self.assertNotIn("review",s.report("other")["F02"]["components"][0])
            with self.assertRaises(ValueError):s.start("u","F02")
