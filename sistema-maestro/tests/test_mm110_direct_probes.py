"""Independent literal fixtures and exhaustive adversarial probe checks."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_direct_probes import Store,INDEX,HISTORICAL_INDEX,GROUPS,grade,exact,answer_text,DIAGNOSTIC_ORACLE_ID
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

FIXTURES.update({
  "probe-f02-grado-reducido-1": "2",
  "probe-f02-grado-reducido-2": "0",
  "probe-f03-cancelacion-suma-1": "0",
  "probe-f03-cancelacion-suma-2": "-5",
  "probe-f04-productos-parciales-1": "23",
  "probe-f04-productos-parciales-2": "19",
  "probe-f05-conjugado-cubo-1": "0",
  "probe-f05-conjugado-cubo-2": "-15",
  "probe-f06-factor-verificado-1": "0",
  "probe-f06-factor-verificado-2": "-6",
  "probe-f07-residuo-cociente-1": "3",
  "probe-f07-residuo-cociente-2": "5",
  "probe-f08-dominio-factorizado-1": "(-inf,-9) union (-9,9) union (9,inf)",
  "probe-f08-dominio-factorizado-2": "(-inf,-7) union (-7,0) union (0,inf)",
  "probe-f09-divisor-racional-1": "[-1,-1] union [2,2] union [7,7]",
  "probe-f09-divisor-racional-2": "[-8,-8] union [0,0] union [6,6]",
  "probe-f10-lcd-grado-1": "5",
  "probe-f10-lcd-grado-2": "5",
  "probe-f11-restriccion-interna-1": "[-6,-6] union [4,4]",
  "probe-f11-restriccion-interna-2": "[-2,-2] union [-1,-1]",
  "probe-f13-racionalizacion-monomial-1": "4",
  "probe-f13-racionalizacion-monomial-2": "3",
  "probe-f14-identidad-contradiccion-1": "vacio",
  "probe-f14-identidad-contradiccion-2": "(-inf,inf)",
  "probe-f15-dos-raices-3": "[-11,-11] union [11,11]",
  "probe-f15-dos-raices-2": "[4,4] union [8,8]",
  "probe-f16-raiz-repetida-1": "[3,3]",
  "probe-f16-raiz-repetida-2": "vacio",
  "probe-f17-identidad-restringida-1": "(-inf,4) union (4,inf)",
  "probe-f17-identidad-restringida-2": "(-inf,-5) union (-5,inf)",
  "probe-f18-sustitucion-bicuadrada-1": "[-3,-3] union [-1,-1] union [1,1] union [3,3]",
  "probe-f18-sustitucion-bicuadrada-2": "[-2,-2] union [2,2]",
  "probe-f19-candidato-signo-3": "[4,4]",
  "probe-f19-candidato-signo-2": "[4,4]",
  "probe-f20-casos-distancia-1": "[3,3]",
  "probe-f20-casos-distancia-2": "vacio",
  "probe-f21-modelo-dimensiones-1": "11",
  "probe-f21-modelo-dimensiones-2": "15",
  "probe-f22-interseccion-extremos-1": "(-3,2)",
  "probe-f22-interseccion-extremos-2": "[4,4]",
  "probe-f23-orden-negativo-1": "(-inf,3]",
  "probe-f23-orden-negativo-2": "(-4,inf)",
  "probe-f24-logica-o-1": "(-inf,-6) union [2,inf)",
  "probe-f24-logica-o-2": "(-inf,inf)",
  "probe-f25-signo-cero-aislado-1": "(-inf,-3] union [7,7]",
  "probe-f25-signo-cero-aislado-2": "(-inf,4]",
  "probe-f26-hueco-en-solucion-1": "(-2,8) union (8,inf)",
  "probe-f26-hueco-en-solucion-2": "(-inf,-6) union (-6,3]",
  "probe-f27-distancia-exterior-1": "(-inf,-10) union (2,inf)",
  "probe-f27-distancia-exterior-2": "(-inf,-1] union [9,inf)",
  "probe-f28-presupuesto-estricto-1": "11",
  "probe-f28-presupuesto-estricto-2": "10",
  "probe-f29-reflexion-eje-1": "4",
  "probe-f29-reflexion-eje-2": "8",
  "probe-f30-distancia-coordenadas-1": "10",
  "probe-f30-distancia-coordenadas-2": "13",
  "probe-f31-reconstruir-extremo-1": "14",
  "probe-f31-reconstruir-extremo-2": "5",
  "probe-f33-pertenencia-recta-1": "0",
  "probe-f33-pertenencia-recta-2": "-6",
  "probe-f35-valor-inicial-1": "11",
  "probe-f35-valor-inicial-2": "55",
  "probe-f36-unicidad-declarada-1": "1",
  "probe-f36-unicidad-declarada-2": "0",
  "probe-f37-preimagen-completa-1": "[-9,-9] union [-1,-1]",
  "probe-f37-preimagen-completa-2": "[-2,-2]",
  "probe-f38-restricciones-conjuntas-1": "[-4,6) union (6,inf)",
  "probe-f38-restricciones-conjuntas-2": "(-inf,-5) union (-5,7]",
  "probe-f39-proyeccion-tramo-1": "[2,8)",
  "probe-f39-proyeccion-tramo-2": "[-6,-6]",
  "probe-f40-lugar-extremo-1": "[0,3]",
  "probe-f40-lugar-extremo-2": "[-2,-2]",
  "probe-f41-generatrices-dominio-3": "[0,6]",
  "probe-f41-generatrices-dominio-4": "[-3,0) union (0,5)",
  "probe-f42-transformacion-rango-1": "(-3,13]",
  "probe-f42-transformacion-rango-2": "(-5,10]",
  "probe-f43-cobertura-frontera-1": "[-4,1) union (1,7]",
  "probe-f43-cobertura-frontera-2": "(-6,4]"
})

class DirectProbes(unittest.TestCase):
    def test_foundation_probe_formula_is_recalled_not_shown_as_a_choice(self):
        fixtures=(
            ("probe-f16-foundation-1","9","b²−4ac"),
            ("probe-f16-foundation-2","-44","b²−4ac"),
            ("probe-f45-foundation-1","6","n−1"),
            ("probe-f45-foundation-2","9","n−1"),
        )
        for ident,answer,formula in fixtures:
            with self.subTest(ident=ident):
                item=INDEX[ident]
                self.assertNotIn(formula," ".join(item["choices"]))
                self.assertIn(formula,item["feedback"])
                self.assertTrue(grade(item,answer,0)["accepted"])
                self.assertFalse(grade(item,"999",0)["accepted"])
    def test_foundation_probes_do_not_show_final_answer_before_response(self):
        zero=INDEX["probe-f15-zero-product-2"]
        for choice in zero["choices"]:
            self.assertNotRegex(choice,r"^(?:Sí|No):")
        self.assertTrue(grade(zero,"no",0)["accepted"])
        self.assertFalse(grade(zero,"si",0)["accepted"])
        for ident,expected in (("probe-f51-foundation-1","13"),("probe-f51-foundation-2","162")):
            with self.subTest(ident=ident):
                item=INDEX[ident]
                correct=item["choices"][0]
                self.assertNotIn("L/4",correct)
                self.assertNotIn("x(L−2x)",correct)
                self.assertIn("L/4",item["feedback"])
                self.assertTrue(grade(item,expected,0)["accepted"])
                self.assertFalse(grade(item,"999",0)["accepted"])
    def test_invalid_input_keeps_foundation_probe_active_and_nonpunitive(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"probe.sqlite")
            item=store.start("foundation","F62")
            prior=store.report("foundation")["F62"]
            result=store.submit("foundation",item["attempt_id"],"1/0",0)
            self.assertEqual("INVALID_INPUT",result["status"])
            self.assertFalse(result.get("eligible_evidence",False))
            self.assertEqual(prior,store.report("foundation")["F62"])
            self.assertEqual(item,Store(Path(tmp)/"probe.sqlite").start("foundation","F62"))

    def test_exposure_repair_preserves_history_without_current_observation(self):
        from mm110_guided_bridges import GROUPS as BRIDGES, SUPPLEMENTS
        old="probe-f15-dos-raices-1"
        new="probe-f15-dos-raices-3"
        self.assertEqual({old,"probe-f41-generatrices-dominio-1","probe-f41-generatrices-dominio-2","probe-f19-candidato-signo-1"},set(HISTORICAL_INDEX))
        self.assertFalse(set(INDEX)&set(HISTORICAL_INDEX))
        self.assertEqual(HISTORICAL_INDEX[old]["args"][0],BRIDGES["F15"]["withdrawal"]["expr"])
        self.assertNotEqual(INDEX[new]["args"][0],BRIDGES["F15"]["withdrawal"]["expr"])
        self.assertFalse(grade(INDEX[new],"[-7,-7] union [7,7]",0)["accepted"])
        self.assertFalse(grade(INDEX[new],"[11,11]",0)["accepted"])
        for oldid,newid,wrong in [
            ("probe-f41-generatrices-dominio-1","probe-f41-generatrices-dominio-3","[0,inf)"),
            ("probe-f41-generatrices-dominio-2","probe-f41-generatrices-dominio-4","(-inf,0) union (0,inf)"),
        ]:
            self.assertTrue(any(HISTORICAL_INDEX[oldid]["args"][0]==row["expr"]
                                for row in SUPPLEMENTS["F41-generatrices"]["rows"]))
            self.assertFalse(grade(INDEX[newid],wrong,0)["accepted"])
        with tempfile.TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/"probes.sqlite")
            # Simulate a persisted session from r1 before the replacement.
            key="a"*32
            def seed(state):
                state["attempts"][key]={"group":"F15","component":"dos-raices","item":old,"order":[0,1,2]}
            s._run("legacy",seed)
            a=s.start("legacy","F15")
            self.assertNotEqual(a["id"],old)
            historical=s.submit("legacy",key,"[-7,-7] union [7,7]",0)
            self.assertTrue(historical["accepted"])
            self.assertFalse(historical["eligible_evidence"])
            self.assertEqual(historical,s.submit("legacy",key,"[-7,-7] union [7,7]",0))
            state=s.report("legacy")["F15"]["components"][1]
            self.assertEqual("NOT_OBSERVED",state["state"])
            self.assertEqual(2,state["remaining"])
            self.assertTrue(s.submit("legacy",a["attempt_id"],FIXTURES[a["id"]],a["choices"].index(INDEX[a["id"]]["choices"][0]))["accepted"])
            b=s.start("legacy","F15")
            self.assertEqual(new,b["id"])
            self.assertTrue(s.submit("legacy",b["attempt_id"],FIXTURES[new],b["choices"].index(INDEX[new]["choices"][0]))["accepted"])
            self.assertEqual("OBSERVED",s.report("legacy")["F15"]["state"])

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
        self.assertEqual(137,sum(len(g["components"]) for g in GROUPS.values()))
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
        self.assertEqual(274,len(INDEX))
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
            for _ in range(sum(len(c["items"]) for c in GROUPS["F02"]["components"])):
                a=s.start("u","F02")
                key=a["choices"].index(INDEX[a["id"]]["choices"][1])
                self.assertFalse(s.submit("u",a["attempt_id"],FIXTURES[a["id"]],key)["accepted"])
            self.assertEqual("EXHAUSTED",s.report("u")["F02"]["state"])
            self.assertTrue(s.report("u")["F02"]["components"][0]["review"])
            self.assertNotIn("review",s.report("other")["F02"]["components"][0])
            with self.assertRaises(ValueError):s.start("u","F02")


class DiagnosticOracleTraceability(unittest.TestCase):
    def test_all_67_families_resolve_to_the_declared_exact_diagnostic_oracle(self):
        self.assertEqual(67, len(GROUPS))
        self.assertEqual(274, len(INDEX))
        self.assertEqual(set(INDEX), set(FIXTURES))
        self.assertEqual({DIAGNOSTIC_ORACLE_ID}, {g["diagnostic_oracle_id"] for g in GROUPS.values()})
        root = Path(__file__).resolve().parents[1]
        trace = json.loads((root / "docs/mm110/MM110_DESIGN_TRACE.json").read_text(encoding="utf8"))
        self.assertEqual(67, len(trace["families"]))
        traced = {f["objective_id"]: f for f in trace["families"]}
        self.assertEqual({g["objective"] for g in GROUPS.values()}, set(traced))
        for group in GROUPS.values():
            family = traced[group["objective"]]
            self.assertEqual(DIAGNOSTIC_ORACLE_ID, family["diagnostic_oracle_id"])
            self.assertEqual(group["id"], family["objective_id"].replace("mm110-", "").upper())
