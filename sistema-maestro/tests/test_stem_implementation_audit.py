import base64
from copy import deepcopy
import hashlib
from unittest.mock import patch
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from implementation_audit import REPOS,MASTER,PACE,PAIR,policy_check,derive_cell,summarize_cells,tree_at,read_text,contract_review,license_scope,REVIEWED_CANONICAL,REVIEWED_ENTRIES,LOCAL_AUTHORITY,PROMPT,SCI_PROMPT,verify_supplementary_pin,DIRECTIVE,HISTORICAL_WITNESSES,CONTRACT_PATHS,REVIEWED_PIN_BASES,reviewed_entry,PAIR_SOURCES

A="a"*40
B="b"*40
UNI_ENTRY_TEXT = "# Academia Play — entrada operativa UNI v6.1\n\nEn `curriculum/mm110`, seguir el [Mensaje 0 de UNI v6.1](sistema-maestro/PROMPT_MAESTRO.md) y el orden canónico de la [Constitución](sistema-maestro/CONSTITUCION.md). Por decisión expresa del propietario del 16-dic-2026, UNI v6.1 y STEM v2.2 son definitivos y vigentes; su vigencia no depende de completar la migración de lectores, esquemas o pins de STEM §10. Mientras se adaptan, conservar los contratos y estados locales existentes: no escribir estados incompatibles ni inferir PASS.\n\nResolver el repositorio `c2melendez/Academia_Play`, la rama, HEAD, PR, escritor exclusivo y evidencias del proveedor antes de actuar. Aplicar la semántica de `sistema-maestro/RUNBOOK.md`. Usar `ESTADO` por defecto, `INICIAR` si se aporta un primer curso con sus fuentes y `CONTINUAR`/`AVANZA` cuando se solicite ejecución. Consultar `continuity.json`, conservar IDs y exigir `APROBAR_DISEÑO` exacto cuando corresponda.\n\nUsar la directiva transversal y `sistema-maestro/stem/pace.py` bajo los pins del Mensaje 0. Continuidad y selección consultan SAC solo para el alcance y SHA verificados. Priorizar MM-110 y las mejoras elegibles del currículo adoptado. Conservar las evidencias y permisos por producto. La publicación docente requiere cierre de módulo, CI exacta y revisión del despliegue conforme a UNI §13.\n\n## Enmienda del propietario 2026-12-14 — STEM-CORTE-20261214-01\nLeer [UNI v6.1](https://github.com/c2melendez/Academia_Play/blob/3f0c0183a28bd8d76448b53004fa262cc0bd661f/sistema-maestro/stem/v2.2/PROMPT_UNI.md), [STEM v2.2](https://github.com/c2melendez/Academia_Play/blob/8aff410afff5af46d06b8ad1d13fecd74741c6f0/sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md) y [corte coordinado](https://github.com/c2melendez/Academia_Play/blob/ba4666a5089d04dafd6d1309e2ecab790452e775/sistema-maestro/stem/CORTE_2026-12-14.md) por revisión exacta. Las decisiones expresas de proveedor y vigencia prevalecen en su materia; la migración integral de perfiles/lectores sigue §10 y no concede PASS. Mantener CONSTITUCION, RUNBOOK, GATES, esquema, APROBAR_DISEÑO, rúbrica U01–U20 y decisión BD aplazada.\n\n## Decisión del propietario 2026-12-16\nAplicar UNI §14 al trabajo elegible de MM-110. La adaptación técnica de lectores, esquemas y referencias mantiene la vigencia del mandato y no modifica gates, enums, presupuesto, producción ni la BD aplazada sin el mecanismo y autorización correspondientes.\n\n**Publicación docente UNI.** Solo al cierre efectivo de cada módulo interno de cada asignatura, después de auditoría/corrección/revalidación y CI exacta, desplegar la aplicación acumulativa en Render del propietario (cuenta uselessherohn@gmail.com). Workspace tea-da9r0j2jnfac73elnj4g; servicio uni-docente-mm110-hn srv-dccgfmmtlv9c73d1gscg; https://uni-docente-mm110-hn.onrender.com; repositorio c2melendez/Academia_Play, release/uni-docente. Proveedor confirmó plan free y auto-deploy off. Comprobar identidad, permisos, cuota/coste $0, SHA, release, deploy ID y smoke. No desplegar por commit, PR, documentación, cierre STEM ni retroactivamente por DONE_LOCAL histórico; agrupar correcciones al próximo módulo cerrado. Cualquier excepción fuera de cierre requiere decisión expresa. Sin cuota, conservar corte local y continuar independientes; no declarar LIVE. GitHub Pages anterior es evidencia histórica/auxiliar de revisión, no destino vigente; conservar sus pruebas de exportación/navegación y artefactos CI, no publicar automáticamente. No tocar producción, servicio estático histórico, datos reales, pagos ni Supabase/persistencia diferida. El cierre de módulo local, publicación, técnico, docente y empírico se registran por separado.\n\n**VIGENCIA-STEM-001.** Mismos criterios de cierre que ADM/SCI. IMPLEMENTADO, IMPLEMENTADO — VIGENTE, REVALIDACIÓN PENDIENTE, REABIERTO POR REGRESIÓN; separar implementación histórica y vigencia por impacto transitivo, no reabrir por SHA ajeno, no repetir certificaciones compatibles. Incertidumbre REVIEW, defecto demostrado reabre solo alcance afectado. Mantener estados/lectores actuales hasta pruebas y migración, no convertir cierre STEM en aprobación curricular ni publicación. STEM-05 prioridad transversal, evidencia exacta, CAS y no duplicación.\n"
UNI_PROFILE_TEXT = {
 "sistema-maestro/stem/v2.2/PROMPT_UNI.md": "perfil UNI v2.2 revisado\\n",
 "sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md": "perfil STEM v2.2 revisado\\n",
}


def uni_links():
    import implementation_audit as m
    pins = {path: (m.UNI_V6_URL_PINS[path][0], blob(UNI_PROFILE_TEXT[path])["sha"])
            for path in m.UNI_V6_URL_PINS}
    return patch.dict(m.UNI_V6_URL_PINS, pins)


def blob(s):
    raw=s.encode()
    return {"sha":hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest(),
            "encoding":"base64","content":base64.b64encode(raw).decode()}

class ImplementationAuditTests(unittest.TestCase):
    def test_adm_v21_publication_provider_is_unambiguous(self):
        profile = (Path(__file__).resolve().parents[1] / "stem/v2/PROMPT_ADM.md").read_text(encoding="utf-8")
        self.assertIn("actualmente en GitHub Pages, no en Render:", profile)
        self.assertIn("Las referencias históricas a Render no describen el destino vigente.", profile)
        self.assertNotIn("GitHub Pages, no en GitHub Pages", profile)
        for site in ("desafio-gramatical", "academia-paa-phuma"):
            self.assertIn("https://c2melendez.github.io/" + site + "/", profile)
        self.assertIn("CI nativa SUCCESS, build/deploy de Pages SUCCESS", profile)
        self.assertIn("revision-docente.txt", profile)
        self.assertIn("no activa ADM v2.1", profile)

    def test_uni_v6_accepts_exact_pins_only_for_the_curricular_profile(self):
        from implementation_audit import UNI_V6_DEPS, UNI_V6_LOCAL, UNI_V6_SAC, UNI_BOUNDARY_OBSERVED

        root = Path(__file__).resolve().parents[2]
        canonical = {path: expected for path, (_, expected) in UNI_V6_DEPS.items()}
        tree = {**UNI_V6_LOCAL, **canonical, "continuity.json": A, **{p: b for p, (_, b) in UNI_BOUNDARY_OBSERVED.items()}}
        # The positive witness is the reviewed v6.1 entry, now the real consumer
        # file. Negative controls must still reject a later candidate.
        from implementation_audit import UNI_V6_ENTRY
        entry = blob(UNI_ENTRY_TEXT)
        self.assertEqual(UNI_V6_ENTRY, entry["sha"])
        stale = False

        def get(repo, path):
            if path.startswith("compare/"):
                return {"merge_base_commit": {"sha": A if stale else path[8:].split("...")[0]}}
            name = path.removeprefix("contents/").split("?", 1)[0]
            if name == PROMPT:
                return entry
            if name in UNI_PROFILE_TEXT:
                return blob(UNI_PROFILE_TEXT[name])
            return blob((root / name).read_text(encoding="utf-8"))

        policy = policy_check(get, "UNI", REPOS["AP"], B, UNI_V6_SAC, canonical)
        self.assertEqual("UNI_V6", policy["profile"])
        self.assertNotIn("profile", policy_check(get, "AP", REPOS["AP"], B, UNI_V6_SAC, canonical))

        def review(local=tree, upstream=canonical, current_policy=policy, coordinator_tree=None):
            return contract_review(get, "UNI", B, UNI_V6_SAC, local, upstream, current_policy, {}, coordinator_tree)

        with uni_links():
            coordinator_tree = {
                "sistema-maestro/stem/implementation_audit.py": "c" * 40,
                "sistema-maestro/stem/policy_sentinel.py": "d" * 40,
            }
            success = review(coordinator_tree=coordinator_tree)
            self.assertEqual("INTEROPERABILITY_VERIFIED", success["status"])
            self.assertEqual("UNI_V6_EXACT_SCOPE", success["review_profile"])
            self.assertEqual(set(success["uni_v2_2_links"]), set(UNI_PROFILE_TEXT))
            boundary = success["dependency_boundary"]
            self.assertEqual(boundary["unreviewed_changes"], [])
            self.assertFalse(boundary["boundary_complete"])
            self.assertEqual(boundary["impact"], "NO_INDEPENDENCE_PROOF")
            self.assertEqual(boundary["untracked_pertinent"]["sistema-maestro/stem/implementation_audit.py"]["coordinator"], "c" * 40)
            self.assertEqual(boundary["untracked_pertinent"]["sistema-maestro/stem/policy_sentinel.py"]["coordinator"], "d" * 40)
            self.assertEqual("REVIEW_REQUIRED", review({**tree, MASTER: A, PACE: A})["status"])
            self.assertEqual("REVIEW_REQUIRED", review(upstream={**canonical, PACE: A})["status"])
            self.assertEqual("REVIEW_REQUIRED", review({**tree, "sistema-maestro/RUNBOOK.md": A})["status"])
            self.assertEqual("REVIEW_REQUIRED", review(current_policy={**policy, "entry_blob": A})["status"])
            stale = True
            self.assertEqual("REVIEW_REQUIRED", review()["status"])


    def test_uni_v2_2_links_require_identity_and_integration(self):
        import implementation_audit as m
        UNI_V6_SAC = m.UNI_V6_SAC
        root = Path(__file__).resolve().parents[2]
        entry = blob(UNI_ENTRY_TEXT)
        canonical = {p: v for p, (_, v) in m.UNI_V6_DEPS.items()}
        master_path = "sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md"
        linked = m.UNI_V6_URL_PINS[master_path][0]
        witness = m.UNI_V6_URL_WITNESSES.get(master_path)

        def make(not_integrated=False, altered=None):
            def get(repo, path):
                if path.startswith("contents/"):
                    name = path.removeprefix("contents/").split("?", 1)[0]
                    if name == PROMPT:
                        return entry
                    if name in UNI_PROFILE_TEXT:
                        ref = path.rsplit("ref=", 1)[-1]
                        if altered and ref == altered:
                            return blob("alterado\n")
                        return blob(UNI_PROFILE_TEXT[name])
                    return blob((root / name).read_text(encoding="utf-8"))
                if path.startswith("compare/"):
                    ref = path[8:].split("...")[0]
                    if not_integrated and ref == linked:
                        return {"merge_base_commit": {"sha": "f" * 40}}
                    return {"merge_base_commit": {"sha": ref}}
                raise AssertionError(path)
            return get

        policy = policy_check(make(), "UNI", REPOS["AP"], B, m.UNI_V6_SAC, canonical)
        self.assertEqual(set(policy["uni_url_pins"]), set(UNI_PROFILE_TEXT))
        tree = {**m.UNI_V6_LOCAL, **canonical, "continuity.json": A, **{p: b for p, (_, b) in m.UNI_BOUNDARY_OBSERVED.items()}}
        with uni_links():
            ok = contract_review(make(), "UNI", B, UNI_V6_SAC, tree, canonical, policy, {})
            self.assertEqual("INTEROPERABILITY_VERIFIED", ok["status"])
            self.assertEqual(ok["uni_v2_2_links"][master_path]["integrated_witness"], linked)
            # The current linked revision must be integrated and exact.
            self.assertEqual("REVIEW_REQUIRED", contract_review(
                make(not_integrated=True), "UNI", B, UNI_V6_SAC, tree, canonical, policy, {})["status"])
            self.assertEqual("REVIEW_REQUIRED", contract_review(
                make(altered=linked), "UNI", B, UNI_V6_SAC, tree, canonical, policy, {})["status"])
            moved = {**policy, "uni_url_pins": {**policy["uni_url_pins"], master_path: "d" * 40}}
            self.assertEqual("REVIEW_REQUIRED", contract_review(
                make(), "UNI", B, UNI_V6_SAC, tree, canonical, moved, {})["status"])


    def test_uni_unrelated_change_conserves_verified_scope(self):
        # A pertinent dependency change must invalidate; a change outside the
        # reconstructed closure must leave the verified scope intact.
        root = Path(__file__).resolve().parents[2]
        from implementation_audit import UNI_V6_DEPS, UNI_V6_LOCAL, UNI_V6_SAC, UNI_V6_ENTRY
        raw = UNI_ENTRY_TEXT.encode("utf-8")
        entry = {"sha": hashlib.sha1(("blob %d" % len(raw)).encode() + bytes(1) + raw).hexdigest(),
                 "encoding": "base64", "content": base64.b64encode(raw).decode()}
        self.assertEqual(UNI_V6_ENTRY, entry["sha"])
        canonical = {path: expected for path, (_, expected) in UNI_V6_DEPS.items()}

        def get(repo, path):
            if path.startswith("compare/"):
                return {"merge_base_commit": {"sha": path[8:].split("...")[0]}}
            name = path.removeprefix("contents/").split("?", 1)[0]
            if name == PROMPT:
                return entry
            if name in UNI_PROFILE_TEXT:
                return blob(UNI_PROFILE_TEXT[name])
            return blob((root / name).read_text(encoding="utf-8"))

        policy = policy_check(get, "UNI", REPOS["AP"], B, UNI_V6_SAC, canonical)
        tree = {**UNI_V6_LOCAL, **canonical, "continuity.json": A,
                "sistema-maestro/stem/STEM-03.md": A, "web/index.html": A}
        with uni_links():
            verified = contract_review(get, "UNI", B, UNI_V6_SAC, tree, canonical, policy, {})
            self.assertEqual("INTEROPERABILITY_VERIFIED", verified["status"])
            self.assertTrue(verified["transitive_dependencies"]["complete"])
            changed = contract_review(get, "UNI", B, UNI_V6_SAC, {**tree, "sistema-maestro/GATES.md": A},
                                      canonical, policy, {})
            self.assertEqual("REVIEW_REQUIRED", changed["status"])


    def test_uni_transitive_graph_rejects_missing_and_mismatched_nodes(self):
        from implementation_audit import reconstruct_uni_transitive_deps, UNI_V6_TRANSITIVE_BLOBS
        complete = reconstruct_uni_transitive_deps(dict(UNI_V6_TRANSITIVE_BLOBS))
        self.assertTrue(complete["complete"])
        self.assertEqual(len(complete["closure"]), 8)
        missing_path = "sistema-maestro/stem/v2/PROMPT_UNI.md"
        missing = reconstruct_uni_transitive_deps(
            {p: b for p, b in UNI_V6_TRANSITIVE_BLOBS.items() if p != missing_path})
        self.assertFalse(missing["complete"])
        self.assertIn(missing_path, missing["missing"])
        changed_path = "sistema-maestro/RUNBOOK.md"
        mismatched = reconstruct_uni_transitive_deps(
            {**UNI_V6_TRANSITIVE_BLOBS, changed_path: A})
        self.assertFalse(mismatched["complete"])
        self.assertIn(changed_path, mismatched["mismatched"])
    def test_complete_matrix_and_no_closure_by_filename(self):
        rows=[derive_cell(m,i,(),{m:{}},None,None,{},A) for m in REPOS for i in range(1,9)]
        self.assertEqual(sum(summarize_cells(rows).values()),40)
        self.assertEqual(summarize_cells(rows)["IMPLEMENTADO"],0)
        with self.assertRaises(ValueError):summarize_cells(rows[:-1])
        with self.assertRaises(ValueError):summarize_cells(rows[:-1]+[rows[0]])

    def test_missing_pilot_vs_unverified_consolidation_and_active_campaign(self):
        p=derive_cell("PLUS",2,(),{"PLUS":{}},None,None,{},A)
        self.assertEqual(p["state"],"PENDIENTE")
        q=derive_cell("AP",4,(),{"AP":{}},None,None,{},A)
        self.assertEqual(q["state"],"NO_VERIFICADO")
        r=derive_cell("PLUS",2,(),{"PLUS":{}},None,None,{"status":"CURRENT_CAMPAIGN_PENDING","current_base":A},A)
        self.assertEqual(r["state"],"EN_VALIDACION")
        self.assertFalse(r["closure_authorized"])

    def test_policy_content_drift_not_silently_accepted(self):
        url="https://github.com/c2melendez/Academia_Play/blob/"+B+"/"
        entry="Enmienda STEM-08 v1.2\n"+url+MASTER+"\n"+url+PACE
        canonical={MASTER:blob("v1.2")["sha"],PACE:blob("pace")["sha"]}
        def get(repo,path):
            if path.startswith("contents/qa/certification/CONTINUATION_PROMPT.md"):return blob(entry)
            if path.startswith("contents/"+MASTER):return blob("v1.1")
            if path.startswith("contents/"+PACE):return blob("pace")
            if path.startswith("compare/"):return {"merge_base_commit":{"sha":B}}
            raise AssertionError(path)
        result=policy_check(get,"LITE",REPOS["LITE"],A,A,canonical)
        self.assertFalse(result["content_compatible"])
        self.assertEqual(result["links"][MASTER]["status"],"STALE_OR_DIFFERENT_CONTENT")
        self.assertEqual(result["links"][PACE]["status"],"COMPATIBLE_CONTENT")

    def test_tampered_blob_and_truncated_tree_rejected(self):
        with self.assertRaises(ValueError):read_text(lambda *args:dict(blob("x"),sha=A),REPOS["AP"],A,MASTER)
        def get(repo,path):
            if path.startswith("git/commits/"):return {"sha":A,"tree":{"sha":B}}
            return {"sha":B,"truncated":True,"tree":[]}
        with self.assertRaises(ValueError):tree_at(get,REPOS["AP"],A)

    def test_license_absence_is_restriction_not_permission(self):
        r=license_scope({"vendor/lib/LICENSE":A},{})
        self.assertEqual(r["status"],"UNDECLARED_RESTRICTED")
        self.assertFalse(r["redistribution_authorized"])
        self.assertEqual(r["license_paths"],["vendor/lib/LICENSE"])
        self.assertEqual(license_scope({"LICENSE":A},{"license":{"spdx_id":"MIT"}})["status"],"REVIEW_DECLARATION")

    def test_contract_changed_entry_or_canonical_fails_closed(self):
        policy={"entry_blob":REVIEWED_ENTRIES["LITE"],"entry":SCI_PROMPT,"content_compatible":True,"links":{}}
        for canon,entry in ((dict(REVIEWED_CANONICAL,**{MASTER:A}),policy),
                            (REVIEWED_CANONICAL,dict(policy,entry_blob=A)),
                            (REVIEWED_CANONICAL,dict(policy,content_compatible=False))):
            result=contract_review(lambda *args:self.fail("must reject before fetching"),"LITE",A,B,{},canon,entry,{})
            self.assertEqual(result["status"],"REVIEW_REQUIRED")
            self.assertFalse(result["license"]["redistribution_authorized"])

    def test_ap_contract_requires_real_curriculum_authority_and_exact_blob(self):
        policy={"entry_blob":REVIEWED_ENTRIES["UNI"],"entry":PROMPT,"content_compatible":True,"links":{}}
        result=contract_review(lambda *args:blob("changed"),"UNI",A,B,{},REVIEWED_CANONICAL,policy,{})
        self.assertEqual(result["status"],"REVIEW_REQUIRED")
        self.assertEqual(result["reason"],"local policy identity drift")

    def test_unreviewed_license_does_not_grant_contract_closure(self):
        policy={"entry_blob":REVIEWED_ENTRIES["PLAY"],"entry":PROMPT,"content_compatible":True,"links":{}}
        result=contract_review(lambda *args:self.fail("must reject before fetching"),"PLAY",A,B,{"LICENSE":A},REVIEWED_CANONICAL,policy,{"license":{"spdx_id":"MIT"}})
        self.assertEqual(result["status"],"REVIEW_REQUIRED")
        self.assertFalse(result["license"]["redistribution_authorized"])

    def test_exact_historical_witness_is_required_for_divergent_pin(self):
        member,dest,ref=next(iter(HISTORICAL_WITNESSES))
        witness=HISTORICAL_WITNESSES[(member,dest,ref)]
        expected=blob("reviewed historical directive")["sha"]
        def get(repo,path):
            if path.startswith("contents/"):return blob("reviewed historical directive")
            if path.startswith("compare/"+ref+"..."):return {"merge_base_commit":{"sha":A}}
            if path.startswith("compare/"+witness+"..."):return {"merge_base_commit":{"sha":witness}}
            raise AssertionError(path)
        row=verify_supplementary_pin(get,member,dest,ref,expected,B)
        self.assertEqual(row["integrated_witness"],witness)
        with self.assertRaises(ValueError):verify_supplementary_pin(get,"SIM",dest,ref,expected,B)
        def changed(repo,path):
            if path.startswith("contents/") and ("ref="+witness) in path:return blob("changed")
            return get(repo,path)
        with self.assertRaises(ValueError):verify_supplementary_pin(changed,member,dest,ref,expected,B)

    def test_scoped_contract_drift(self):
        canonical=dict(REVIEWED_CANONICAL,**{PAIR:A})
        for member in CONTRACT_PATHS:
            result=contract_review(lambda *args:self.fail("must reject incompatible pins before fetch"),member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertEqual(result["changed_dependencies"],[PAIR] if member in ("AP","PLAY","SIM") else [])
            self.assertEqual(result["status"],"REVIEW_REQUIRED")

    def test_shared_pace_change_invalidates_every_member(self):
        canonical=dict(REVIEWED_CANONICAL,**{PACE:A})
        for member in CONTRACT_PATHS:
            result=contract_review(lambda *args:self.fail("must stop at changed contract"),member,A,B,{},canonical,{}, {})
            self.assertEqual(result["changed_dependencies"],[PACE])
            self.assertEqual(result["status"],"REVIEW_REQUIRED")

    def test_pin_refresh_only_preserves_exact_reviewed_prose_and_integrated_content(self):
        member="LITE"
        bases=REVIEWED_PIN_BASES[member]
        prefix="https://github.com/c2melendez/Academia_Play/blob/"
        old="Preserve all local gates\n"+"\n".join(prefix+r+"/"+d for d,r in bases.items())
        new="Preserve all local gates\n"+"\n".join(prefix+B+"/"+d for d in bases)
        policy={"links":{d:{"revision":B,"blob":REVIEWED_CANONICAL[d],"same_content_as_main":True,"revision_ancestor_of_main":True} for d in bases}}
        with patch.dict(REVIEWED_ENTRIES,{member:blob(old)["sha"]}):
            self.assertEqual(reviewed_entry(member,new,blob(new)["sha"],policy,REVIEWED_CANONICAL),"VERIFIED_PIN_REFRESH")
            changed=new.replace("Preserve","Skip")
            self.assertIsNone(reviewed_entry(member,changed,blob(changed)["sha"],policy,REVIEWED_CANONICAL))
            policy["links"][PACE]["revision_ancestor_of_main"]=False
            self.assertIsNone(reviewed_entry(member,new,blob(new)["sha"],policy,REVIEWED_CANONICAL))
            policy["links"][PACE]["revision_ancestor_of_main"]=True
            policy["links"][PACE]["blob"]=A
            self.assertIsNone(reviewed_entry(member,new,blob(new)["sha"],policy,REVIEWED_CANONICAL))

    def test_refreshed_candidate_receipt_never_bypasses_stale_policy(self):
        for member in ("LITE", "PLUS", "PLAY", "SIM"):
            with self.subTest(member=member):
                policy={"entry_blob":REVIEWED_ENTRIES[member],
                        "content_compatible":False,"links":{}}
                result=contract_review(lambda *args:self.fail("must reject stale pin before fetching"),
                                       member,A,B,{},REVIEWED_CANONICAL,policy,{})
                self.assertEqual(result["status"],"REVIEW_REQUIRED")
                self.assertEqual(result["reason"],"mandatory policy pin incompatible")

    def test_mixed_pin_receipts_preserve_full_entry_and_reject_stale_contract(self):
        prefix="https://github.com/c2melendez/Academia_Play/blob/"
        for member in ("LITE","PLUS","PLAY","SIM"):
            with self.subTest(member=member):
                bases=dict(REVIEWED_PIN_BASES[member], **{PACE:A})
                self.assertNotEqual(bases[MASTER],bases[PACE])
                old="Local authority preserved\n"+"\n".join(prefix+r+"/"+d for d,r in bases.items())
                new="Local authority preserved\n"+"\n".join(prefix+B+"/"+d for d in bases)
                policy={"links":{d:{"revision":B,"blob":REVIEWED_CANONICAL[d],
                                    "same_content_as_main":True,"revision_ancestor_of_main":True} for d in bases}}
                with patch.dict(REVIEWED_ENTRIES,{member:blob(old)["sha"]}), patch.dict(REVIEWED_PIN_BASES,{member:bases}):
                    self.assertEqual(reviewed_entry(member,new,blob(new)["sha"],policy,REVIEWED_CANONICAL),
                                     "VERIFIED_PIN_REFRESH")
                    policy["links"][MASTER]["same_content_as_main"]=False
                    self.assertIsNone(reviewed_entry(member,new,blob(new)["sha"],policy,REVIEWED_CANONICAL))

    def test_integrated_pace_receipt_rejects_old_pace_even_with_exact_entry(self):
        for member in ("LITE","PLUS","PLAY","SIM"):
            with self.subTest(member=member):
                canonical=dict(REVIEWED_CANONICAL, **{PACE:"db64066301cec60c86ee3c2f7491994e821357d7"})
                policy={"entry_blob":REVIEWED_ENTRIES[member],"content_compatible":True,"links":{}}
                result=contract_review(lambda *args:self.fail("must reject changed pace before fetching"),
                                       member,A,B,{},canonical,policy,{})
                self.assertEqual(result["status"],"REVIEW_REQUIRED")

    def test_audit_rechecks_coordinator_last_and_invalidates_dependent_reviews(self):
        import implementation_audit as audit_module
        for changed in ("AP","LITE",None):
            with self.subTest(changed=changed):
                calls={}; order=[]
                def key(repo,branch):
                    if branch=="curriculum/mm110":return "UNI"
                    return next(m for m,r in REPOS.items() if r==repo)
                def fake_head(get,repo,branch):
                    m=key(repo,branch);calls[m]=calls.get(m,0)+1;order.append(m)
                    return B if m==changed and calls[m]>1 else A
                def fake_get(repo,path):
                    if not path:return {"full_name":repo,"default_branch":"main"}
                    if path.startswith("actions/runs?"):return {"total_count":0,"workflow_runs":[]}
                    raise AssertionError(path)
                tree={**REVIEWED_CANONICAL,SCI_PROMPT:A,PROMPT:A}
                def fake_read(get,repo,sha,path):
                    if path in REVIEWED_CANONICAL:return "",REVIEWED_CANONICAL[path]
                    raise ValueError("no pilot in synthetic fixture")
                with patch.object(audit_module,"head",side_effect=fake_head), \
                     patch.object(audit_module,"resolve_science",return_value="science"), \
                     patch.object(audit_module,"tree_at",return_value=tree), \
                     patch.object(audit_module,"read_text",side_effect=fake_read), \
                     patch.object(audit_module,"policy_check",return_value={"content_compatible":True}), \
                     patch.object(audit_module,"contract_review",return_value={"status":"INTEROPERABILITY_VERIFIED"}), \
                     patch.object(audit_module,"observe_play",return_value={"status":"UNKNOWN"}):
                    result=audit_module.audit(get=fake_get)
                self.assertEqual(order[-1],"AP")
                cells={x["repository"]:x for x in result["cells"] if x["stem"]=="STEM-01"}
                if changed=="AP":
                    self.assertNotIn("AP",result["heads"])
                    self.assertEqual(result["contract_reviews"],{})
                    self.assertEqual(result["policy_checks"],{})
                    self.assertTrue(all(not x["closure_authorized"] for x in cells.values()))
                    self.assertIn("PLAY_CANONICAL_SNAPSHOT",result["errors"])
                elif changed=="LITE":
                    self.assertNotIn("LITE",result["contract_reviews"])
                    self.assertFalse(cells[REPOS["LITE"]]["closure_authorized"])
                    self.assertTrue(cells[REPOS["PLAY"]]["closure_authorized"])
                else:
                    self.assertTrue(cells[REPOS["LITE"]]["closure_authorized"])
                    self.assertTrue(cells[REPOS["PLAY"]]["closure_authorized"])


class ScopedObservationTests(unittest.TestCase):
    def test_inventory_without_receipt_is_not_native_diagnostic(self):
        from implementation_audit import observation
        member={"current_head":A,"execution_checkout":None,"matrix_inventory":{"source_case_candidate_rows":3451},
                "native_diagnostic_status":{"status":"UNKNOWN"},"global_accepted":None,"global_denominator":None}
        r=observation("LITE",A,{},{"members":{REPOS["LITE"]:member}},{},{})
        self.assertEqual(r["kind"],"SCI_SOURCE_INVENTORY_ONLY")
        self.assertEqual(r["source_cases"],3451)
        self.assertIsNone(r["run_id"])
        self.assertIsNone(r["global_accepted"])

    def test_only_valid_receipt_preserves_diagnostic_kind(self):
        from implementation_audit import observation
        member={"current_head":A,"execution_checkout":B,"run_id":10,"artifact_id":20,
                "native_diagnostic":{"certification_pass_count":0}}
        def observe(row):
            return observation("LITE",A,{},{"members":{REPOS["LITE"]:row}},{},{})
        self.assertEqual(observe(member)["kind"],"SCI_NATIVE_DIAGNOSTIC")
        for changed in ({"artifact_id":None},{"execution_checkout":None},{"native_diagnostic":{}},
                        {"native_diagnostic_status":{"status":"UNKNOWN"}}):
            self.assertEqual(observe(dict(member,**changed))["kind"],"SCI_SOURCE_INVENTORY_ONLY")

    def test_runs_unavailable_preserves_verified_tree_not_execution(self):
        import implementation_audit as module
        from urllib.error import HTTPError
        def get(repo,path):
            if not path:return {"full_name":repo,"default_branch":"main"}
            if path.startswith("actions/runs?"):raise HTTPError("https://api.github.com",403,"forbidden",{"X-RateLimit-Remaining":"0"},None)
            raise AssertionError(path)
        with patch.object(module,"head",return_value=A), \
             patch.object(module,"resolve_science",return_value="science"), \
             patch.object(module,"tree_at",return_value={SCI_PROMPT:B}), \
             patch.object(module,"read_text",side_effect=ValueError("no canonical policy")), \
             patch.object(module,"observe_play",return_value={"status":"UNKNOWN"}):
            r=module.audit(get=get)
        self.assertEqual(len(r["heads"]),6)
        self.assertEqual(r["current_runs_reported"],{})
        self.assertEqual(r["errors"]["LITE_RUNS"],"HTTP 403: RATE_LIMIT_EXHAUSTED")
        self.assertEqual(r["counts"]["IMPLEMENTADO"],0)


class DependencyIsolationTests(unittest.TestCase):
    def test_changed_master_preserves_unchanged_pace_without_closure(self):
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:A})
        for member in CONTRACT_PATHS:
            r=contract_review(lambda *args:self.fail("review required before full verification"),
                              member,A,B,{},canonical,{}, {})
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
            self.assertEqual(r["changed_dependencies"],[MASTER])
            self.assertIn(PACE,r["unchanged_dependencies"])
            self.assertEqual(r["dependency_checks"][PACE]["status"],"UNCHANGED_REVIEWED_BLOB")
            self.assertEqual(r["dependency_authority"],"IDENTITY_ONLY_NO_PASS_NO_REUSE")

    def test_missing_pair_is_unknown_only_for_consumers(self):
        canonical={k:v for k,v in REVIEWED_CANONICAL.items() if k!=PAIR}
        for member in CONTRACT_PATHS:
            r=contract_review(lambda *args:self.fail("must stop before fetch"),member,A,B,{},canonical,{}, {})
            relevant=member in ("AP","PLAY","SIM")
            self.assertEqual(r["unverified_dependencies"],[PAIR] if relevant else [])
            self.assertEqual(r["changed_dependencies"],[])
            self.assertIn(PACE,r["unchanged_dependencies"])
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
            if relevant:
                self.assertIsNone(r["dependency_checks"][PAIR]["observed_blob"])
                self.assertEqual(r["reason"],"canonical dependency unavailable; review compatibility")

    def test_missing_local_master_does_not_erase_pace_link(self):
        def get(repo,path):
            if path.startswith("contents/"+PROMPT):return blob("Enmienda STEM-08 v1.2\npace.py")
            if path.startswith("contents/"+PACE):return blob("pace")
            raise AssertionError(path)
        r=policy_check(get,"AP",REPOS["AP"],A,A,{PACE:blob("pace")["sha"]})
        self.assertFalse(r["content_compatible"])
        self.assertEqual(r["links"][MASTER]["status"],"MISSING_LOCAL_REFERENCE")
        self.assertEqual(r["links"][PACE]["status"],"COMPATIBLE_CONTENT")

    def test_missing_canonical_identity_preserves_pinned_identity_only(self):
        prefix="https://github.com/c2melendez/Academia_Play/blob/"+B+"/"
        def get(repo,path):
            if path.startswith("contents/"+SCI_PROMPT):return blob("Enmienda STEM-08 v1.2\n"+prefix+MASTER+"\n"+prefix+PACE)
            if path.startswith("contents/"+MASTER):return blob("historical")
            if path.startswith("contents/"+PACE):return blob("pace")
            if path.startswith("compare/"):return {"merge_base_commit":{"sha":B}}
            raise AssertionError(path)
        r=policy_check(get,"LITE",REPOS["LITE"],A,A,{PACE:blob("pace")["sha"]})
        self.assertFalse(r["content_compatible"])
        self.assertEqual(r["links"][MASTER]["status"],"UNVERIFIED_CANONICAL_DEPENDENCY")
        self.assertIsNone(r["links"][MASTER]["same_content_as_main"])
        self.assertEqual(r["links"][MASTER]["blob"],blob("historical")["sha"])
        self.assertEqual(r["links"][PACE]["status"],"COMPATIBLE_CONTENT")

    def test_audit_isolates_missing_canonical_file_and_rejects_tree_mismatch(self):
        import implementation_audit as module
        for mode in ("missing","mismatch"):
            with self.subTest(mode=mode):
                def get(repo,path):
                    if not path:return {"full_name":repo,"default_branch":"main"}
                    if path.startswith("actions/runs?"):return {"total_count":0,"workflow_runs":[]}
                    raise AssertionError(path)
                tree={**REVIEWED_CANONICAL,SCI_PROMPT:A,PROMPT:A}
                def read(get,repo,sha,path):
                    if path==PAIR:
                        if mode=="missing":raise ValueError("not available")
                        return "",A
                    if path in REVIEWED_CANONICAL:return "",REVIEWED_CANONICAL[path]
                    raise ValueError("no pilot in fixture")
                with patch.object(module,"head",return_value=A), \
                     patch.object(module,"resolve_science",return_value="science"), \
                     patch.object(module,"tree_at",return_value=tree), \
                     patch.object(module,"read_text",side_effect=read), \
                     patch.object(module,"policy_check",return_value={"content_compatible":False}), \
                     patch.object(module,"observe_play",return_value={"status":"UNKNOWN"}):
                    result=module.audit(get=get)
                self.assertIn("CANONICAL_POLICY:"+PAIR,result["errors"])
                self.assertEqual(len(result["contract_reviews"]),6)
                for member,review in result["contract_reviews"].items():
                    self.assertEqual(review["unverified_dependencies"],[PAIR] if member in ("AP","PLAY","SIM") else [])
                    self.assertIn(PACE,review["unchanged_dependencies"])
                self.assertEqual(result["counts"]["IMPLEMENTADO"],0)


class ImmutableAuditReadTests(unittest.TestCase):
    def test_pinned_reads_deduplicated_and_mutation_isolated(self):
        from implementation_audit import AuditReads
        calls=[]
        def get(repo,path):
            calls.append((repo,path))
            if path.startswith("compare/"):return {"merge_base_commit":{"sha":A}}
            return blob("verified")
        reader=AuditReads(get)
        repo=REPOS["AP"]
        path="contents/"+MASTER+"?ref="+A
        first=reader(repo,path)
        first["content"]="corrupt caller mutation"
        self.assertEqual(reader(repo,path),blob("verified"))
        compare="compare/"+A+"..."+B
        reader(repo,compare)
        reader(repo,compare)
        self.assertEqual(len(calls),2)
        self.assertEqual(reader.metrics()["avoided_provider_requests"],2)
        self.assertEqual(reader.metrics()["hits_by_kind"],{"pinned_contents":1,"pinned_compare":1})
        self.assertIsNone(reader.metrics()["causal_saved_seconds"])

    def test_live_refs_and_run_metadata_are_never_cached(self):
        from implementation_audit import AuditReads
        calls=[]
        def get(repo,path):
            calls.append(path)
            return {"object":{"sha":A if len(calls)==1 else B}}
        reader=AuditReads(get)
        repo=REPOS["AP"]
        self.assertNotEqual(reader(repo,"git/ref/heads/main"),reader(repo,"git/ref/heads/main"))
        for path in ("", "actions/runs?head_sha="+A, "contents/file?ref=main", "compare/main..."+B):
            reader(repo,path)
            reader(repo,path)
        self.assertEqual(reader.metrics()["logical_requests"],10)
        self.assertEqual(reader.metrics()["provider_requests"],10)
        self.assertEqual(reader.metrics()["avoided_provider_requests"],0)

    def test_bad_payload_or_provider_exception_never_cached(self):
        from implementation_audit import AuditReads
        calls=[]
        def get(repo,path):
            calls.append(path)
            if len(calls)==1:raise OSError("temporary")
            if len(calls)==2:return dict(blob("wrong"),sha=A)
            return blob("valid")
        reader=AuditReads(get)
        with self.assertRaises(OSError):read_text(reader,REPOS["AP"],A,MASTER)
        with self.assertRaises(ValueError):read_text(reader,REPOS["AP"],A,MASTER)
        self.assertEqual(read_text(reader,REPOS["AP"],A,MASTER)[0],"valid")
        self.assertEqual(read_text(reader,REPOS["AP"],A,MASTER)[0],"valid")
        self.assertEqual(len(calls),3)
        self.assertEqual(reader.metrics()["avoided_provider_requests"],1)

    def test_transient_disconnect_recovers_exact_get_and_accounts_for_provider_calls(self):
        from http.client import RemoteDisconnected
        from implementation_audit import AuditReads
        calls=[]
        def get(repo,path):
            calls.append((repo,path))
            if len(calls)==1:raise RemoteDisconnected()
            return blob("verified")
        reader=AuditReads(get)
        repo=REPOS["SIM"]
        path="contents/"+MASTER+"?ref="+A
        self.assertEqual(read_text(reader,repo,A,MASTER)[0],"verified")
        self.assertEqual(read_text(reader,repo,A,MASTER)[0],"verified")
        self.assertEqual(calls,[(repo,path),(repo,path)])
        self.assertEqual(reader.metrics()["logical_requests"],2)
        self.assertEqual(reader.metrics()["provider_requests"],2)
        self.assertEqual(reader.metrics()["transient_read_retries"],1)
        self.assertEqual(reader.metrics()["avoided_provider_requests"],1)

    def test_persistent_disconnect_and_invalid_recovered_payload_are_not_cached(self):
        from http.client import RemoteDisconnected
        from implementation_audit import AuditReads
        repo=REPOS["SIM"]
        for invalid in (RemoteDisconnected(),dict(blob("wrong"),sha=A)):
            with self.subTest(invalid=type(invalid).__name__):
                calls=[]
                replies=iter((RemoteDisconnected(),invalid,blob("verified")))
                def get(*args):
                    calls.append(args)
                    result=next(replies)
                    if isinstance(result,Exception):raise result
                    return result
                reader=AuditReads(get)
                expected=RemoteDisconnected if isinstance(invalid,Exception) else ValueError
                with self.assertRaises(expected):read_text(reader,repo,A,MASTER)
                self.assertEqual(reader.cache,{})
                self.assertEqual(read_text(reader,repo,A,MASTER)[0],"verified")
                self.assertEqual(len(calls),3)
                self.assertEqual(reader.metrics()["transient_read_retries"],1)

    def test_http_statuses_never_replayed_and_mutable_ref_remains_live(self):
        from http.client import RemoteDisconnected
        from urllib.error import HTTPError
        from implementation_audit import AuditReads
        repo=REPOS["SIM"]
        for code in (401,403,404,429,503):
            with self.subTest(code=code):
                calls=[]
                def get(*args):
                    calls.append(args)
                    raise HTTPError("https://api.github.com",code,"error",{},None)
                reader=AuditReads(get)
                with self.assertRaises(HTTPError):reader(repo,"pulls/295")
                self.assertEqual(len(calls),1)
                self.assertEqual(reader.metrics()["transient_read_retries"],0)
        calls=[]
        def live_get(*args):
            calls.append(args)
            if len(calls)==1:raise RemoteDisconnected()
            return {"object":{"sha":A if len(calls)==2 else B}}
        reader=AuditReads(live_get)
        self.assertNotEqual(reader(repo,"git/ref/heads/main"),reader(repo,"git/ref/heads/main"))
        self.assertEqual(len(calls),3)
        self.assertEqual(reader.metrics()["avoided_provider_requests"],0)
        self.assertEqual(reader.metrics()["transient_read_retries"],1)

    def test_transient_retry_budget_limits_persistent_provider_cost(self):
        from http.client import RemoteDisconnected
        from implementation_audit import AuditReads
        calls=[]
        def get(*args):
            calls.append(args)
            if len(calls)%2:raise RemoteDisconnected()
            return {"object":{"sha":A}}
        reader=AuditReads(get)
        for _ in range(reader.MAX_TRANSIENT_READ_RETRIES):
            reader(REPOS["SIM"],"git/ref/heads/main")
        with self.assertRaises(RemoteDisconnected):
            reader(REPOS["SIM"],"git/ref/heads/main")
        self.assertEqual(len(calls),2*reader.MAX_TRANSIENT_READ_RETRIES+1)
        self.assertEqual(reader.metrics()["provider_requests"],len(calls))
        self.assertEqual(reader.metrics()["transient_read_retries"],reader.MAX_TRANSIENT_READ_RETRIES)
        self.assertEqual(reader.metrics()["avoided_provider_requests"],0)

    def test_cache_bound_to_repo_sha_and_single_audit(self):
        from implementation_audit import AuditReads
        calls=[]
        def get(repo,path):
            calls.append((repo,path))
            return blob(repo+path)
        reader=AuditReads(get)
        for repo,sha in ((REPOS["AP"],A),(REPOS["AP"],B),(REPOS["PLAY"],A)):
            read_text(reader,repo,sha,MASTER)
            read_text(reader,repo,sha,MASTER)
        self.assertEqual(len(calls),3)
        self.assertEqual(reader.metrics()["avoided_provider_requests"],3)
        read_text(AuditReads(get),REPOS["AP"],A,MASTER)
        self.assertEqual(len(calls),4)

    def test_invalid_compare_is_not_cached(self):
        from implementation_audit import AuditReads
        replies=iter([{"merge_base_commit":{"sha":"bad"}},{"merge_base_commit":{"sha":A}}])
        reader=AuditReads(lambda *args:next(replies))
        path="compare/"+A+"..."+B
        self.assertEqual(reader(REPOS["AP"],path)["merge_base_commit"]["sha"],"bad")
        self.assertEqual(reader(REPOS["AP"],path)["merge_base_commit"]["sha"],A)
        self.assertEqual(reader(REPOS["AP"],path)["merge_base_commit"]["sha"],A)
        self.assertEqual(reader.metrics()["provider_requests"],2)


class SciSuccessorCompatibilityTests(unittest.TestCase):
    def test_successor_is_scoped_to_science_not_adm_or_uni(self):
        from implementation_audit import SCI_SUCCESSOR_MASTER
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:SCI_SUCCESSOR_MASTER})
        for member in CONTRACT_PATHS:
            r=contract_review(lambda *args:self.fail("stale consumer must not fetch"),
                              member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertEqual(r["changed_dependencies"],[PAIR] if member in ("AP","PLAY","SIM") else [])
            self.assertEqual(r["status"],"REVIEW_REQUIRED")

    def test_successor_requires_exact_entry_and_native_authority(self):
        from implementation_audit import SCI_SUCCESSOR_MASTER, SCI_SUCCESSOR_REVIEWS
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:SCI_SUCCESSOR_MASTER})
        for member,receipt in SCI_SUCCESSOR_REVIEWS.items():
            for current,authority,reason in (
                (REVIEWED_ENTRIES[member],receipt["authority"],"SCI successor consumer entry not integrated or changed"),
                (receipt["entry"],{},"SCI successor native authority changed; review compatibility")):
                r=contract_review(lambda *args:self.fail("invalid receipt must stop before fetching"),
                                  member,A,B,authority,canonical,{"content_compatible":True,"entry_blob":current},{})
                self.assertEqual(r["status"],"REVIEW_REQUIRED")
                self.assertEqual(r["reason"],reason)

    def test_successor_never_accepts_unreviewed_future_master(self):
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:A})
        r=contract_review(lambda *args:self.fail("unreviewed master"),"LITE",A,B,{},canonical,{}, {})
        self.assertEqual(r["changed_dependencies"],[MASTER])
        self.assertEqual(r["status"],"REVIEW_REQUIRED")

    def test_successor_pin_and_authority_exactness(self):
        import implementation_audit as module
        from copy import deepcopy
        for member,receipt in module.SCI_SUCCESSOR_REVIEWS.items():
            canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER})
            refs={d:module.SCI_SUCCESSOR_REF if d==MASTER else REVIEWED_PIN_BASES[member][d] for d in (MASTER,PACE)}
            supplemental="684ad066b1288f117d11742fc958ad4ef7b715cd"
            text="\n".join("https://github.com/c2melendez/Academia_Play/blob/"+r+"/"+p for p,r in
                dict(refs,**{DIRECTIVE:supplemental,module.OVERLAP:supplemental}).items())
            policy={"entry":SCI_PROMPT,"entry_blob":receipt["entry"],"content_compatible":True,
                    "links":{d:{"revision":ref,"blob":canonical[d],"same_content_as_main":True,
                                "revision_ancestor_of_main":True} for d,ref in refs.items()}}
            tree={SCI_PROMPT:receipt["entry"],**receipt["authority"],
                  "qa/certification/continuity.json":A}
            with patch.object(module,"read_text",return_value=(text,receipt["entry"])), \
                 patch.object(module,"verify_supplementary_pin",return_value={"status":"fixture"}):
                r=contract_review(None,member,A,B,tree,canonical,policy,{})
                self.assertEqual(r["status"],"INTEROPERABILITY_VERIFIED")
                self.assertFalse(r["license"]["redistribution_authorized"])
                self.assertEqual(r["authority"],"STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS")
                for field,value in (("revision",A),("blob",A),("revision_ancestor_of_main",False)):
                    bad=deepcopy(policy)
                    bad["links"][MASTER][field]=value
                    self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
                badtree=dict(tree,**{"qa/certification/SYSTEM_V2.md":A})
                self.assertEqual(contract_review(None,member,A,B,badtree,canonical,policy,{})["status"],"REVIEW_REQUIRED")


class AdmUniSuccessorCompatibilityTests(unittest.TestCase):
    def test_exact_pair_required_only_for_consumers(self):
        import implementation_audit as module
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,PAIR:A})
        for member in CONTRACT_PATHS:
            r=contract_review(lambda *args:self.fail("missing pins"),member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertEqual(r["changed_dependencies"],[PAIR] if member in ("AP","PLAY","SIM") else [])
            self.assertEqual(r["status"],"REVIEW_REQUIRED")

    def test_exact_adm_entry_and_native_authority_required(self):
        import implementation_audit as module
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,PAIR:module.ADM_SUCCESSOR_PAIR})
        for member,receipt in module.ADM_UNI_SUCCESSOR_REVIEWS.items():
            r=contract_review(lambda *args:self.fail("invalid authority"),member,A,B,{},canonical,
                              {"content_compatible":True,"entry_blob":receipt["entry"]},{})
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
            self.assertEqual(r["reason"],"ADM/UNI successor native authority changed; review compatibility")
            r=contract_review(lambda *args:self.fail("invalid entry"),member,A,B,receipt["authority"],canonical,
                              {"content_compatible":True,"entry_blob":A},{})
            self.assertEqual(r["status"],"REVIEW_REQUIRED")

    def test_uni_exact_local_contract_and_independent_authority(self):
        import implementation_audit as module
        from copy import deepcopy
        member="UNI";receipt=module.ADM_UNI_SUCCESSOR_REVIEWS[member]
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,PAIR:A})
        tree={PROMPT:receipt["entry"],**receipt["authority"],"continuity.json":A,
              **{k:canonical[k] for k in CONTRACT_PATHS[member]}}
        policy={"entry":PROMPT,"entry_blob":receipt["entry"],"content_compatible":True,
                "links":{d:{"revision":A,"blob":canonical[d],"same_content_as_main":True,
                            "revision_ancestor_of_main":False} for d in (MASTER,PACE)}}
        def read(get,repo,sha,path):return ("reviewed",tree[path])
        with patch.object(module,"read_text",side_effect=read):
            r=contract_review(None,member,A,B,tree,canonical,policy,{})
            self.assertEqual(r["status"],"INTEROPERABILITY_VERIFIED")
            self.assertFalse(r["license"]["redistribution_authorized"])
            bad=deepcopy(tree);bad[MASTER]=A
            self.assertEqual(contract_review(None,member,A,B,bad,canonical,policy,{})["status"],"REVIEW_REQUIRED")

    def test_adm_mandatory_pin_must_be_integrated_exact_review(self):
        import implementation_audit as module
        from copy import deepcopy
        member="PLAY";receipt=module.ADM_UNI_SUCCESSOR_REVIEWS[member]
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,PAIR:module.ADM_SUCCESSOR_PAIR})
        tree={PROMPT:receipt["entry"],**receipt["authority"],"qa/certification/rdg/continuity-v80.json":A}
        policy={"entry":PROMPT,"entry_blob":receipt["entry"],"content_compatible":True,
                "links":{d:{"revision":module.ADM_UNI_SUCCESSOR_REF,"blob":canonical[d],"same_content_as_main":True,
                            "revision_ancestor_of_main":True} for d in (MASTER,PACE,PAIR)}}
        text="https://github.com/c2melendez/Academia_Play/blob/"+B+"/"+DIRECTIVE
        with patch.object(module,"read_text",return_value=(text,receipt["entry"])), \
             patch.object(module,"verify_supplementary_pin",return_value={"status":"fixture"}):
            self.assertEqual(contract_review(None,member,A,B,tree,canonical,policy,{})["status"],"INTEROPERABILITY_VERIFIED")
            for field,value in (("revision",A),("blob",A),("revision_ancestor_of_main",False)):
                bad=deepcopy(policy);bad["links"][PAIR][field]=value
                self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")


class PaceSuccessorCompatibilityTests(unittest.TestCase):
    def test_reviewed_current_pace_is_not_unreviewed_global_drift(self):
        import implementation_audit as module
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,
                       PAIR:module.ADM_SUCCESSOR_PAIR,PACE:module.PACE_SUCCESSOR_BLOB})
        for member in CONTRACT_PATHS:
            result=contract_review(lambda *args:self.fail("stale pins must stop"),
                                   member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertNotIn(PACE,result["changed_dependencies"])
            self.assertEqual(result["pace_successor"]["predecessor_blob"],REVIEWED_CANONICAL[PACE])
            self.assertEqual(result["status"],"REVIEW_REQUIRED")
        canonical[PACE]=A
        result=contract_review(None,"LITE",A,B,{},canonical,{}, {})
        self.assertIn(PACE,result["changed_dependencies"])
        self.assertNotIn("pace_successor",result)

    def test_current_uni_pace_and_native_authority_still_required(self):
        import implementation_audit as module
        member="UNI";receipt=module.ADM_UNI_SUCCESSOR_REVIEWS[member]
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,
                       PAIR:module.ADM_SUCCESSOR_PAIR,PACE:module.PACE_SUCCESSOR_BLOB})
        tree={PROMPT:receipt["entry"],**receipt["authority"],"continuity.json":A,
              **{k:canonical[k] for k in CONTRACT_PATHS[member]}}
        policy={"entry":PROMPT,"entry_blob":receipt["entry"],"content_compatible":True,
                "links":{d:{"revision":A,"blob":canonical[d],"same_content_as_main":True,
                            "revision_ancestor_of_main":False} for d in (MASTER,PACE)}}
        with patch.object(module,"read_text",side_effect=lambda get,repo,sha,path:("reviewed",tree[path])):
            self.assertEqual(contract_review(None,member,A,B,tree,canonical,policy,{})["status"],
                             "INTEROPERABILITY_VERIFIED")
            tree[PACE]=REVIEWED_CANONICAL[PACE]
            self.assertEqual(contract_review(None,member,A,B,tree,canonical,policy,{})["status"],
                             "REVIEW_REQUIRED")

    def test_only_exact_integrated_pace_pin_refresh_preserves_entry(self):
        import implementation_audit as module
        from copy import deepcopy
        member="LITE"
        prefix="https://github.com/c2melendez/Academia_Play/blob/"
        old=prefix+REVIEWED_PIN_BASES[member][PACE]+"/"+PACE+"\\nPreserve S19 and S25"
        new=old.replace(REVIEWED_PIN_BASES[member][PACE],module.PACE_SUCCESSOR_REF)
        expected=blob(old)["sha"]
        policy={"links":{PACE:{"revision":module.PACE_SUCCESSOR_REF,
                 "blob":module.PACE_SUCCESSOR_BLOB,"same_content_as_main":True,
                 "revision_ancestor_of_main":True}}}
        self.assertTrue(module.pace_refreshed_entry(member,new,expected,policy))
        self.assertFalse(module.pace_refreshed_entry(member,new.replace("Preserve","Skip"),expected,policy))
        self.assertFalse(module.pace_refreshed_entry(member,new+"\n"+new,expected,policy))
        for key,value in (("revision",A),("blob",A),("same_content_as_main",False),
                          ("revision_ancestor_of_main",False)):
            bad=deepcopy(policy);bad["links"][PACE][key]=value
            self.assertFalse(module.pace_refreshed_entry(member,new,expected,bad))


class AdmV18CompatibilityTests(unittest.TestCase):
    def test_adm_v18_pair_is_scoped_and_unknown_future_pair_remains_review(self):
        import implementation_audit as module
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,
                       PAIR:module.ADM_V18_PAIR,PACE:module.PACE_SUCCESSOR_BLOB})
        for member in CONTRACT_PATHS:
            r=contract_review(None,member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertEqual(r["changed_dependencies"],[])
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
            self.assertEqual(r.get("review_profile")=="ADM_V18_EXACT_SUCCESSOR",
                             member in ("AP","PLAY","SIM"))
        canonical[PAIR]=A
        for member in CONTRACT_PATHS:
            r=contract_review(None,member,A,B,{},canonical,{}, {})
            self.assertEqual(r["changed_dependencies"],[PAIR] if member in ("AP","PLAY","SIM") else [])

    def test_adm_v18_requires_exact_candidate_and_current_integrated_pins(self):
        import implementation_audit as module
        from copy import deepcopy
        for member,entry in module.ADM_V18_ENTRIES.items():
            receipt=module.ADM_UNI_SUCCESSOR_REVIEWS[member]
            canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,
                           PAIR:module.ADM_V18_PAIR,PACE:module.PACE_SUCCESSOR_BLOB})
            refs={MASTER:module.ADM_UNI_SUCCESSOR_REF,PAIR:module.ADM_V18_REF,PACE:module.PACE_SUCCESSOR_REF}
            policy={"entry":PROMPT,"entry_blob":entry,"content_compatible":True,
                    "links":{d:{"revision":ref,"blob":canonical[d],"same_content_as_main":True,
                                "revision_ancestor_of_main":True} for d,ref in refs.items()}}
            tree={PROMPT:entry,**receipt["authority"],**{p:A for p in LOCAL_AUTHORITY[member] if p not in receipt["authority"]}}
            text="\\n".join("https://github.com/c2melendez/Academia_Play/blob/"+B+"/"+d for d in module.EXTRA_LINKS[member])
            if member=="SIM":
                text+="\\nhttps://github.com/c2melendez/desafio-gramatical/blob/"+module.PLAY_RUBRIC_REF+"/"+PROMPT
            def read(get,repo,sha,path):
                return ("rubric",module.PLAY_RUBRIC_BLOB) if repo==REPOS["PLAY"] and sha==module.PLAY_RUBRIC_REF else (text,entry)
            with patch.object(module,"read_text",side_effect=read),patch.object(module,"verify_supplementary_pin",return_value={"scope":"fixture"}):
                r=contract_review(None,member,A,B,tree,canonical,policy,{})
                self.assertEqual(r["status"],"INTEROPERABILITY_VERIFIED")
                self.assertEqual(r["authority"],"STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS")
                for dest in (MASTER,PAIR,PACE):
                    for key,value in (("revision",A),("blob",A),("revision_ancestor_of_main",False)):
                        bad=deepcopy(policy);bad["links"][dest][key]=value
                        self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
                bad=deepcopy(policy);bad["entry_blob"]=receipt["entry"]
                self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
                authority=next(iter(receipt["authority"]))
                self.assertEqual(contract_review(None,member,A,B,dict(tree,**{authority:A}),canonical,policy,{})["status"],"REVIEW_REQUIRED")


class AdmPlayPagesCompatibilityTests(unittest.TestCase):
    def test_operational_pages_scope_requires_exact_dependencies_authority_and_pins(self):
        import implementation_audit as m
        from copy import deepcopy
        member="PLAY"
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:m.ADM_PAGES_MASTER,PAIR:m.ADM_PAGES_PAIR,
                       PACE:m.ADM_PAGES_PACE})
        entry=m.ADM_PAGES_PLAY_ENTRY
        tree={PROMPT:entry,**m.ADM_PAGES_PLAY_AUTHORITY,
              "qa/certification/rdg/continuity-v80.json":A}
        policy={"entry":PROMPT,"entry_blob":entry,"content_compatible":True,
                "links":{d:{"revision":m.ADM_PAGES_REF,"blob":canonical[d],
                            "same_content_as_main":True,"revision_ancestor_of_main":True}
                         for d in (MASTER,PAIR,PACE)}}
        text="https://github.com/c2melendez/Academia_Play/blob/"+B+"/"+DIRECTIVE
        with patch.object(m,"read_text",return_value=(text,entry)),patch.object(m,"verify_supplementary_pin",return_value={"scope":"fixture"}):
            def review(tree=tree,canonical=canonical,policy=policy,meta={}):
                return contract_review(None,member,A,B,tree,canonical,policy,meta)
            r=review()
            self.assertEqual(r["status"],"INTEROPERABILITY_VERIFIED")
            self.assertEqual(r["review_profile"],"ADM_PLAY_PAGES_OPERATIVE_EXACT")
            self.assertFalse(r["migration_v21_activated"])
            self.assertFalse(r["license"]["redistribution_authorized"])
            self.assertEqual(r["authority"],"STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS")
            rdg="qa/certification/rdg/README.md"
            reviewed=review(tree=tree|{rdg:m.ADM_PAGES_PLAY_RDG_SUCCESSOR})
            self.assertEqual(reviewed["status"],"INTEROPERABILITY_VERIFIED")
            self.assertEqual(reviewed["reviewed_authority_blobs"][rdg],m.ADM_PAGES_PLAY_RDG_SUCCESSOR)
            self.assertEqual(review(tree=tree|{rdg:m.ADM_PAGES_PLAY_RDG_SUCCESSOR,PROMPT:A})["status"],"REVIEW_REQUIRED")
            self.assertEqual(review(tree=tree|{rdg:"c"*40})["status"],"REVIEW_REQUIRED")
            # OVERLAP is outside this member's contractual scope.
            self.assertEqual(review(canonical=canonical|{m.OVERLAP:A})["status"],"INTEROPERABILITY_VERIFIED")
            for dest in CONTRACT_PATHS[member]:
                bad=canonical|{dest:A}
                self.assertEqual(review(canonical=bad)["status"],"REVIEW_REQUIRED")
            for dest in (MASTER,PAIR,PACE):
                for field,value in (("revision",A),("blob",A),("same_content_as_main",False),
                                    ("revision_ancestor_of_main",False)):
                    bad=deepcopy(policy);bad["links"][dest][field]=value
                    self.assertEqual(review(policy=bad)["status"],"REVIEW_REQUIRED")
            for path in (PROMPT,*m.ADM_PAGES_PLAY_AUTHORITY):
                self.assertEqual(review(tree=tree|{path:A})["status"],"REVIEW_REQUIRED")
            self.assertEqual(review(meta={"license":{"spdx_id":"MIT"}})["status"],"REVIEW_REQUIRED")
            self.assertEqual(review(policy=policy|{"content_compatible":False})["status"],"REVIEW_REQUIRED")
            # Neither a candidate SIM entry nor another member inherits Play's review.
            for other in ("SIM","UNI","LITE","PLUS","AP"):
                r=contract_review(None,other,A,B,{},canonical,{}, {})
                self.assertNotEqual(r.get("review_profile"),"ADM_PLAY_PAGES_OPERATIVE_EXACT")
                self.assertEqual(r["status"],"REVIEW_REQUIRED")


class AdmSimPagesCompatibilityTests(unittest.TestCase):
    def test_guarded_paa_requires_native_and_candidate_identities(self):
        import implementation_audit as m
        from copy import deepcopy
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:m.ADM_PAGES_MASTER,PAIR:m.ADM_PAGES_PAIR,PACE:m.ADM_PAGES_PACE})
        canonical.update({p:b for p,(_,b) in m.ADM_SIM_CANDIDATE_DEPS.items()})
        tree={PROMPT:m.ADM_PAGES_SIM_ENTRY,**m.ADM_PAGES_SIM_AUTHORITY,
              "qa/certification/verified-checks.json":A}
        policy={"entry":PROMPT,"entry_blob":m.ADM_PAGES_SIM_ENTRY,"content_compatible":True,
                "links":{p:{"revision":m.ADM_PAGES_REF,"blob":canonical[p],
                            "same_content_as_main":True,"revision_ancestor_of_main":True}
                         for p in (MASTER,PAIR,PACE)}}
        entry="Hasta la activación expresa por ámbito, aplica el https://github.com/c2melendez/academia-paa-phuma/blob/"+m.ADM_SIM_LEGACY_REF+"/"+PROMPT
        entry+="\nEsta rama prepara la sustitución, no activa mandatos.\nEsta corrección documental no activa el candidato ADM v2.1."
        for dest,(ref,_) in m.ADM_SIM_CANDIDATE_DEPS.items():
            entry+="\nhttps://github.com/c2melendez/Academia_Play/blob/"+ref+"/"+dest
        for dest in m.EXTRA_LINKS["SIM"]:
            entry+="\nhttps://github.com/c2melendez/Academia_Play/blob/"+B+"/"+dest
        legacy="Enmienda STEM-08 v1.2\nADM v1.11\nhttps://github.com/c2melendez/desafio-gramatical/blob/"+m.PLAY_RUBRIC_REF+"/"+PROMPT
        def get(repo,path):
            if path.startswith("compare/"):
                return {"merge_base_commit":{"sha":path.removeprefix("compare/").split("...")[0]}}
            raise AssertionError(path)
        def read(_,repo,sha,path):
            if repo==REPOS["SIM"]:
                return (legacy,m.ADM_SIM_LEGACY_BLOB) if sha==m.ADM_SIM_LEGACY_REF else (entry,m.ADM_PAGES_SIM_ENTRY)
            if repo==REPOS["PLAY"]:
                return "frozen rubric",m.PLAY_RUBRIC_BLOB
            return "contract",canonical[path]
        with patch.object(m,"read_text",side_effect=read),patch.object(m,"verify_supplementary_pin",return_value={"scope":"fixture"}):
            def review(tree=tree,canonical=canonical,policy=policy,meta={},getter=get):
                return contract_review(getter,"SIM",A,B,tree,canonical,policy,meta)
            r=review()
            self.assertEqual(r["status"],"INTEROPERABILITY_VERIFIED",r)
            self.assertEqual(r["review_profile"],"ADM_SIM_PAGES_OPERATIVE_EXACT")
            self.assertFalse(r["migration_v21_activated"])
            self.assertFalse(r["license"]["redistribution_authorized"])
            self.assertEqual(r["authority"],"STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS")
            for dest in (*CONTRACT_PATHS["SIM"],*m.ADM_SIM_CANDIDATE_DEPS):
                self.assertEqual(review(canonical=canonical|{dest:A})["status"],"REVIEW_REQUIRED")
            for p in (PROMPT,*m.ADM_PAGES_SIM_AUTHORITY):
                self.assertEqual(review(tree=tree|{p:A})["status"],"REVIEW_REQUIRED")
            for dest in (MASTER,PAIR,PACE):
                for field,value in (("revision",A),("blob",A),("revision_ancestor_of_main",False)):
                    bad=deepcopy(policy);bad["links"][dest][field]=value
                    self.assertEqual(review(policy=bad)["status"],"REVIEW_REQUIRED")
            self.assertEqual(review(meta={"license":{"spdx_id":"MIT"}})["status"],"REVIEW_REQUIRED")
            self.assertEqual(review(getter=lambda *args:{"merge_base_commit":{"sha":A}})["status"],"REVIEW_REQUIRED")
            legacy=legacy.replace("ADM v1.11","unknown")
            self.assertEqual(review()["status"],"REVIEW_REQUIRED")



class AdmV22OwnerCutTests(unittest.TestCase):
    def test_exact_squash_witness_and_scoped_operative_predecessor(self):
        import implementation_audit as m
        from copy import deepcopy
        canonical=dict(m.REVIEWED_CANONICAL,**{m.MASTER:m.ADM_V22_MASTER,m.PAIR:m.ADM_PAGES_PAIR,m.PACE:m.ADM_PAGES_PACE})
        canonical.update(m.ADM_V22_DEPS)
        self.assertTrue(m.scoped_master_predecessor("PLAY",canonical,m.ADM_PAGES_MASTER))
        self.assertTrue(m.scoped_master_predecessor("SIM",canonical,m.ADM_PAGES_MASTER))
        for member in ("LITE","PLUS","UNI","AP"):
            self.assertFalse(m.scoped_master_predecessor(member,canonical,m.ADM_PAGES_MASTER))
        for member in ("PLAY","SIM"):
            with self.subTest(member=member):
                local=m.ADM_V22_LOCAL[member]
                tree={**{p:A for p in m.LOCAL_AUTHORITY[member]},**local}
                policy={"entry":m.PROMPT,"entry_blob":local[m.PROMPT],"content_compatible":True,
                        "links":{p:{"revision":m.ADM_PAGES_REF,
                                    "blob":m.ADM_PAGES_MASTER if p==m.MASTER else canonical[p],
                                    "same_content_as_main":p!=m.MASTER,
                                    "revision_ancestor_of_main":True,
                                    "status":"SCOPED_COMPATIBLE_PREDECESSOR" if p==m.MASTER else "COMPATIBLE_CONTENT"}
                                 for p in (m.MASTER,m.PAIR,m.PACE)}}
                deps={p:b for p,b in m.ADM_V22_DEPS.items() if member=="SIM" or p!=m.ADM_V22_UNI}
                urls=[]
                for p in deps:
                    n=2 if member=="SIM" and p not in (m.ADM_V22_CUT,m.ADM_V22_UNI) else 1
                    urls.extend(["https://github.com/c2melendez/Academia_Play/blob/"+m.ADM_V22_PIN+"/"+p]*n)
                urls.extend("https://github.com/c2melendez/Academia_Play/blob/"+B+"/"+p for p in m.EXTRA_LINKS[member])
                entry="\n".join(urls)
                if member=="SIM":
                    entry+="\nHasta la activación expresa por ámbito, aplica el https://github.com/c2melendez/academia-paa-phuma/blob/"+m.ADM_SIM_LEGACY_REF+"/"+m.PROMPT
                    entry+="\nEsta rama prepara la sustitución, no activa mandatos.\nEsta corrección documental no activa el candidato ADM v2.2."
                legacy="Enmienda STEM-08 v1.2\nADM v1.11\nhttps://github.com/c2melendez/desafio-gramatical/blob/"+m.PLAY_RUBRIC_REF+"/"+m.PROMPT
                pr={"number":295,"merged":True,"head":{"sha":m.ADM_V22_PIN},
                    "base":{"ref":"main"},"merge_commit_sha":m.ADM_V22_INTEGRATED}
                def get(repo,path):
                    if path=="pulls/295":return pr
                    if path.startswith("compare/"):
                        return {"merge_base_commit":{"sha":path[8:].split("...")[0]}}
                    raise AssertionError(path)
                def read(_,repo,sha,path):
                    if repo==m.REPOS["SIM"] and sha==m.ADM_SIM_LEGACY_REF:
                        return legacy,m.ADM_SIM_LEGACY_BLOB
                    if repo==m.REPOS["PLAY"] and sha==m.PLAY_RUBRIC_REF:
                        return "frozen rubric",m.PLAY_RUBRIC_BLOB
                    if repo==m.REPOS[member]:return entry,local[m.PROMPT]
                    return "exact policy",canonical[path]
                with patch.object(m,"read_text",side_effect=read),patch.object(m,"verify_supplementary_pin",return_value={"scope":"fixture"}):
                    def review(tree=tree,canonical=canonical,policy=policy,meta={},getter=get):
                        return m.contract_review(getter,member,A,B,tree,canonical,policy,meta)
                    r=review()
                    self.assertEqual(r["status"],"INTEROPERABILITY_VERIFIED",r)
                    self.assertFalse(r["migration_v22_activated"])
                    self.assertFalse(r["license"]["redistribution_authorized"])
                    self.assertEqual(r["scope_compatible_dependencies"],[m.MASTER])
                    for p in local:
                        self.assertEqual(review(tree=tree|{p:A})["status"],"REVIEW_REQUIRED")
                    for p in (*deps,*m.CONTRACT_PATHS[member]):
                        self.assertEqual(review(canonical=canonical|{p:A})["status"],"REVIEW_REQUIRED")
                    for field,value in (("status","STALE_OR_DIFFERENT_CONTENT"),("revision_ancestor_of_main",False),
                                        ("same_content_as_main",True),("blob",A)):
                        bad=deepcopy(policy);bad["links"][m.MASTER][field]=value
                        self.assertEqual(review(policy=bad)["status"],"REVIEW_REQUIRED")
                    self.assertEqual(review(meta={"license":{"spdx_id":"MIT"}})["status"],"REVIEW_REQUIRED")
                    self.assertEqual(review(getter=lambda repo,path: pr|{"merged":False} if path=="pulls/295" else get(repo,path))["status"],"REVIEW_REQUIRED")
                    self.assertEqual(review(getter=lambda repo,path: {"merge_base_commit":{"sha":A}} if path.startswith("compare/"+m.ADM_V22_INTEGRATED) else get(repo,path))["status"],"REVIEW_REQUIRED")
                    saved=entry
                    entry=entry.replace(m.ADM_V22_PIN,"main",1)
                    self.assertEqual(review()["status"],"REVIEW_REQUIRED")
                    entry=saved
                    def bad_witness(g,repo,sha,path):
                        if repo==m.REPOS["AP"] and sha==m.ADM_V22_INTEGRATED and path==m.ADM_V22_CUT:
                            return "wrong integrated content",A
                        return read(g,repo,sha,path)
                    with patch.object(m,"read_text",side_effect=bad_witness):
                        self.assertEqual(review()["status"],"REVIEW_REQUIRED")
                    # Same controls for the ADM-only successor, preserving the original witnesses.
                    local=m.ADM92_LOCAL[member]
                    tree.update(local)
                    policy["entry_blob"]=local[m.PROMPT]
                    entry=saved.replace(m.ADM_V22_PIN+"/"+m.ADM92_PATH,m.ADM92_PIN+"/"+m.ADM92_PATH)
                    if member=="SIM":
                        entry=entry.split("Hasta la activación")[0]+(
                            "ADM v2.2 y STEM v2.2 son definitivas y vigentes. "
                            "https://github.com/c2melendez/academia-paa-phuma/blob/"+m.ADM_SIM_LEGACY_REF+"/"+m.PROMPT+
                            " conserva los mecanismos y contratos locales aplicables durante la migración técnica. "
                            "La vigencia normativa por sí sola no concede aceptación ni cambia condiciones de publicación.")
                    current=canonical|{m.ADM92_PATH:m.ADM92_BLOB}
                    def successor_read(g,repo,sha,path):
                        if path==m.ADM92_PATH and sha==m.ADM92_PRIOR[0]:
                            return "previous ADM 9.2",m.ADM92_PRIOR[1]
                        if path==m.ADM92_PATH and sha in (m.ADM92_PIN,B):
                            return "successor",m.ADM92_BLOB
                        return read(g,repo,sha,path)
                    with patch.object(m,"read_text",side_effect=successor_read):
                        self.assertEqual(review(canonical=current)["review_profile"],"ADM_"+member+"_V22_92_EXACT")
                        self.assertEqual(review()["status"],"REVIEW_REQUIRED")
                        for path in local:
                            self.assertEqual(review(tree=tree|{path:A},canonical=current)["status"],"REVIEW_REQUIRED")
                        with patch.object(m,"ADM92_PRIOR",(m.ADM92_PRIOR[0],A)), patch.object(m,"read_text",side_effect=lambda g,r,s,p: ("bad",B) if s==m.ADM92_PRIOR[0] else successor_read(g,r,s,p)):
                            self.assertEqual(review(canonical=current)["status"],"REVIEW_REQUIRED")
                        entry=entry.replace(m.ADM92_PIN,m.ADM_V22_PIN,1)
                        self.assertEqual(review(canonical=current)["status"],"REVIEW_REQUIRED")


class AdmV19CompatibilityTests(unittest.TestCase):
    def test_exact_adm_only_master_preserves_independent_scope(self):
        import implementation_audit as m
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:m.ADM_V19_MASTER,PAIR:m.ADM_V19_PAIR,PACE:m.PACE_SUCCESSOR_BLOB})
        for member in CONTRACT_PATHS:
            r=contract_review(None,member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertEqual(r["changed_dependencies"],[])
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
            self.assertEqual(m.adm_v19_unaffected_master(member,canonical,m.SCI_SUCCESSOR_MASTER),
                             member in ("LITE","PLUS","UNI"))
            self.assertFalse(m.adm_v19_unaffected_master(member,canonical,A))
        canonical[MASTER]=A
        for member in CONTRACT_PATHS:
            self.assertIn(MASTER,contract_review(None,member,A,B,{},canonical,{}, {})["changed_dependencies"])
            self.assertFalse(m.adm_v19_unaffected_master(member,canonical,m.SCI_SUCCESSOR_MASTER))

    def test_exact_adm_entries_require_new_pins_and_native_authority(self):
        import implementation_audit as m
        from copy import deepcopy
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:m.ADM_V19_MASTER,PAIR:m.ADM_V19_PAIR,PACE:m.PACE_SUCCESSOR_BLOB})
        for member,entry in m.ADM_V19_ENTRIES.items():
            authority=dict(m.ADM_UNI_SUCCESSOR_REVIEWS[member]["authority"])
            if member=="PLAY":authority["qa/certification/rdg/README.md"]=m.ADM_V19_PLAY_RDG
            refs={MASTER:m.ADM_V19_REF,PAIR:m.ADM_V19_REF,PACE:m.PACE_SUCCESSOR_REF}
            policy={"entry":PROMPT,"entry_blob":entry,"content_compatible":True,
                    "links":{d:{"revision":ref,"blob":canonical[d],"same_content_as_main":True,
                                "revision_ancestor_of_main":True} for d,ref in refs.items()}}
            tree={PROMPT:entry,**authority,**{p:A for p in LOCAL_AUTHORITY[member] if p not in authority}}
            txt="\\n".join("https://github.com/c2melendez/Academia_Play/blob/"+B+"/"+d for d in m.EXTRA_LINKS[member])
            if member=="SIM":txt+="\\nhttps://github.com/c2melendez/desafio-gramatical/blob/"+m.PLAY_RUBRIC_REF+"/"+PROMPT
            def read(get,repo,sha,path):
                return ("rubric",m.PLAY_RUBRIC_BLOB) if repo==REPOS["PLAY"] and sha==m.PLAY_RUBRIC_REF else (txt,entry)
            with patch.object(m,"read_text",side_effect=read),patch.object(m,"verify_supplementary_pin",return_value={"scope":"fixture"}):
                self.assertEqual(contract_review(None,member,A,B,tree,canonical,policy,{})["status"],"INTEROPERABILITY_VERIFIED")
                for dest in refs:
                    for k,v in (("revision",A),("blob",A),("revision_ancestor_of_main",False)):
                        bad=deepcopy(policy);bad["links"][dest][k]=v
                        self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
                bad=deepcopy(policy);bad["entry_blob"]=m.ADM_V18_ENTRIES[member]
                self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
                for p in authority:
                    self.assertEqual(contract_review(None,member,A,B,dict(tree,**{p:A}),canonical,policy,{})["status"],"REVIEW_REQUIRED")

    def test_policy_marks_predecessor_without_claiming_equal_bytes(self):
        import implementation_audit as m
        canonical={MASTER:m.ADM_V19_MASTER,PACE:m.PACE_SUCCESSOR_BLOB}
        for member in ("LITE","PLUS","UNI"):
            url="https://github.com/c2melendez/Academia_Play/blob/"+m.SCI_SUCCESSOR_REF+"/"
            txt="Enmienda STEM-08 v1.2\\n"+url+MASTER+"\n"+url+PACE
            def read(get,repo,sha,path):
                if path in (PROMPT,m.SCI_PROMPT):return txt,A
                return ("",m.SCI_SUCCESSOR_MASTER if path==MASTER else m.PACE_SUCCESSOR_BLOB)
            with patch.object(m,"read_text",side_effect=read):
                r=policy_check(lambda *args:{"merge_base_commit":{"sha":m.SCI_SUCCESSOR_REF}},member,REPOS["AP"],A,B,canonical)
                self.assertTrue(r["content_compatible"])
                self.assertFalse(r["links"][MASTER]["same_content_as_main"])
                self.assertEqual(r["links"][MASTER]["status"],"SCOPED_COMPATIBLE_PREDECESSOR")

    def test_sci_v13_exact_delta_preserves_independent_scope_only(self):
        import implementation_audit as m
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:m.SCI_V13_MASTER,PAIR:m.ADM_V19_PAIR,PACE:m.PACE_SUCCESSOR_BLOB})
        for member in CONTRACT_PATHS:
            independent=member in ("PLAY","SIM","UNI")
            r=contract_review(None,member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertEqual(MASTER in r["changed_dependencies"],member in ("LITE","PLUS"))
            self.assertEqual(MASTER in r["scope_compatible_dependencies"],independent)
            self.assertEqual(MASTER in r["unchanged_dependencies"],member=="AP")
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
            self.assertEqual(m.scoped_master_predecessor(member,canonical,m.ADM_V19_MASTER),member in ("PLAY","SIM","UNI"))
            self.assertEqual(m.scoped_master_predecessor(member,canonical,m.SCI_SUCCESSOR_MASTER),member=="UNI")
        canonical[MASTER]=A
        for member in CONTRACT_PATHS:
            self.assertIn(MASTER,contract_review(None,member,A,B,{},canonical,{}, {})["changed_dependencies"])
            self.assertFalse(m.scoped_master_predecessor(member,canonical,m.ADM_V19_MASTER))

    def test_sci_v13_adm_compatibility_requires_exact_old_receipt_and_authority(self):
        import implementation_audit as m
        from copy import deepcopy
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:m.SCI_V13_MASTER,PAIR:m.ADM_V19_PAIR,PACE:m.PACE_SUCCESSOR_BLOB})
        for member,entry in m.ADM_V19_ENTRIES.items():
            authority=dict(m.ADM_UNI_SUCCESSOR_REVIEWS[member]["authority"])
            if member=="PLAY":authority["qa/certification/rdg/README.md"]=m.ADM_V19_PLAY_RDG
            refs={MASTER:m.ADM_V19_REF,PAIR:m.ADM_V19_REF,PACE:m.PACE_SUCCESSOR_REF}
            policy={"entry":PROMPT,"entry_blob":entry,"content_compatible":True,
                    "links":{d:{"revision":ref,"blob":canonical[d],"same_content_as_main":True,
                                "revision_ancestor_of_main":True} for d,ref in refs.items()}}
            policy["links"][MASTER].update(blob=m.ADM_V19_MASTER,same_content_as_main=False,status="SCOPED_COMPATIBLE_PREDECESSOR")
            tree={PROMPT:entry,**authority,**{p:A for p in LOCAL_AUTHORITY[member] if p not in authority}}
            txt="\n".join("https://github.com/c2melendez/Academia_Play/blob/"+B+"/"+d for d in m.EXTRA_LINKS[member])
            if member=="SIM":txt+="\nhttps://github.com/c2melendez/desafio-gramatical/blob/"+m.PLAY_RUBRIC_REF+"/"+PROMPT
            def read(get,repo,sha,path):
                return ("rubric",m.PLAY_RUBRIC_BLOB) if repo==REPOS["PLAY"] and sha==m.PLAY_RUBRIC_REF else (txt,entry)
            with patch.object(m,"read_text",side_effect=read),patch.object(m,"verify_supplementary_pin",return_value={"scope":"fixture"}):
                self.assertEqual(contract_review(None,member,A,B,tree,canonical,policy,{})["status"],"INTEROPERABILITY_VERIFIED")
                for k,v in (("revision",A),("blob",A),("revision_ancestor_of_main",False),("status","UNVERIFIED")):
                    bad=deepcopy(policy);bad["links"][MASTER][k]=v
                    self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
                for path in authority:
                    self.assertEqual(contract_review(None,member,A,B,dict(tree,**{path:A}),canonical,policy,{})["status"],"REVIEW_REQUIRED")


class AdmPilotPublicationTests(unittest.TestCase):
    def capture(self):
        from implementation_audit import RENDER_SERVICES
        return {"schema":1,"source":"DIRECT_RENDER_CONNECTOR_OBSERVATION","scope":"HISTORICAL_PUBLICATION_ONLY",
                "observations":[{"member":"PLAY","repository":REPOS["PLAY"],"branch":"main","service":RENDER_SERVICES["PLAY"],
                    "deploy":"dep-abc","checkout":A,"status":"live","finished_at":"2026-12-03T09:00:00Z",
                    "provider_updated_at":"2026-12-03T09:01:00Z"}]}
    def test_matching_snapshot_is_not_fresh_provider_or_closure(self):
        from implementation_audit import publication_match,adm_pilot_scope
        native={"status":"NATIVE_PILOT_EXECUTION_VERIFIED","checkout":A,"run_id":1,
                "individual_evidence":{"status":"INDIVIDUAL_RECEIPTS_VERIFIED"}}
        p=publication_match(self.capture(),"PLAY",A,native)
        self.assertEqual(p["status"],"RECORDED_LIVE_AND_NATIVE_CI_SHA_MATCH")
        self.assertFalse(p["current_live_verified"])
        self.assertFalse(p["closure_authorized"])
        s=adm_pilot_scope("PLAY",native,{"status":"INTEROPERABILITY_VERIFIED"},p,[])
        self.assertEqual(s["status"],"QA_SCOPE_EVIDENCE_RECONCILED")
        self.assertFalse(s["closure_authorized"])
        self.assertEqual(adm_pilot_scope("SIM",native,{"status":"INTEROPERABILITY_VERIFIED"},p,[])["status"],"REVIEW_REQUIRED")
    def test_snapshot_rejects_mismatches_and_cannot_replace_ci(self):
        from implementation_audit import publication_match
        native={"status":"NATIVE_PILOT_EXECUTION_VERIFIED","checkout":A,"run_id":1}
        self.assertEqual(publication_match(self.capture(),"PLAY",B,native)["status"],"HISTORICAL_DIFFERENT_CHECKOUT")
        self.assertEqual(publication_match(self.capture(),"PLAY",A,{})["status"],"NATIVE_CI_NOT_VERIFIED")
        for key,value in (("service","srv-other"),("repository",REPOS["SIM"]),("branch","other"),("deploy","bad"),("finished_at","2027-01-01T00:00:00Z")):
            data=self.capture();data["observations"][0][key]=value
            self.assertEqual(publication_match(data,"PLAY",A,native)["status"],"UNKNOWN")
        data=self.capture();data["observations"]*=2
        self.assertEqual(publication_match(data,"PLAY",A,native)["status"],"UNKNOWN")


class AdmPagesPublicationTests(unittest.TestCase):
    def fixture(self,member):
        from implementation_audit import PAGES_WORKFLOWS,PAGES_NATIVE_PATH,PAGES_STEPS
        from adm_evidence import WORKFLOWS
        repo=REPOS[member]
        common={"head_sha":A,"head_branch":"main","repository":{"full_name":repo},"head_repository":{"full_name":repo},
                "status":"completed","conclusion":"success","run_attempt":1}
        ci=common|{"id":10,"event":"push","path":PAGES_NATIVE_PATH[member],"workflow_id":WORKFLOWS[repo],"updated_at":"2026-12-10T10:00:00Z"}
        pages=common|{"id":11,"event":"workflow_run","path":".github/workflows/pages-docente.yml","workflow_id":PAGES_WORKFLOWS[member],"created_at":"2026-12-10T10:01:00Z"}
        marker,browser,deploy=PAGES_STEPS[member]
        def job(name,ident,steps):
            return {"name":name,"id":ident,"run_id":11,"run_attempt":1,"head_sha":A,"status":"completed","conclusion":"success",
                    "steps":[{"name":n,"status":"completed","conclusion":"success"} for n in steps]}
        page={"total_count":2,"workflow_runs":[ci,pages]}
        jobs={"total_count":2,"jobs":[job("build",20,["Verificar revisión exacta y CI de main",marker,browser,"Preparar artefacto Pages"]),
                  job("deploy",21,["Reconfirmar main y CI antes de publicar",deploy])]}
        return page,jobs
    def observe(self,member,page,jobs,marker=None,main=A):
        from implementation_audit import observe_adm_pages
        def get(repo,path):
            self.assertEqual(repo,REPOS[member])
            if path=="git/ref/heads/main":return {"object":{"sha":main}}
            self.assertEqual(path,"actions/runs/11/attempts/1/jobs?per_page=100")
            return jobs
        return observe_adm_pages(get,member,A,page,lambda _: (A+"\n").encode() if marker is None else marker)
    def test_both_native_publications_are_observations_only(self):
        from implementation_audit import adm_pilot_scope
        for member in ("PLAY","SIM"):
            page,jobs=self.fixture(member);p=self.observe(member,page,jobs)
            self.assertEqual(p["status"],"PAGES_NATIVE_CI_AND_MARKER_SHA_MATCH")
            self.assertTrue(p["current_live_verified"])
            self.assertFalse(p["closure_authorized"])
            self.assertFalse(p["certification_transfer"])
            native={"status":"NATIVE_PILOT_EXECUTION_VERIFIED","checkout":A,"run_id":10,
                    "individual_evidence":{"status":"INDIVIDUAL_RECEIPTS_VERIFIED"},
                    "scoring_evidence":{"status":"NATIVE_SCORING_ORACLE_VERIFIED","contract_status":"REVIEWED_PAIR_BLOB_MATCHES"}}
            contract={"status":"INTEROPERABILITY_VERIFIED"}
            self.assertEqual(adm_pilot_scope(member,native,contract,p,[])["status"],"QA_SCOPE_EVIDENCE_RECONCILED")
            self.assertEqual(adm_pilot_scope(member,native|{"run_id":99},contract,p,[])["status"],"REVIEW_REQUIRED")
    def test_pages_failure_wrong_sha_missing_step_and_stale_main(self):
        from copy import deepcopy
        page,jobs=self.fixture("PLAY")
        for key,value in (("conclusion","failure"),("head_sha",B),("workflow_id",1),("run_attempt",True),("head_branch","other")):
            bad=deepcopy(page);bad["workflow_runs"][1][key]=value
            self.assertEqual(self.observe("PLAY",bad,jobs)["status"],"UNKNOWN")
        for key,value in (("conclusion","skipped"),("run_id",12),("head_sha",B),("run_attempt",2)):
            bad=deepcopy(jobs);bad["jobs"][1][key]=value
            self.assertEqual(self.observe("PLAY",page,bad)["status"],"UNKNOWN")
        bad=deepcopy(jobs);bad["jobs"][1]["steps"].pop()
        self.assertEqual(self.observe("PLAY",page,bad)["status"],"UNKNOWN")
        self.assertEqual(self.observe("PLAY",page,jobs,marker=(B+"\n").encode())["status"],"UNKNOWN")
        self.assertEqual(self.observe("PLAY",page,jobs,main=B)["status"],"UNKNOWN")


class ReviewedAdmPilotClosureTests(unittest.TestCase):
    def evidence(self,member):
        from implementation_audit import ADM_PILOT_REVIEW,ADM_PILOT_REVIEW_CONTRACTS,ADM_PILOT_REVIEW_CAPTURE
        from pilot import FROZEN_IDS
        r=ADM_PILOT_REVIEW[member]
        native={"status":"NATIVE_PILOT_EXECUTION_VERIFIED","checkout":r["checkout"],
                "certification_transfer":False,**{k:r[k] for k in ("run_id","job_id","job_log_sha256")},
                "individual_evidence":{"status":"INDIVIDUAL_RECEIPTS_VERIFIED",
                    "records":[{"id":i,"certification_transfer":False} for i in sorted(FROZEN_IDS)]}}
        if member=="SIM":
            native["scoring_evidence"]={"status":"NATIVE_SCORING_ORACLE_VERIFIED","contract_status":"REVIEWED_PAIR_BLOB_MATCHES",
                    "checkout":r["checkout"],"certification_transfer":False,"scenario_summary":{"model_checks":112}}
        scoped={"status":"QA_SCOPE_EVIDENCE_RECONCILED","publication":{"status":"RECORDED_LIVE_AND_NATIVE_CI_SHA_MATCH",
                "checkout":r["checkout"],"run_id":r["run_id"],"deploy":r["deploy"]}}
        return [member,r["checkout"],native,scoped,ADM_PILOT_REVIEW_CAPTURE,dict(ADM_PILOT_REVIEW_CONTRACTS)]

    def test_exact_review_closes_only_transversal_scope(self):
        from implementation_audit import reviewed_adm_pilot_closure
        for member in ("PLAY","SIM"):
            result=reviewed_adm_pilot_closure(*self.evidence(member))
            self.assertTrue(result["closure_authorized"])
            self.assertEqual(result["status"],"IMPLEMENTATION_SCOPE_VERIFIED")
            self.assertFalse(result["certification_transfer"])
            self.assertFalse(result["reuse_authorized"])
            self.assertFalse(result["current_live_verified_by_ci"])

    def test_review_cannot_transfer_to_successor_or_changed_dependencies(self):
        from implementation_audit import reviewed_adm_pilot_closure
        for index,value in [(1,B),(4,B),(5,{})]:
            args=self.evidence("PLAY");args[index]=value
            self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])
        for field,value in (("run_id",1),("job_id",1),("job_log_sha256","b"*64),("status","UNKNOWN"),("certification_transfer",True)):
            args=self.evidence("SIM");args[2][field]=value
            self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])

    def test_missing_individual_scoring_or_publication_never_closes(self):
        from implementation_audit import reviewed_adm_pilot_closure
        for member in ("PLAY","SIM"):
            args=self.evidence(member);args[2]["individual_evidence"]["records"].pop()
            self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])
            args=self.evidence(member);args[3]["publication"]["deploy"]="dep-other"
            self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])
            args=self.evidence(member);args[3]["status"]="REVIEW_REQUIRED"
            self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])
        args=self.evidence("SIM");args[2].pop("scoring_evidence")
        self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])


class SacNativeSelectionTests(unittest.TestCase):
    def capture(self):
        from adm_evidence import SIM, SCOPE, IDENTITY, FILES, hash_json
        from pace import summarize
        repo=SIM
        cohort=hash_json({"scope":SCOPE,"criterion":"PASS_SEMANTIC","repository":repo,"ids":["s1","s2"]})
        current={"repository":repo,"scope":SCOPE,"criterion":"PASS_SEMANTIC","identity_revision":IDENTITY,
                 "checkout":A,"denominator":2,"cohort_sha256":cohort,"accepted_ids":[],
                 "identity":[{"id":i,"prompt_sha256":"a"*64,"stimulus_sha256":"b"*64} for i in ("s1","s2")],
                 "provenance":{"event":"push","attempt":1,"run_id":2,"job_id":3,
                     "artifacts":[{"name":name,"id":n,"digest":"sha256:"+"c"*64} for n,name in enumerate(FILES[repo],1)]}}
        windows=[]
        for n,(before,after) in enumerate((("1"*40,B),(B,A))):
            windows.append(dict(line="ADM",repository=repo,scope=SCOPE,criterion="PASS_SEMANTIC",
                cohort_sha256=cohort,denominator=2,before_sha=before,after_sha=after,
                source_kind="REVIEWED_LOCAL_LEDGER",evidence_ref=f"synthetic:{n}",
                start=f"2026-12-03T0{n}:00:00Z",end=f"2026-12-03T0{n+1}:00:00Z",
                accepted_before=[],accepted_after=[]))
        pace=summarize({"windows":windows})
        pace["member_history"]={repo:{"status":"COMPARABLE_WINDOWS","current_checkout":A,
            "scope":SCOPE,"criterion":"PASS_SEMANTIC","native_admissions_included":False,
            "cohort_kind":"LEGACY_BILATERAL_OPERACIONES"}}
        return {"schema":1,"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE",
                "members":{repo:current},"errors":{REPOS["PLAY"]:{"status":"UNKNOWN"}},
                "observed_at":"2026-12-03T03:00:00Z","pace":pace}
    def cell(self,adm,member="SIM",sha=A,index=8):
        from implementation_audit import observation
        obs=observation(member,sha,adm,{},{},{})
        return derive_cell(member,index,(),{member:{}},None,obs,{},sha)
    def test_measured_stall_changes_existing_next_action_only(self):
        data=self.capture()
        cell=self.cell(data)
        self.assertIn("SAC INVESTIGATE MAT-ARIT-01 / LEGACY_BILATERAL_OPERACIONES",cell["next_action"])
        self.assertIn("STALLED",cell["next_action"])
        self.assertIn("contrastar admisiones nativas",cell["next_action"])
        self.assertFalse(cell["closure_authorized"])
        self.assertNotIn("SAC INVESTIGATE",self.cell(data,index=6)["next_action"])
        self.assertNotIn("SAC INVESTIGATE",self.cell(data,member="PLAY")["next_action"])
    def test_reviewed_causal_recovery_reaches_existing_priority_queue(self):
        from copy import deepcopy
        from pace import sac_from_pace
        from implementation_audit import adm_sac_selection,prioritize_transversal
        data=self.capture()
        report=data["pace"]["members"][0]
        fields=("line","repository","scope","criterion","cohort_sha256",
                "before_sha","after_sha","start","end","evidence_ref")
        reviewed={k:report[k] for k in fields}
        reviewed.update(source_kind="REVIEWED_CAUSAL_PROJECTION",
                        material_insufficiency=True,independent_work=True,
                        authorized=True,cause_state="NEW",
                        reviewed_cause_evidence=True,cause_evidence_ref="synthetic:review",
                        active_equivalent_intervention=True,outcome="NOT_EXECUTED",
                        alternatives_exhausted=False)
        data["pace"]["causal_projections"]=[reviewed]
        data["pace"]["sac"]=sac_from_pace([report],data["pace"]["pairs"],[reviewed])
        selected=adm_sac_selection(REPOS["SIM"],A,data)
        self.assertEqual(selected["status"],"ADVISORY_SELECTED")
        self.assertEqual(selected["diagnostic"]["action"],"RECOVER_EXISTING")
        cell=self.cell(data)
        self.assertIn("SAC REVISAR RECOVER_EXISTING",cell["next_action"])
        rows=[derive_cell(m,i,(),{m:{}},None,None,{},A) for m in REPOS for i in range(1,9)]
        sim=next(row for row in rows if row["repository"]==REPOS["SIM"] and row["stem"]=="STEM-08")
        sim["evidence"]={"sac_selection":selected}
        ranked=prioritize_transversal(rows)
        self.assertEqual(next(row for row in ranked["primary"]
                              if row["repository"]==REPOS["SIM"] and row["stem"]=="STEM-08")["action"],
                         "REVIEW_SAC_CAUSAL")
        self.assertFalse(ranked["dispatch_authorized"])
        # The existing writer remains exclusive. Once no equivalent writer
        # is active, a reviewed regression reaches the same native queue.
        regression=deepcopy(data)
        regression["pace"]["causal_projections"][0]["outcome"]="REGRESSION"
        regression["pace"]["sac"]=sac_from_pace([report],regression["pace"]["pairs"],
                                                regression["pace"]["causal_projections"])
        self.assertEqual(adm_sac_selection(REPOS["SIM"],A,regression)["diagnostic"]["action"],
                         "RECOVER_EXISTING")
        regression["pace"]["causal_projections"][0]["active_equivalent_intervention"]=False
        regression["pace"]["sac"]=sac_from_pace([report],regression["pace"]["pairs"],
                                                regression["pace"]["causal_projections"])
        worsening=adm_sac_selection(REPOS["SIM"],A,regression)
        self.assertEqual(worsening["diagnostic"]["action"],"REVERT_AND_DIAGNOSE")
        self.assertIn("SAC REVISAR REVERT_AND_DIAGNOSE",self.cell(regression)["next_action"])
        sim["evidence"]={"sac_selection":worsening}
        selected=prioritize_transversal(rows)
        self.assertEqual(next(row for row in selected["primary"]
                              if row["repository"]==REPOS["SIM"] and row["stem"]=="STEM-08")["action"],
                         "REVIEW_SAC_CAUSAL")
        self.assertFalse(selected["dispatch_authorized"])
        from implementation_audit import PLAY_EVIDENCE_CAMPAIGN
        campaign = {
            **PLAY_EVIDENCE_CAMPAIGN, "head": A, "status": "RECONCILE_HEAD",
            "authority": "ADVISORY_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH", "dispatch_authorized": False,
        }
        with_campaign = prioritize_transversal(rows, campaign)
        self.assertEqual(with_campaign["next_primary"]["action"], "REVIEW_SAC_CAUSAL")
        self.assertEqual(with_campaign["dominant_campaign"]["state"], "TEMPORARY_REGRESSION_PRIORITY")
        self.assertFalse(with_campaign["dispatch_authorized"])
        sim["evidence"] = {"sac_selection": adm_sac_selection(REPOS["SIM"], A, data)}
        self.assertEqual(prioritize_transversal(rows, campaign)["next_primary"]["action"], "CONTINUE_DOMINANT")
        for mutation in (
            lambda d:d["pace"]["causal_projections"][0].update(after_sha=B),
            lambda d:d["pace"]["causal_projections"][0].update(source_kind="UNREVIEWED"),
            lambda d:d["pace"]["causal_projections"].append(deepcopy(reviewed)),
            lambda d:d["pace"]["sac"][0].update(action="CONTINUE"),
        ):
            bad=deepcopy(data);mutation(bad)
            self.assertEqual(adm_sac_selection(REPOS["SIM"],A,bad)["status"],
                             "MEASURE_OR_REVIEW")
        self.assertEqual(adm_sac_selection(REPOS["SIM"],B,data)["status"],
                         "MEASURE_OR_REVIEW")
        # A reviewed sibling report may coexist; selection must validate the
        # full bilateral envelope without misclassifying sibling identity.
        both=deepcopy(data)
        sibling=dict(report,repository=REPOS["PLAY"])
        sibling_projection=dict(reviewed,repository=REPOS["PLAY"])
        both["pace"]["members"].append(sibling)
        both["pace"]["causal_projections"].append(sibling_projection)
        both["pace"]["sac"]=sac_from_pace(both["pace"]["members"],both["pace"]["pairs"],
                                           both["pace"]["causal_projections"])
        self.assertEqual(adm_sac_selection(REPOS["SIM"],A,both)["diagnostic"]["action"],
                         "RECOVER_EXISTING")
        both["pace"]["causal_projections"][1]["after_sha"]=B
        self.assertEqual(adm_sac_selection(REPOS["SIM"],A,both)["status"],
                         "MEASURE_OR_REVIEW")


    def test_stale_ambiguous_or_incompatible_diagnostic_cannot_select(self):
        from copy import deepcopy
        original=self.capture()
        for mutation in (
            lambda d:d["pace"]["members"][0].update(after_sha=B),
            lambda d:d["pace"]["members"][0].update(cohort_sha256="f"*64),
            lambda d:d["pace"]["members"][0].update(scope="OTHER"),
            lambda d:d["pace"]["sac"][0].update(action="INTERVENE"),
            lambda d:d["pace"]["sac"].append(deepcopy(d["pace"]["sac"][0])),
            lambda d:d["pace"]["member_history"][REPOS["SIM"]].update(native_admissions_included=True),
            lambda d:d["pace"]["members"][0].update(end="2026-12-04T00:00:00Z"),
            lambda d:d.pop("pace")):
            data=deepcopy(original)
            mutation(data)
            self.assertNotIn("SAC INVESTIGATE",self.cell(data)["next_action"])
        self.assertNotIn("SAC INVESTIGATE",self.cell(original,sha=B)["next_action"])


class SacNativeRoleQueueTests(unittest.TestCase):
    def snapshots(self):
        from test_stem_adm_evidence import NativeRolePaceTests
        fixture=NativeRolePaceTests()
        return fixture.snapshot(0,B,10),fixture.snapshot(1,A,11)
    def adm(self,revocation=False):
        from adm_evidence import native_role_pace
        a,b=self.snapshots()
        if revocation:
            b["members"][REPOS["SIM"]]["native_role_cohorts"]["simulacro"]["accepted_ids"].pop()
            role=b["contractual_adm"]["roles"]["simulacro"]
            role["confirmed_minimum"]=23
            role["native_publication"]["observed_native_admissions"]=23
        b["pace"]={"native_role_pace":native_role_pace([a,b] if revocation else [b])}
        return b
    def cell(self,adm,index=8,sha=A):
        from implementation_audit import observation
        obs=observation("SIM",sha,adm,{},{},{})
        return derive_cell("SIM",index,(),{"SIM":{}},None,obs,{},sha)
    def test_baseline_drives_role_work_without_claiming_global_deficit(self):
        c=self.cell(self.adm())
        self.assertTrue(c["next_action"].startswith("Prioridad nativa"))
        self.assertIn("MEASURE_AND_CONTINUE MAT-ARIT-01/estudio",c["next_action"])
        self.assertIn("MEASURE_AND_CONTINUE MAT-ARIT-01/simulacro",c["next_action"])
        self.assertIn("sin inferir numerador exclusivo",c["next_action"])
        self.assertFalse(c["closure_authorized"])
        self.assertNotIn("Prioridad nativa",self.cell(self.adm(),index=6)["next_action"])
    def test_native_revocation_precedes_other_role_and_retains_independence(self):
        c=self.cell(self.adm(True))
        self.assertIn("SAC INVESTIGATE MAT-ARIT-01/simulacro: investigar REVOCATION",c["next_action"])
        self.assertLess(c["next_action"].index("/simulacro"),c["next_action"].index("/estudio"))
        self.assertFalse(c["closure_authorized"])

    def test_reviewed_native_regression_precedes_another_roles_investigation(self):
        from implementation_audit import adm_native_role_selection
        from pace import sac_from_pace

        adm = self.adm(True)
        pace = adm["pace"]["native_role_pace"]
        estudio = pace["roles"]["estudio"]
        diagnostics = [role["diagnostic"] for role in pace["roles"].values()]
        projection = {**estudio["diagnostic"], "source_kind": "REVIEWED_CAUSAL_PROJECTION",
                      "material_insufficiency": True, "independent_work": True, "authorized": True,
                      "cause_state": "INTEGRADA", "reviewed_cause_evidence": True,
                      "cause_evidence_ref": "synthetic:regression", "active_equivalent_intervention": False,
                      "outcome": "REGRESSION"}
        pace["causal_projections"] = [projection]
        estudio["sac"] = next(row for row in sac_from_pace(diagnostics, [], [projection])
                              if row["scope"] == estudio["scope"])
        estudio["action"] = "REVERT_AND_DIAGNOSE"
        selected = adm_native_role_selection(A, adm)
        self.assertEqual(selected["roles"]["simulacro"]["action"], "INVESTIGATE")
        self.assertEqual(selected["roles"]["estudio"]["action"], "REVERT_AND_DIAGNOSE")
        self.assertEqual(selected["order"], ["estudio", "simulacro"])

    def test_reviewed_native_causal_recovery_changes_existing_priority(self):
        from copy import deepcopy
        from pace import sac_from_pace
        from implementation_audit import adm_native_role_selection,prioritize_transversal
        d=self.adm(True)
        pace=d["pace"]["native_role_pace"]
        measured=pace["roles"]["simulacro"]["diagnostic"]
        keys=("line","repository","scope","criterion","cohort_sha256",
              "before_sha","after_sha","start","end","evidence_ref")
        case={k:measured[k] for k in keys}
        case.update(source_kind="REVIEWED_CAUSAL_PROJECTION",
                    material_insufficiency=True,independent_work=True,
                    authorized=True,cause_state="NEW",
                    reviewed_cause_evidence=True,cause_evidence_ref="synthetic:native-review",
                    active_equivalent_intervention=True,outcome="NOT_EXECUTED",
                    alternatives_exhausted=False)
        pace["causal_projections"]=[case]
        diagnostics=[pace["roles"][role]["diagnostic"] for role in ("estudio","simulacro")]
        selected=sac_from_pace(diagnostics,[],[case])
        pace["roles"]["simulacro"]["sac"]=next(x for x in selected if x["scope"]==case["scope"])
        pace["roles"]["simulacro"]["action"]="RECOVER_EXISTING"
        role_selection=adm_native_role_selection(A,d)
        self.assertEqual(role_selection["roles"]["simulacro"]["action"],"RECOVER_EXISTING")
        self.assertEqual(role_selection["roles"]["estudio"]["action"],"CONTINUE")
        self.assertEqual(role_selection["order"][0],"simulacro")
        cell=self.cell(d)
        self.assertIn("SAC RECOVER_EXISTING MAT-ARIT-01/simulacro",cell["next_action"])
        self.assertIn("sin despacho ni PASS",cell["next_action"])
        rows=[derive_cell(m,i,(),{m:{}},None,None,{},A) for m in REPOS for i in range(1,9)]
        sim=next(x for x in rows if x["repository"]==REPOS["SIM"] and x["stem"]=="STEM-08")
        sim["evidence"]={"native_role_selection":role_selection}
        result=prioritize_transversal(rows)
        self.assertEqual(sim["evidence"]["native_role_selection"]["roles"]["simulacro"]["action"],
                         "RECOVER_EXISTING")
        self.assertEqual(next(x for x in result["primary"] if x["repository"]==REPOS["SIM"]
                              and x["stem"]=="STEM-08")["action"],"REVIEW_SAC_CAUSAL")
        self.assertFalse(result["dispatch_authorized"])
        for update in (
            lambda x:x["pace"]["native_role_pace"]["causal_projections"][0].update(after_sha=B),
            lambda x:x["pace"]["native_role_pace"]["roles"]["simulacro"].update(action="CONTINUE"),
            lambda x:x["pace"]["native_role_pace"]["causal_projections"].append(deepcopy(case)),
        ):
            invalid=deepcopy(d);update(invalid)
            self.assertEqual(adm_native_role_selection(A,invalid)["roles"]["simulacro"]["action"],
                             "RECOVER_EVIDENCE")
        self.assertEqual(adm_native_role_selection(B,d)["roles"]["simulacro"]["action"],
                         "RECOVER_EVIDENCE")

    def test_wrong_role_action_or_stale_checkout_is_not_selected(self):
        from implementation_audit import adm_native_role_selection
        d=self.adm(True)
        d["pace"]["native_role_pace"]["roles"]["simulacro"]["action"]="INTERVENE"
        r=adm_native_role_selection(A,d)
        self.assertEqual(r["roles"]["simulacro"]["action"],"RECOVER_EVIDENCE")
        self.assertEqual(r["roles"]["estudio"]["action"],"CONTINUE")
        self.assertNotIn("Prioridad nativa",self.cell(d,sha=B)["next_action"])
    def test_legacy_signal_kept_separate_when_native_baselines_exist(self):
        d=self.adm()
        legacy=SacNativeSelectionTests().capture()
        # Keep valid native member identity and replace only the old diagnostic
        # with an independently validated synthetic historical signal.
        from unittest.mock import patch
        from implementation_audit import adm_sac_selection
        selected=adm_sac_selection(REPOS["SIM"],A,legacy)
        self.assertEqual(selected["status"],"ADVISORY_SELECTED")
        with patch("implementation_audit.adm_sac_selection",return_value=selected):
            c=self.cell(d)
        self.assertLess(c["next_action"].index("/estudio"),c["next_action"].index("LEGACY_BILATERAL_OPERACIONES"))
        self.assertIn("diagnóstico histórico separado",c["next_action"])


class CellCandidateRecoveryTests(unittest.TestCase):
    def payload(self):
        from implementation_audit import CELL_RECOVERY
        rows=[]
        for role,n in (("estudio",50),("simulacro",6)):
            for level in ("basico","intermedio","avanzado"):
                for j in range(n):
                    i=f"{role}-{level}-{j}";h=hashlib.sha256(i.encode()).hexdigest()
                    pending=len(rows)<26
                    rows.append({"id":i,"role":role,"level":level,"hash":h,"content_hash":h,
                        "decision":"REVIEW","new_pass":0,
                        "witness_status":"PENDING_REVALIDATION" if pending else "PROPOSED_WITNESS_AGREES",
                        "repair":{"content_hash":h,"predecessor_hash":"a"*64} if pending else None})
        return {"authority":"REPAIRED_CELL_MOMENT2_SUBCHECK_NO_PASS","checkout":CELL_RECOVERY["checkout"],
            "play_checkout":CELL_RECOVERY["play_checkout"],"revision":"CELL_R3_NATIVE_CANDIDATE",
            "records":rows,"summary":{"study":150,"simulacro":18,"witness_agrees":142,"witness_pending":26,"new_pass":0}}
    def test_reviewed_candidate_counts_and_no_promotion(self):
        from implementation_audit import cell_recovery_projection
        r=cell_recovery_projection(self.payload())
        self.assertEqual(r["candidate_counts"],{"estudio":150,"simulacro":18})
        self.assertEqual(r["review_only"],168)
        self.assertEqual(r["pending_witness"],{"estudio":26})
        self.assertFalse(r["admission_authorized"])
    def test_rejects_changed_checkout_duplicate_or_promoted_candidate(self):
        from implementation_audit import cell_recovery_projection
        for mutation in (lambda d:d.update(checkout=A),lambda d:d["records"].append(d["records"][0]),
                         lambda d:d["records"][0].update(decision="PASS_SEMANTIC"),
                         lambda d:d["records"][0].update(role="simulacro"),
                         lambda d:d["records"][0]["repair"].update(predecessor_hash=d["records"][0]["content_hash"])):
            data=self.payload();mutation(data)
            with self.assertRaises(ValueError):cell_recovery_projection(data)
    def test_recovery_precedes_duplicate_proposal_only_in_affected_continuity(self):
        obs={"candidate_recovery":{"status":"RECOVER_EXISTING","pr":131,
            "next_action":"Reconciliar candidato existente; no generar otra propuesta equivalente."}}
        for index in (6,8):
            c=derive_cell("SIM",index,(),{"SIM":{}},None,obs,{},A)
            self.assertIn("RECOVER_EXISTING NATURALES-01 PR #131",c["next_action"])
            self.assertFalse(c["closure_authorized"])
        self.assertNotIn("RECOVER_EXISTING",derive_cell("PLAY",8,(),{"PLAY":{}},None,obs,{},A)["next_action"])
        obs["candidate_recovery"]["status"]="UNKNOWN"
        self.assertNotIn("RECOVER_EXISTING",derive_cell("SIM",6,(),{"SIM":{}},None,obs,{},A)["next_action"])

    def test_successor_recovery_preserves_historical_authority(self):
        obs={"candidate_recovery":{"status":"RECOVER_SUCCESSOR","pr":131,
            "next_action":"Recuperar evidencia exacta; conteos históricos no se transfieren."}}
        c=derive_cell("SIM",6,(),{"SIM":{}},None,obs,{},A)
        self.assertIn("RECOVER_SUCCESSOR NATURALES-01 PR #131 (recibo histórico; REVIEW)",c["next_action"])
        self.assertNotIn("150 Estudio",c["next_action"])
        self.assertFalse(c["closure_authorized"])


class SciCandidateCampaignSelectionTests(unittest.TestCase):
    def test_separate_campaigns_in_next_action_without_closure(self):
        common={"status":"EXACT_CAMPAIGN_OBSERVED","action":"WAIT_EXISTING","reuse_authorized":False,
                "dispatch_authorized":False,"acceptance":"REVIEW_REQUIRED","verified_completed_mutants":None,"aggregate_verified":False}
        s19={"reviewed_campaigns":{"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE","campaigns":[
            dict(common,pr=71,scope="full",run=1),dict(common,pr=72,scope="focused",run=2)]}}
        for i in (4,5,6,8):
            c=derive_cell("PLUS",i,(),{"PLUS":{}},None,{},s19,A)
            self.assertIn("WAIT_EXISTING S19 PR #71 (full",c["next_action"])
            self.assertIn("WAIT_EXISTING S19 PR #72 (focused",c["next_action"])
            self.assertFalse(c["closure_authorized"])
        s19["reviewed_campaigns"]["campaigns"][1]["reuse_authorized"]=True
        self.assertNotIn("PR #72",derive_cell("PLUS",8,(),{"PLUS":{}},None,{},s19,A)["next_action"])


class FocusedResidualActionTests(unittest.TestCase):
    def test_historical_missing_not_killed_and_exact_successor_action(self):
        from s19_recovery import FOCUSED_FAMILIES,FOCUSED_OLD,FOCUSED_NEW,FOCUSED_EXPORT_SUCCESSOR,digest_ids
        from implementation_audit import focused_residual_action
        families={}
        for family,n in FOCUSED_FAMILIES.items():
            outcomes={family+"__mutmut_"+str(i):"survived" if i==0 else "missing" for i in range(n)}
            families[family]={"individual_outcomes":outcomes,"historical_survived":n,
                "historical_survivor_ids_sha256":digest_ids(outcomes),"outcomes":{"survived":1,"missing":n-1},
                "same_id_killed":0,"still_survived":1,"other_or_unobserved":n-1}
        data={"focused_comparison":{"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
            "status":"TARGET_ID_COMPARISON","report_kind":"LEGACY_NON_KILLED_LISTING","acceptance":"REVIEW_REQUIRED",
            "baseline_comparable":None,"old_checkout":FOCUSED_OLD["checkout"],"new_checkout":FOCUSED_NEW["checkout"],
            "families":families},
            "focused_export_successor":{"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE",
                "status":"EXACT_EXPORT_SUCCESSOR_OBSERVED","head":FOCUSED_EXPORT_SUCCESSOR["head"],
                "pr":72,"run":FOCUSED_EXPORT_SUCCESSOR["run"],"dispatch_authorized":False,
                "full_inventory_verified":False,"action":"WAIT_EXISTING_FULL_EXPORT"}}
        c=derive_cell("PLUS",8,(),{"PLUS":{}},None,{},data,A)
        self.assertIn("860 IDs ausentes NO acreditan killed",c["next_action"])
        self.assertIn("WAIT_EXISTING_FULL_EXPORT",c["next_action"])
        self.assertFalse(c["closure_authorized"])
        families[next(iter(families))]["same_id_killed"]=1
        self.assertEqual(focused_residual_action(data),"")


class FocusedExportIndependentActionTests(unittest.TestCase):
    def test_existing_repair_is_not_hidden_when_historical_comparison_unknown(self):
        from s19_recovery import FOCUSED_EXPORT_SUCCESSOR as pin
        data={"focused_comparison":{"status":"UNKNOWN"},
              "focused_export_successor":{"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE",
              "status":"EXACT_EXPORT_SUCCESSOR_OBSERVED","head":pin["head"],"pr":pin["pr"],
              "run":pin["run"],"dispatch_authorized":False,"full_inventory_verified":False,
              "action":"WAIT_EXISTING_FULL_EXPORT"}}
        c=derive_cell("PLUS",8,(),{"PLUS":{}},None,{},data,A)
        self.assertIn("WAIT_EXISTING_FULL_EXPORT",c["next_action"])
        self.assertNotIn("supervivientes observados",c["next_action"])
        self.assertFalse(c["closure_authorized"])



class FullFocusedSelectionTests(unittest.TestCase):
    def test_exact_full_export_supersedes_partial_and_rejects_drift(self):
        from collections import Counter
        from copy import deepcopy
        from s19_recovery import FOCUSED_FAMILIES,FOCUSED_OLD,FOCUSED_NEW,FOCUSED_EXPORT_SUCCESSOR,digest_ids
        historical={}; full={}
        for family,n in FOCUSED_FAMILIES.items():
            prior={family+"__mutmut_"+str(i):"missing" for i in range(n)}
            rows={k:"killed" if i==0 else "survived" for i,k in enumerate(prior)}
            common={"historical_survived":n,"historical_survivor_ids_sha256":digest_ids(prior),"target_inventory":n}
            historical[family]=common|{"individual_outcomes":prior,"outcomes":{"missing":n},"same_id_killed":0,"still_survived":0,"other_or_unobserved":n}
            full[family]=common|{"individual_outcomes":rows,"outcomes":dict(Counter(rows.values())),"same_id_killed":1,"still_survived":n-1,"other_or_unobserved":0,"all_target_terminal":True}
        data={"focused_comparison":{"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH","status":"TARGET_ID_COMPARISON","report_kind":"LEGACY_NON_KILLED_LISTING","acceptance":"REVIEW_REQUIRED","baseline_comparable":None,"old_checkout":FOCUSED_OLD["checkout"],"new_checkout":FOCUSED_NEW["checkout"],"historical_total":7769,"families":historical},
              "focused_full_comparison":{"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH","status":"FULL_TARGET_ID_COMPARISON","acceptance":"REVIEW_REQUIRED","baseline_comparable":None,"head":FOCUSED_EXPORT_SUCCESSOR["head"],"run":FOCUSED_EXPORT_SUCCESSOR["run"],"checkout":"1e595f83d057b417982b775a08596b7df1bcfc2c","artifact":15839201525,"job":144984638096,"digest":"sha256:e5100ce5f87db31051a34875eb07218a08b30a81bc66c157f6ebd24aecbb22a3","target_identity_verified":True,"environment_hash_matches_historical":False,"full_inventory_count":7769,"families":full}}
        for index in (5,6,8):
            c=derive_cell("PLUS",index,(),{"PLUS":{}},None,{},data,A)
            self.assertIn("2 killed confirmados, 860 supervivientes residuales, 0 otros resultados",c["next_action"])
            self.assertIn("entorno diferente",c["next_action"])
            self.assertFalse(c["closure_authorized"])
        for field,value in (("checkout","a"*40),("artifact",1),("run",1),("digest","sha256:"+"a"*64),("target_identity_verified",False),("baseline_comparable",True)):
            with self.subTest(field=field):
                bad=deepcopy(data);bad["focused_full_comparison"][field]=value
                self.assertIn("862 IDs ausentes NO acreditan killed",derive_cell("PLUS",8,(),{"PLUS":{}},None,{},bad,A)["next_action"])
        for field,value in (("same_id_killed",2),("individual_outcomes",{})):
            bad=deepcopy(data);next(iter(bad["focused_full_comparison"]["families"].values()))[field]=value
            self.assertNotIn("FULL_TARGET_ID_COMPARISON",derive_cell("PLUS",8,(),{"PLUS":{}},None,{},bad,A)["next_action"])


    def test_verified_successor_chain_consumed_without_acceptance(self):
        from collections import Counter
        from copy import deepcopy
        from s19_recovery import FOCUSED_FAMILIES,FOCUSED_OLD,FOCUSED_NEW,FOCUSED_RECEIPT_PINS,FOCUSED_PENDING_SUCCESSOR,digest_ids
        historic={};latest={}
        for family,n in FOCUSED_FAMILIES.items():
            ids={family+"__mutmut_"+str(i):"missing" for i in range(n)}
            rows={k:("killed" if i==0 else "timeout" if i==1 else "survived") for i,k in enumerate(ids)}
            common={"historical_survived":n,"historical_survivor_ids_sha256":digest_ids(ids),"target_inventory":n}
            historic[family]=common|{"individual_outcomes":ids,"outcomes":{"missing":n},"same_id_killed":0,"still_survived":0,"other_or_unobserved":n}
            latest[family]=common|{"individual_outcomes":rows,"outcomes":dict(Counter(rows.values())),"same_id_killed":1,"still_survived":n-2,"other_or_unobserved":1,"all_target_terminal":True}
        authority="DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"
        h={"authority":authority,"status":"TARGET_ID_COMPARISON","report_kind":"LEGACY_NON_KILLED_LISTING","acceptance":"REVIEW_REQUIRED","baseline_comparable":None,"old_checkout":FOCUSED_OLD["checkout"],"new_checkout":FOCUSED_NEW["checkout"],"historical_total":7769,"families":historic}
        full={k:FOCUSED_RECEIPT_PINS[-1][k] for k in ("head","run","checkout","artifact","digest","job")}|{"authority":authority,"status":"FULL_TARGET_ID_COMPARISON","acceptance":"REVIEW_REQUIRED","baseline_comparable":None,"target_identity_verified":True,"environment_hash_matches_historical":False,"full_inventory_count":7769,"families":latest}
        stages=[]
        for pin in FOCUSED_RECEIPT_PINS[1:]:
            stages.append({k:pin[k] for k in ("head","run","checkout","artifact","digest","job")}|{"same_environment":True,"inventory_count":7769,"transitions":[{"before":"not checked","after":"not checked","count":7766},{"before":"killed","after":"timeout","count":1},{"before":"timeout","after":"timeout","count":2}],"regressions":{f"mutant__mutmut_{pin['pr']}":{"before":"killed","after":"timeout"}},"survived_to_killed":0})
        chain={"authority":authority,"status":"FOCUSED_SUCCESSORS_VERIFIED","acceptance":"REVIEW_REQUIRED","baseline_comparable":None,"latest":full,"stages":stages,"tracked_regression_outcomes":{f"mutant__mutmut_{p['pr']}":"timeout" for p in FOCUSED_RECEIPT_PINS[1:]},"final_inventory_counts":{"not checked":7766,"timeout":3}}
        data={"focused_comparison":h,"focused_successor_chain":chain,"focused_full_comparison":{}}
        for index in (5,6,8):
            row=derive_cell("PLUS",index,(),{"PLUS":{}},None,{},data,A)
            self.assertIn("2 killed confirmados, 858 supervivientes residuales, 2 otros resultados",row["next_action"])
            self.assertIn("0 recuperados, 3 regresiones residuales",row["next_action"])
            self.assertIn("3 IDs con regresión observada",row["next_action"])
            self.assertFalse(row["closure_authorized"])
        for field,value in (("same_environment",False),("inventory_count",7768),("regressions",{}),("digest","sha256:"+"a"*64)):
            bad=deepcopy(data);bad["focused_successor_chain"]["stages"][0][field]=value
            self.assertNotIn("3 regresiones residuales",derive_cell("PLUS",8,(),{"PLUS":{}},None,{},bad,A)["next_action"])
        for field,value in (("tracked_regression_outcomes",{}),("final_inventory_counts",{"killed":7769})):
            bad=deepcopy(data);bad["focused_successor_chain"][field]=value
            self.assertNotIn("3 regresiones residuales",derive_cell("PLUS",8,(),{"PLUS":{}},None,{},bad,A)["next_action"])


class ExactNormativeReconciliationTests(unittest.TestCase):
    def test_uni_actual_adm_v19_relative_master_preserves_native_authority(self):
        import implementation_audit as m
        from copy import deepcopy
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:m.SCI_V13_MASTER,PAIR:m.ADM_V19_PAIR,PACE:m.PACE_SUCCESSOR_BLOB})
        entry=m.ADM_UNI_SUCCESSOR_REVIEWS["UNI"]["entry"]
        tree={PROMPT:entry,MASTER:m.ADM_V19_MASTER,PACE:m.PACE_SUCCESSOR_BLOB,
              m.DIRECTIVE:canonical[m.DIRECTIVE],**m.UNI_AUTHORITY,"continuity.json":A}
        def read(get,repo,sha,path):
            return ("Enmienda STEM-08 v1.2 "+MASTER+" "+PACE,tree[path])
        def get(repo,path):return {"merge_base_commit":{"sha":"c"*40}}
        with patch.object(m,"read_text",side_effect=read):
            policy=m.policy_check(get,"UNI",REPOS["AP"],A,B,canonical)
            self.assertTrue(policy["content_compatible"])
            self.assertFalse(policy["links"][MASTER]["same_content_as_main"])
            self.assertFalse(policy["links"][MASTER]["revision_ancestor_of_main"])
            self.assertEqual(policy["links"][MASTER]["status"],"SCOPED_COMPATIBLE_PREDECESSOR")
            r=m.contract_review(get,"UNI",A,B,tree,canonical,policy,{})
            self.assertEqual(r["status"],"INTEROPERABILITY_VERIFIED")
            self.assertFalse(r["license"]["redistribution_authorized"])
            for path in m.UNI_AUTHORITY:
                self.assertEqual(m.contract_review(get,"UNI",A,B,tree|{path:B},canonical,policy,{})["status"],"REVIEW_REQUIRED")
            bad=deepcopy(policy);bad["links"][MASTER]["blob"]=B
            self.assertEqual(m.contract_review(get,"UNI",A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
        for member in ("LITE","PLUS","AP"):
            self.assertFalse(m.scoped_master_predecessor(member,canonical,m.ADM_V19_MASTER))
        self.assertFalse(m.scoped_master_predecessor("UNI",canonical|{MASTER:B},m.ADM_V19_MASTER))

    def test_sci_mandate_identity_is_not_interoperability(self):
        import implementation_audit as m
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:m.SCI_V13_MASTER,PACE:m.PACE_SUCCESSOR_BLOB})
        for member in ("LITE","PLUS"):
            with patch.object(m,"read_text",return_value=("exact",m.SCI_MANDATE_BLOB)):
                tree={m.SCI_MANDATE_PATH:m.SCI_MANDATE_BLOB}
                r=m.contract_review(None,member,A,B,tree,canonical,{"content_compatible":False},{})
                self.assertEqual(r["sci_mandate_identity"]["status"],"EXACT_REVIEWED_MANDATE_CONTENT")
                self.assertEqual(r["status"],"REVIEW_REQUIRED")
                self.assertEqual(m.sci_mandate_identity(None,member,A,B,{})["status"],"REVIEW_REQUIRED")
            with patch.object(m,"read_text",return_value=("drift",B)):
                self.assertEqual(m.sci_mandate_identity(None,member,A,B,tree)["status"],"REVIEW_REQUIRED")


    def test_ap_complete_integrated_v13_profile_only(self):
        import implementation_audit as m
        from copy import deepcopy
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:m.SCI_V13_MASTER,PAIR:m.ADM_V19_PAIR,PACE:m.PACE_SUCCESSOR_BLOB})
        entry=m.ADM_UNI_SUCCESSOR_REVIEWS["AP"]["entry"]
        tree=canonical|{PROMPT:entry,**m.UNI_AUTHORITY,"continuity.json":A,
                        m.SCI_MANDATE_CANONICAL:m.SCI_MANDATE_BLOB}
        def read(get,repo,sha,path):
            self.assertEqual(repo,REPOS["AP"])
            return ("Enmienda STEM-08 v1.2 "+MASTER+" "+PACE,tree[path])
        def get(repo,path):return {"merge_base_commit":{"sha":A}}
        with patch.object(m,"read_text",side_effect=read):
            policy=m.policy_check(get,"AP",REPOS["AP"],A,A,canonical)
            result=m.contract_review(get,"AP",A,A,tree,canonical,policy,{})
            self.assertEqual(result["status"],"INTEROPERABILITY_VERIFIED")
            self.assertEqual(result["review_profile"],"AP_SCI_V13_ADM_V19_EXACT")
            self.assertEqual(set(result["supplementary_links"]),set(canonical))
            self.assertEqual(result["authority"],"STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS")
            self.assertFalse(result["license"]["redistribution_authorized"])
            for path in (*m.UNI_AUTHORITY,m.SCI_MANDATE_CANONICAL,*canonical):
                with self.subTest(path=path):
                    self.assertEqual(m.contract_review(get,"AP",A,A,tree|{path:B},canonical,policy,{})["status"],"REVIEW_REQUIRED")
            for path in canonical:
                with self.subTest(dependency=path):
                    self.assertEqual(m.contract_review(get,"AP",A,A,tree,canonical|{path:B},policy,{})["status"],"REVIEW_REQUIRED")
            self.assertEqual(m.contract_review(get,"AP",A,B,tree,canonical,policy,{})["status"],"REVIEW_REQUIRED")
            bad=deepcopy(policy);bad["links"][MASTER]["same_content_as_main"]=False
            self.assertEqual(m.contract_review(get,"AP",A,A,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")

    def test_adm_blockers_do_not_become_next_primary_or_block_independent_work(self):
        from implementation_audit import prioritize_transversal
        rows=[derive_cell(m,i,(),{m:{}},None,None,{},A) for m in REPOS for i in range(1,9)]
        adm=[r for r in rows if r["repository"] in (REPOS["PLAY"],REPOS["SIM"])]
        for row in adm:
            row.update(state="BLOQUEADO")
        result=prioritize_transversal(rows)
        self.assertIsNone(result["next_primary"])
        self.assertEqual(len(result["primary"]),16)
        self.assertTrue(all(r["action"]=="REVIEW_BLOCKER" for r in result["primary"]))
        self.assertTrue(result["independent"])
        self.assertFalse(result["independent_work_blocked"])
        # Missing observation is recoverable, not a new product candidate.
        adm[0].update(state="NO_VERIFICADO",head=None)
        result=prioritize_transversal(rows)
        self.assertEqual(result["next_primary"]["action"],"RECOVER_HEAD")
        self.assertEqual(result["next_primary"]["repository"],adm[0]["repository"])
        self.assertFalse(result["next_primary"]["dispatch_authorized"])
        # Do not duplicate an active campaign while recovering another scope.
        adm[1].update(state="EN_VALIDACION")
        result=prioritize_transversal(rows)
        self.assertEqual(result["next_primary"]["action"],"RECOVER_HEAD")
        self.assertTrue(any(r["repository"]==adm[1]["repository"] and
                            r["stem"]==adm[1]["stem"] for r in result["preserve_active"]))

    def test_play_breaks_equal_adm_priority_but_not_a_measured_sim_signal(self):
        from implementation_audit import prioritize_transversal
        rows=[derive_cell(m,i,(),{m:{}},None,None,{},A) for m in REPOS for i in range(1,9)]
        result=prioritize_transversal(rows)
        self.assertEqual(result["next_primary"]["repository"],REPOS["PLAY"])
        sim=next(r for r in rows if r["repository"]==REPOS["SIM"] and r["stem"]=="STEM-08")
        sim["evidence"]={"sac_selection":{"status":"ADVISORY_SELECTED",
                                            "diagnostic":{"action":"INVESTIGATE"}}}
        result=prioritize_transversal(rows)
        self.assertEqual(result["next_primary"]["repository"],REPOS["SIM"])
        self.assertEqual(result["next_primary"]["action"],"INVESTIGATE_SIGNAL")

    def test_owner_adm_priority_consumes_matrix_without_dispatch_or_blocking_other_lines(self):
        from implementation_audit import prioritize_transversal
        rows=[derive_cell(m,i,(),{m:{}},None,None,{},A) for m in REPOS for i in range(1,9)]
        by={(r["repository"],r["stem"]):r for r in rows}
        play=by[REPOS["PLAY"],"STEM-08"]
        play["evidence"]={"sac_selection":{"status":"ADVISORY_SELECTED","diagnostic":{"action":"INVESTIGATE"}}}
        sim=by[REPOS["SIM"],"STEM-06"]
        sim["evidence"]={"candidate_recovery":{"status":"RECOVER_EXISTING"}}
        active=by[REPOS["PLUS"],"STEM-05"];active["state"]="EN_VALIDACION"
        missing=by[REPOS["PLAY"],"STEM-04"];missing["head"]=None
        closed=by[REPOS["PLAY"],"STEM-02"];closed.update(state="IMPLEMENTADO",closure_authorized=True)
        original=[dict(r) for r in rows]
        result=prioritize_transversal(rows)
        self.assertEqual(rows,original)
        self.assertEqual(result,prioritize_transversal(list(reversed(rows))))
        self.assertEqual(result["next_primary"]["action"],"INVESTIGATE_SIGNAL")
        self.assertEqual(result["primary"][1]["action"],"RECOVER_CANDIDATE")
        self.assertTrue(all(x["line"]=="ADM" for x in result["primary"]))
        self.assertTrue(any(x["line"]=="SCI" for x in result["independent"]))
        self.assertTrue(any(x["line"]=="UNI_STEM" for x in result["independent"]))
        self.assertFalse(result["independent_work_blocked"])
        self.assertFalse(result["dispatch_authorized"])
        all_rows=sum((result[k] for k in ("primary","independent","preserve_active","recover_unobserved")),[])
        self.assertEqual(len({(x["repository"],x["stem"]) for x in all_rows}),39)
        self.assertTrue(all(not x["dispatch_authorized"] for x in all_rows))
        self.assertEqual(result["preserve_active"][0]["action"],"PRESERVE_ACTIVE")
        self.assertEqual(result["recover_unobserved"][0]["action"],"RECOVER_HEAD")
        with self.assertRaises(ValueError):prioritize_transversal(rows[:-1])
        for row in rows:
            if row["repository"] in (REPOS["PLAY"],REPOS["SIM"]):
                row.update(state="IMPLEMENTADO",closure_authorized=True)
        self.assertIsNone(prioritize_transversal(rows)["next_primary"])
        self.assertTrue(prioritize_transversal(rows)["independent"])


class AdmPaceRecoveryPriorityTests(unittest.TestCase):
    def test_measurement_is_consumed_by_existing_priority_selector(self):
        from implementation_audit import prioritize_transversal
        rows=[derive_cell(m,i,(),{m:{}},None,None,{},A) for m in REPOS for i in range(1,9)]
        play=next(r for r in rows if r["repository"]==REPOS["PLAY"] and r["stem"]=="STEM-08")
        sim=next(r for r in rows if r["repository"]==REPOS["SIM"] and r["stem"]=="STEM-08")
        for evidence in (
            {"sac_selection":{"status":"MEASURE_OR_REVIEW"}},
            {"native_role_selection":{"roles":{"estudio":{"status":"MEASURE_OR_REVIEW","action":"RECOVER_EVIDENCE"}}}},
        ):
            play["evidence"]=evidence
            selected=prioritize_transversal(rows)
            self.assertEqual(selected["next_primary"]["action"],"RECOVER_PACE_EVIDENCE")
            self.assertEqual(selected["next_primary"]["repository"],REPOS["PLAY"])
            self.assertFalse(selected["dispatch_authorized"])
            self.assertTrue(selected["independent"])
        for evidence in (
            {"sac_selection":{"status":"ADVISORY_SELECTED","diagnostic":{"action":"MEASURE_AND_CONTINUE"}}},
            {"native_role_selection":{"roles":{"estudio":{"status":"ADVISORY_SELECTED","action":"MEASURE_AND_CONTINUE"}}}},
        ):
            play["evidence"]=evidence
            selected=prioritize_transversal(rows)
            self.assertEqual(selected["next_primary"]["action"],"REVIEW_NATIVE_NEXT_ACTION")
            measured=next(r for r in selected["primary"] if r["repository"]==REPOS["PLAY"] and r["stem"]=="STEM-08")
            self.assertEqual(measured["action"],"MEASURE_WITH_WORK")
            self.assertFalse(measured["dispatch_authorized"])
            self.assertEqual(selected,prioritize_transversal(list(reversed(rows))))
        play["evidence"]={"sac_selection":{"status":"MEASURE_OR_REVIEW"}}
        sim["evidence"]={"sac_selection":{"status":"ADVISORY_SELECTED","diagnostic":{"action":"INVESTIGATE"}}}
        self.assertEqual(prioritize_transversal(rows)["next_primary"]["action"],"INVESTIGATE_SIGNAL")
        sim["state"]="EN_VALIDACION"
        self.assertEqual(prioritize_transversal(rows)["next_primary"]["action"],"RECOVER_PACE_EVIDENCE")
        play["state"]="BLOQUEADO"
        self.assertNotEqual(prioritize_transversal(rows)["next_primary"]["action"],"RECOVER_PACE_EVIDENCE")


class AdmActiveProducerPriorityTests(unittest.TestCase):
    def test_pending_campaign_is_scoped_and_stale_or_failed_is_not_preserved(self):
        from implementation_audit import observation,prioritize_transversal
        from adm_evidence import WORKFLOWS
        repo=REPOS["PLAY"]
        active={"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","repository":repo,
                "checkout":A,"workflow_id":WORKFLOWS[repo],"run_id":42,"attempt":1,
                "run_status":"in_progress","action":"WAIT_EXISTING"}
        def select(value):
            obs=observation("PLAY",A,{"schema":1,"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE",
                "observed_at":"2026-12-09T12:00:00Z","members":{},
                "errors":{repo:{"status":"UNKNOWN","active_producer":value},REPOS["SIM"]:{"status":"UNKNOWN"}}},{},{},{})
            rows=[derive_cell(m,i,(),{m:{}},None,obs if m=="PLAY" else None,{},A)
                  for m in REPOS for i in range(1,9)]
            return prioritize_transversal(rows),obs
        result,obs=select(active)
        self.assertEqual(obs["kind"],"ADM_CURRENT_RUN_PENDING")
        self.assertIsNone(obs["accepted_local"])
        self.assertEqual({r["stem"] for r in result["preserve_active"]},{"STEM-05","STEM-08"})
        self.assertTrue(all(r["active_producer"]["run_id"]==42 and not r["dispatch_authorized"]
                            for r in result["preserve_active"]))
        self.assertTrue(any(r["repository"]==REPOS["SIM"] for r in result["primary"]))
        self.assertTrue(any(r["repository"]==repo and r["stem"]=="STEM-06" for r in result["primary"]))
        self.assertFalse(result["independent_work_blocked"])
        for mutation in ({"checkout":"b"*40},{"run_status":"completed"},{"run_id":True},
                         {"workflow_id":1},{"repository":REPOS["SIM"]},{"action":"RUN"}):
            with self.subTest(mutation=mutation):
                result,obs=select(active|mutation)
                self.assertIsNone(obs)
                self.assertFalse(result["preserve_active"])


class AdmCurrentObservationIdentityTests(unittest.TestCase):
    def test_current_sha_is_not_sufficient_and_sibling_damage_is_local(self):
        from implementation_audit import observation
        from copy import deepcopy
        data=SacNativeSelectionTests().capture()
        repo=REPOS["SIM"];sibling=REPOS["PLAY"]
        def read(d):return observation("SIM",A,d,{},{},{})
        self.assertEqual(read(data)["accepted_local"],0)
        for mutate in (
            lambda d:d.update(authority="NOT_AUTHORIZED"),
            lambda d:d.update(schema=2),
            lambda d:d.update(observed_at="invalid"),
            lambda d:d["errors"].update({repo:{"status":"UNKNOWN"}}),
            lambda d:d["members"][repo].update(repository=sibling),
            lambda d:d["members"][repo].update(cohort_sha256="f"*64),
            lambda d:d["members"][repo].update(accepted_ids=["not-in-cohort"]),
            lambda d:d["members"][repo]["provenance"].update(attempt=2),
            lambda d:d["members"][repo]["provenance"]["artifacts"][0].update(digest="bad"),
            lambda d:d["members"][repo].update(macro=[]),
        ):
            bad=deepcopy(data);mutate(bad)
            self.assertIsNone(read(bad))
        bad=deepcopy(data);del bad["errors"][sibling]
        bad["members"][sibling]={"checkout":A,"repository":sibling}
        self.assertEqual(read(bad)["kind"],"ADM_NATIVE_ARTIFACT")
        self.assertIsNone(observation("PLAY",A,bad,{},{},{}))

    def test_pending_requires_valid_envelope_and_unknown_error(self):
        from implementation_audit import observation
        from adm_evidence import WORKFLOWS
        from copy import deepcopy
        repo=REPOS["PLAY"];sibling=REPOS["SIM"]
        pending={"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","repository":repo,
                 "checkout":A,"workflow_id":WORKFLOWS[repo],"run_id":42,"attempt":1,
                 "run_status":"in_progress","action":"WAIT_EXISTING"}
        data={"schema":1,"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE",
              "observed_at":"2026-12-09T12:00:00Z","members":{},
              "errors":{repo:{"status":"UNKNOWN","active_producer":pending},sibling:{"status":"UNKNOWN"}}}
        def read(d):return observation("PLAY",A,d,{},{},{})
        self.assertEqual(read(data)["kind"],"ADM_CURRENT_RUN_PENDING")
        for mutate in (lambda d:d.update(authority="INVALID"),
                       lambda d:d["errors"][repo].update(status="FAILED"),
                       lambda d:d["errors"].pop(sibling),
                       lambda d:d["members"].update({repo:{"checkout":A}})):
            bad=deepcopy(data);mutate(bad)
            self.assertIsNone(read(bad))


class AdmProducerDiagnosisTests(unittest.TestCase):
    def test_exact_failed_producer_becomes_advisory_diagnosis(self):
        from adm_evidence import WORKFLOWS
        from implementation_audit import observation, prioritize_transversal

        repo=REPOS["PLAY"]
        failed={"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","repository":repo,"checkout":A,
                "workflow_id":WORKFLOWS[repo],"run_id":42,"attempt":2,"conclusion":"failure","action":"DIAGNOSE"}
        capture={"schema":1,"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","observed_at":"2026-12-10T10:00:00Z",
                 "members":{},"errors":{repo:{"status":"UNKNOWN","unsuccessful_producer":failed},
                                         REPOS["SIM"]:{"status":"UNKNOWN"}}}
        observed=observation("PLAY",A,capture,{},{},{})
        self.assertEqual(observed["kind"],"ADM_CURRENT_RUN_UNSUCCESSFUL")
        self.assertIsNone(observed["accepted_local"])
        rows=[derive_cell(m,i,(),{m:{}},None,observed if m=="PLAY" else None,{},A)
              for m in REPOS for i in range(1,9)]
        selected=prioritize_transversal(rows)
        self.assertEqual(selected["next_primary"]["action"],"DIAGNOSE_PRODUCER")
        self.assertIn("42",selected["next_primary"]["next_action"])
        self.assertFalse(selected["dispatch_authorized"])
        self.assertTrue(any(row["repository"]==REPOS["SIM"] for row in selected["primary"]))
        self.assertTrue(selected["independent"])
        target=next(row for row in rows if row["repository"]==repo and row["stem"]=="STEM-05")
        target["state"]="EN_VALIDACION"
        self.assertEqual(prioritize_transversal(rows)["preserve_active"][0]["action"],"PRESERVE_ACTIVE")
        for changes in (dict(checkout=B),dict(attempt=True),dict(repository=REPOS["SIM"]),dict(conclusion="success")):
            with self.subTest(changes=changes):
                capture["errors"][repo]["unsuccessful_producer"]=failed|changes
                self.assertIsNone(observation("PLAY",A,capture,{},{},{}))


class AdmBaselineSelectionTests(unittest.TestCase):
    def test_current_baseline_is_measure_with_work_not_recovery(self):
        from adm_evidence import publication_pace,PLAY,SIM
        from test_stem_adm_evidence import AdmEvidenceTest
        from implementation_audit import observation,prioritize_transversal,adm_sac_selection
        from copy import deepcopy
        data=AdmEvidenceTest().calendar_capture(0)
        data["pace"]=publication_pace([data],[],"AUTHENTICATED_COORDINATOR")
        for member,repo in (("PLAY",PLAY),("SIM",SIM)):
            sha=data["members"][repo]["checkout"]
            selected=adm_sac_selection(repo,sha,data)
            self.assertEqual(selected["status"],"ADVISORY_SELECTED")
            self.assertEqual(selected["action"],"MEASURE_AND_CONTINUE")
            self.assertIs(selected["baseline_only"],True)
            self.assertIsNone(selected["diagnostic"])
            obs=observation(member,sha,data,{},{},{})
            if member=="SIM":
                # Isolate the legacy baseline decision from missing independent
                # native role projections, which legitimately require recovery.
                obs["native_role_selection"]=None
            rows=[derive_cell(m,i,(),{m:{}},None,obs if m==member else None,{},sha)
                  for m in REPOS for i in range(1,9)]
            result=prioritize_transversal(rows)
            measured=next(r for r in result["primary"] if r["repository"]==repo and r["stem"]=="STEM-08")
            self.assertEqual(measured["action"],"MEASURE_WITH_WORK")
            self.assertFalse(measured["dispatch_authorized"])
            for change in ({"status":"UNKNOWN"},{"current_checkout":"b"*40},
                           {"last_observed_checkout":"b"*40},{"distinct_windows":True},
                           {"distinct_windows":1},{"current_net":0},
                           {"last_observed_at":"2027-01-01T00:00:00Z"},
                           {"native_admissions_included":True}):
                bad=deepcopy(data);bad["pace"]["member_history"][repo].update(change)
                with self.subTest(member=member,change=change):
                    self.assertEqual(adm_sac_selection(repo,sha,bad)["status"],"MEASURE_OR_REVIEW")
            bad=deepcopy(data);bad["pace"]["sac"].append({"repository":repo})
            self.assertEqual(adm_sac_selection(repo,sha,bad)["status"],"MEASURE_OR_REVIEW")


class AdmDominantCampaignContinuityTests(unittest.TestCase):
    def test_sac_priority_keeps_actions_bound_to_their_own_signals(self):
        from implementation_audit import PLAY_EVIDENCE_CAMPAIGN, prioritize_transversal

        campaign = {
            **PLAY_EVIDENCE_CAMPAIGN, "head": A, "status": "RECONCILE_HEAD",
            "authority": "ADVISORY_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH", "dispatch_authorized": False,
        }
        rows = [derive_cell(member, i, (), {member: {}}, None, None, {}, A)
                for member in REPOS for i in range(1, 9)]
        sim = next(row for row in rows if row["repository"] == REPOS["SIM"] and row["stem"] == "STEM-08")
        sim["evidence"] = {
            "sac_selection": {
                "status": "ADVISORY_SELECTED",
                "diagnostic": {"action": "INVESTIGATE", "signals": ["STALLED"]},
            },
            "native_role_selection": {
                "roles": {"simulacro": {
                    "status": "ADVISORY_SELECTED", "action": "REVERT_AND_DIAGNOSE",
                    "diagnostic": {"action": "REVERT_AND_DIAGNOSE", "signals": []},
                }},
            },
        }
        role = sim["evidence"]["native_role_selection"]["roles"]["simulacro"]
        for action, signals, expected, state in (
            ("REVERT_AND_DIAGNOSE", [], "REVIEW_SAC_CAUSAL", "TEMPORARY_REGRESSION_PRIORITY"),
            ("RECOVER_EXISTING", ["REVOCATION"], "CONTINUE_DOMINANT", "OPEN"),
            ("INVESTIGATE", ["REVOCATION"], "INVESTIGATE_SIGNAL", "TEMPORARY_REGRESSION_PRIORITY"),
        ):
            with self.subTest(action=action):
                role.update(action=action, diagnostic={"action": action, "signals": signals})
                result = prioritize_transversal(rows, campaign)
                self.assertEqual(result["next_primary"]["action"], expected)
                self.assertEqual(result["dominant_campaign"]["state"], state)
                self.assertFalse(result["dispatch_authorized"])

    def test_open_campaign_uses_commit_ancestry_instead_of_pr_base_metadata(self):
        from implementation_audit import PLAY_EVIDENCE_CAMPAIGN as pin, recover_play_evidence_campaign
        repo=REPOS["PLAY"]
        live=pin["initial_head"]
        older="b"*40
        pr={"number":pin["pr"],"state":"open","merged":False,
            "head":{"sha":live,"ref":pin["branch"],"repo":{"full_name":repo}},
            "base":{"sha":A,"ref":"main","repo":{"full_name":repo}}}
        for reported_base, merge_base, behind, expected in (
            (A, older, 6, "RECONCILE_HEAD"),
            (older, A, 0, "RECOVER_EXISTING"),
            (A, older, 0, "RECOVER_REFERENCE"),
            (A, A, True, "RECOVER_REFERENCE"),
        ):
            with self.subTest(merge_base=merge_base, behind=behind):
                responses={
                    "pulls/369":pr|{"base":pr["base"]|{"sha":reported_base}},
                    f"compare/{A}...{live}":{
                        "base_commit":{"sha":A}, "merge_base_commit":{"sha":merge_base}, "behind_by":behind,
                    },
                }
                result=recover_play_evidence_campaign(lambda repository,path: responses[path],A)
                self.assertEqual(result["status"],expected)
                self.assertFalse(result["dispatch_authorized"])

    def test_existing_pr_identity_successor_and_integrated_residual(self):
        from implementation_audit import PLAY_EVIDENCE_CAMPAIGN as pin,recover_play_evidence_campaign
        from copy import deepcopy
        repo=REPOS["PLAY"]
        p={"number":369,"state":"open","merged":False,
           "head":{"sha":pin["initial_head"],"ref":pin["branch"],"repo":{"full_name":repo}},
           "base":{"sha":A,"ref":"main","repo":{"full_name":repo}}}
        def recover(pr,head=A,ancestor=True):
            def get(repository,path):
                self.assertEqual(repository,repo)
                if path=="pulls/369":return pr
                left=path.split("/")[-1].split("...")[0]
                behind=1 if not ancestor or (left==head and head!=A) else 0
                return {"base_commit":{"sha":left},
                        "merge_base_commit":{"sha":"0"*40 if behind else left},"behind_by":behind}
            return recover_play_evidence_campaign(get,head)
        self.assertEqual(recover(p)["status"],"RECOVER_EXISTING")
        self.assertEqual(recover(p,"b"*40)["status"],"RECONCILE_HEAD")
        successor=deepcopy(p);successor["head"]["sha"]="b"*40
        self.assertEqual(recover(successor)["status"],"RECOVER_EXISTING")
        self.assertEqual(recover(successor,ancestor=False)["status"],"RECOVER_REFERENCE")
        merged=deepcopy(successor);merged.update(state="closed",merged=True,merge_commit_sha="c"*40)
        self.assertEqual(recover(merged)["status"],"CONTINUE_RESIDUAL")
        for bad in (p|{"number":370},p|{"state":"closed"},merged|{"merge_commit_sha":"invalid"}):
            self.assertEqual(recover(bad)["status"],"RECOVER_REFERENCE")
        self.assertEqual(recover(merged,ancestor=False)["status"],"RECOVER_REFERENCE")

    def test_successor_and_integration_reject_misattributed_ancestry(self):
        from implementation_audit import PLAY_EVIDENCE_CAMPAIGN as pin, recover_play_evidence_campaign
        repo = pin["repository"]
        live, integrated, unrelated = "b"*40, "c"*40, "d"*40
        pr = {
            "number": pin["pr"], "state": "open", "merged": False,
            "head": {"sha": live, "ref": pin["branch"], "repo": {"full_name": repo}},
            "base": {"ref": "main", "repo": {"full_name": repo}},
        }

        def comparison(base, behind=0):
            return {"base_commit": {"sha": base}, "merge_base_commit": {"sha": base}, "behind_by": behind}

        successor_path = f"compare/{pin['initial_head']}...{live}"
        integration_path = f"compare/{integrated}...{A}"
        for lifecycle, path in (("successor", successor_path), ("integration", integration_path)):
            for invalid in ("wrong base", "boolean distance", "float distance"):
                with self.subTest(lifecycle=lifecycle, invalid=invalid):
                    current_pr = pr if lifecycle == "successor" else {
                        **pr, "state": "closed", "merged": True, "merge_commit_sha": integrated,
                    }
                    responses = {
                        "pulls/369": current_pr,
                        successor_path: comparison(pin["initial_head"]),
                        f"compare/{A}...{live}": comparison(A),
                        integration_path: comparison(integrated),
                    }
                    if invalid == "wrong base":
                        responses[path]["base_commit"]["sha"] = unrelated
                    else:
                        responses[path]["behind_by"] = False if invalid == "boolean distance" else 0.0
                    result = recover_play_evidence_campaign(lambda _, key: responses[key], A)
                    self.assertEqual(result["status"], "RECOVER_REFERENCE")
                    self.assertFalse(result["dispatch_authorized"])

    def test_reviewed_residual_is_recovered_and_consumed_without_losing_sac_priority(self):
        from implementation_audit import PLAY_EVIDENCE_CAMPAIGN as pin, recover_play_evidence_campaign, prioritize_transversal
        repo=pin["repository"]
        integrated, successor="c"*40,"d"*40
        branch="stem/play05-dependency-snapshot-20261210"
        original={"number":369,"state":"closed","merged":True,"merge_commit_sha":integrated,
                  "head":{"sha":pin["initial_head"],"ref":pin["branch"],"repo":{"full_name":repo}},
                  "base":{"ref":"main","repo":{"full_name":repo}}}
        residual={"number":376,"state":"open","merged":False,
                  "head":{"sha":successor,"ref":branch,"repo":{"full_name":repo}},
                  "base":{"ref":"main","repo":{"full_name":repo}}}
        def compare(base,behind=0):
            return {"base_commit":{"sha":base},"merge_base_commit":{"sha":base if not behind else integrated},"behind_by":behind}
        def recover(candidate,behind=0,lineage=True,integration_behind=0):
            responses={"pulls/369":original,"pulls/376":candidate,
                       f"compare/{integrated}...{A}":compare(integrated),
                       f"compare/{integrated}...{successor}":compare(integrated) if lineage else compare(A),
                       f"compare/{A}...{successor}":compare(A,behind),
                       f"compare/{'e'*40}...{A}":compare("e"*40,integration_behind)}
            return recover_play_evidence_campaign(lambda _,path:responses[path],A)
        rows=[derive_cell(m,i,(),{m:{}},None,None,{},A) for m in REPOS for i in range(1,9)]
        sim=next(r for r in rows if r["repository"]==REPOS["SIM"] and r["stem"]=="STEM-08")
        for behind,expected in ((0,"RECOVER_EXISTING"),(3,"RECONCILE_HEAD")):
            campaign=recover(residual,behind)
            self.assertEqual(campaign["status"],"CONTINUE_RESIDUAL")
            self.assertEqual(campaign["residual"]["status"],expected)
            self.assertEqual(campaign["residual"]["head"],successor)
            report=prioritize_transversal(rows,campaign)
            self.assertEqual(report["next_primary"]["action"],"CONTINUE_DOMINANT")
            self.assertIn("#376",report["next_primary"]["next_action"])
            self.assertIn(successor,report["next_primary"]["next_action"])
            self.assertTrue(report["independent"])
            self.assertFalse(report["dispatch_authorized"])
        for candidate,lineage in ((residual|{"number":999},True),(residual,False),(residual|{"state":"closed"},True)):
            campaign=recover(candidate,lineage=lineage)
            self.assertEqual(campaign["residual"]["status"],"RECOVER_REFERENCE")
            report=prioritize_transversal(rows,campaign)
            self.assertIn("Recuperar referencia verificable",report["next_primary"]["next_action"])
            self.assertFalse(report["dispatch_authorized"])
        merged=residual|{"state":"closed","merged":True,"merge_commit_sha":"e"*40}
        campaign=recover(merged)
        self.assertEqual(campaign["residual"]["status"],"INTEGRATED")
        self.assertEqual(campaign["residual"]["merge_commit"],"e"*40)
        self.assertEqual(campaign["status"],"CONTINUE_RESIDUAL")
        report=prioritize_transversal(rows,campaign)
        self.assertIn("tras integrar #376",report["next_primary"]["next_action"])
        self.assertFalse(report["dispatch_authorized"])
        self.assertEqual(recover(merged,integration_behind=1)["residual"]["status"],"RECOVER_REFERENCE")
        self.assertEqual(recover(merged|{"merge_commit_sha":"invalid"})["residual"]["status"],"RECOVER_REFERENCE")
        sim["evidence"]={"sac_selection":{"status":"ADVISORY_SELECTED","diagnostic":{"action":"INVESTIGATE","signals":["REVOCATION"]}}}
        report=prioritize_transversal(rows,campaign)
        self.assertEqual(report["next_primary"]["action"],"INVESTIGATE_SIGNAL")
        self.assertEqual(report["dominant_campaign"]["state"],"TEMPORARY_REGRESSION_PRIORITY")
        self.assertEqual(report["dominant_campaign"]["residual"]["head"],successor)
        self.assertTrue(report["independent"])
        self.assertFalse(report["dispatch_authorized"])

    def test_dominant_residual_persists_without_hiding_regression_or_independent_work(self):
        from implementation_audit import PLAY_EVIDENCE_CAMPAIGN as pin,prioritize_transversal
        rows=[derive_cell(m,i,(),{m:{}},None,None,{},A) for m in REPOS for i in range(1,9)]
        target=next(r for r in rows if r["repository"]==REPOS["PLAY"] and r["stem"]=="STEM-05")
        sim=next(r for r in rows if r["repository"]==REPOS["SIM"] and r["stem"]=="STEM-08")
        sim["evidence"]={"sac_selection":{"status":"ADVISORY_SELECTED","diagnostic":{"action":"INVESTIGATE","signals":["STALLED"]}}}
        campaign={**pin,"head":A,"authority":"ADVISORY_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH","dispatch_authorized":False}
        for status in ("RECOVER_REFERENCE","RECOVER_EXISTING","RECONCILE_HEAD","CONTINUE_RESIDUAL"):
            report=prioritize_transversal(rows,campaign|{"status":status})
            self.assertEqual(report["next_primary"]["action"],"CONTINUE_DOMINANT")
            self.assertEqual(report["next_primary"]["stem"],"STEM-05")
            self.assertEqual(report["dominant_campaign"]["state"],"OPEN")
            self.assertTrue(report["independent"])
            self.assertFalse(report["dispatch_authorized"])
        campaign["status"]="CONTINUE_RESIDUAL"
        sim["evidence"]["sac_selection"]["diagnostic"]["signals"]=["REVOCATION"]
        report=prioritize_transversal(rows,campaign)
        self.assertEqual(report["next_primary"]["action"],"INVESTIGATE_SIGNAL")
        self.assertEqual(report["dominant_campaign"]["state"],"TEMPORARY_REGRESSION_PRIORITY")
        sim["evidence"]={}
        target["state"]="BLOQUEADO"
        self.assertEqual(prioritize_transversal(rows,campaign)["dominant_campaign"]["state"],"BLOCKER_REVIEW_REQUIRED")
        target.update(state="IMPLEMENTADO",closure_authorized=True)
        self.assertIsNone(prioritize_transversal(rows,campaign)["dominant_campaign"])
        target.update(state="PARCIAL",closure_authorized=False)
        self.assertIsNone(prioritize_transversal(rows,campaign|{"head":"b"*40})["dominant_campaign"])


class ReconciliationTests(unittest.TestCase):
    def test_complete_inventory_without_cross_branch_credit(self):
        import implementation_audit as audit
        rows = [derive_cell(m, n, (), {}, None, None, {}, A)
                for m in REPOS for n in range(1, 16)]
        self.assertEqual(audit.summarize_matrix(rows)["total"], 75)
        with self.assertRaises(ValueError):
            audit.summarize_matrix(rows[:-1]+[rows[0]])
        with self.assertRaises(ValueError):
            audit.summarize_matrix(rows[:-1])
        for index, field, value in ((0, "state", "INVENTADO"), (0, "repository", "c2melendez/otro")):
            bad = [dict(x) for x in rows]
            bad[index][field] = value
            with self.assertRaises(ValueError):
                audit.summarize_matrix(bad)
        summary = audit.summarize_matrix(rows)
        self.assertEqual((summary["base_total"], summary["extended_total"]), (40, 35))
        self.assertFalse(any(x["closure_authorized"] for x in rows))
        witness = {p: A for p in audit.EXTENDED_SCOPE["AP"][0][1]}
        for key, expected in (("AP", "NO_VERIFICADO"), ("UNI", "PARCIAL")):
            cell = derive_cell("AP", 9, (), {key: witness}, None, None, {}, A)
            self.assertEqual(cell["state"], expected)
            self.assertFalse(cell["closure_authorized"])

    def test_identity_is_scoped_and_does_not_promote(self):
        import implementation_audit as audit
        import json
        rows = [derive_cell(m, n, (), {}, None, None, {}, A)
                for m in REPOS for n in range(1, 16)]
        trees = {"AP": {audit.ROOT+"v2.2/PROMPT_"+k+".md": v
                        for k, v in audit.PROFILE_BLOBS.items()}}
        for m, entry in audit.PROFILE_ENTRIES.items():
            trees[m] = {SCI_PROMPT if m in ("LITE", "PLUS") else PROMPT: entry}
        heads = dict.fromkeys(trees, A)
        branches = dict.fromkeys(trees, "main")
        branches["UNI"] = "curriculum/mm110"
        branches["LITE"] = branches["PLUS"] = "qa/syntax-audit-in625-a1"
        native = {"repository": REPOS["PLAY"], "schema": 1,
                  "authority": "STEM_V22_COORDINATION_OBSERVATION_ONLY_NO_PASS",
                  "cells": [{"mechanism": f"STEM-{i:02d}", "estado_legacy": "IMPLEMENTADO",
                             "estado_vigencia": "VIGENTE"} for i in range(1, 16)]}
        source = blob(json.dumps(native))
        trees["PLAY"][audit.NATIVE_ADM] = source["sha"]
        reads = []
        def get(repo, path):
            reads.append((repo, path))
            return source
        def check():
            return audit.reconcile_profiles(get, heads, branches, trees, rows)["members"]
        result = check()
        self.assertEqual(reads, [(REPOS["PLAY"], "contents/"+audit.NATIVE_ADM+"?ref="+A)])
        self.assertEqual(result["PLAY"]["count"], 15)
        self.assertEqual(sum("native_observation" in c for c in rows), 15)
        self.assertFalse(any(c["closure_authorized"] for c in rows))
        self.assertTrue(all(v["identity"] == "MATCHED" for v in result.values()))
        self.assertEqual(result["UNI"]["entry_blob"], "0e3f6fa65c290a9e2452acc4fc1642d6ee89f691")
        self.assertEqual(result["UNI"]["consumer_basis"], "3f0c0183a28bd8d76448b53004fa262cc0bd661f")
        self.assertEqual(result["UNI"]["master_basis"], "8aff410afff5af46d06b8ad1d13fecd74741c6f0")
        for wrong, affected in [(["UNI"], {"UNI"}), (["PLAY"], {"PLAY"}),
                                (["LITE", "PLUS"], {"LITE", "PLUS"}), (["AP"], set(result))]:
            saved = branches.copy()
            branches.update(dict.fromkeys(wrong, "other"))
            observed = check()
            self.assertEqual({m for m, item in observed.items() if item["identity"] != "MATCHED"}, affected)
            if "PLAY" in affected:
                self.assertFalse(any("native_observation" in c for c in rows))
            branches.update(saved)
        adm = audit.ROOT+"v2.2/PROMPT_ADM.md"
        trees["AP"][adm] = B
        self.assertEqual({m for m, item in check().items() if item["identity"] != "MATCHED"}, {"PLAY", "SIM"})
        trees["AP"][adm] = audit.PROFILE_BLOBS["ADM"]
        trees["AP"][audit.ROOT+"v2.2/PROMPT_UNI.md"] = B
        trees["PLAY"][audit.NATIVE_ADM] = B
        result = check()
        self.assertEqual(result["PLAY"]["native"], "REVIEW_REQUIRED")
        self.assertFalse(any("native_observation" in c for c in rows))
        self.assertEqual([m for m,v in result.items() if v["identity"] != "MATCHED"], ["UNI"])
        native["cells"][-1] = native["cells"][0]
        with self.assertRaises(ValueError):
            audit.native_observations("PLAY", "main", native)

    def test_science_member_and_branch_are_not_interchangeable(self):
        import implementation_audit as audit
        cells = {f"SL-{n:02d}": {"mechanism": f"STEM-{n:02d}", "state": "NO_VERIFICADO"}
                 for n in range(1, 16)}
        series = {"product": REPOS["LITE"], "cells": cells,
                  "authority": "STEM_EXECUTOR_OBSERVATION_ONLY_NO_PASS_NO_REUSE"}
        doc = {"repository": REPOS["LITE"], "canonical_branch": "qa/branch",
               "schema_version": 1, "v2_reconciliation": {"stem_sci_cells_20261218": series}}
        self.assertEqual(len(audit.native_observations("LITE", "qa/branch", doc)), 15)
        for member, branch in (("PLUS", "qa/branch"), ("LITE", "main")):
            with self.assertRaises(ValueError):
                audit.native_observations(member, branch, doc)
        cells["SL-01"] = cells["SL-02"]
        with self.assertRaises(ValueError):
            audit.native_observations("LITE", "qa/branch", doc)
        with self.assertRaises(ValueError):
            audit.unique_fields([("SL-01", 1), ("SL-01", 2)])


def adm_current_fixture(member):
    import json
    import implementation_audit as audit
    pin = audit.ADM_CURRENT_REVIEW[member]
    cells = [{"mechanism": f"STEM-{n:02d}", "instrument": f"instrument-{n}",
              "consumer": f"consumer-{n}", "evidence": "native", "estado_legacy": "IMPLEMENTADO",
              "estado_vigencia": "VIGENTE", "gap": "residual", "next_action": "next",
              "receipts": {"receipt": n}} for n in range(1, 16)]
    block = {
        "authority": "OBSERVATION_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
        "closure_commit": pin["closure_commit"], "observed_head": pin["source_head"],
        "ci": json.dumps({"ci_run": pin["source_ci_run"], "conclusion": "success"}),
        "pages": json.dumps({"pages_run": pin["source_pages_run"], "conclusion": "success",
                             "revision_docente_served": pin["source_head"]}),
        "local_e1": {"checkout": pin["source_head"], "commands": [{"cmd": "native", "exit": 0}]},
        "cells": {f"STEM-{n:02d}": {"estado_legacy_previo": "IMPLEMENTADO",
                    "estado_vigencia_previo": "VIGENTE", "decision": "IMPLEMENTADO — VIGENTE",
                    "basis": "NO_INSTRUMENT_CHANGE_SINCE_CLOSURE", "changed_instruments": [],
                    "residual": "residual", "next_action": "next"} for n in range(1, 16)},
        "counts": {"V": 15, "N": 0, "U": 0, "P": 0,
                   "base_01_08": "8/8", "extension_09_15": "7/7"},
        "coordinator_gap": "reader adaptation pending",
    }
    matrix = {"schema": 1, "repository": audit.REPOS[member],
              "authority": "STEM_V22_COORDINATION_OBSERVATION_ONLY_NO_PASS",
              "cells": cells, "stem_revalidation_20261223": block}
    return matrix, pin


class AdmSuccessorHeadTests(unittest.TestCase):
    def setup_member(self, member, sha=B):
        import implementation_audit as audit
        from runner_evidence import WORKFLOWS
        base = audit.ADM_CURRENT_REVIEW[member]
        repo = audit.REPOS[member]
        tree = {p: blobs[-1] for p, blobs in audit.ADM_INSTRUMENTS[member]["blobs"].items()}
        tree[audit.ADM_MATRIX] = base["matrix_blob"]
        run = {"head_sha": sha, "status": "completed", "conclusion": "success", "run_attempt": 1}
        api = {
            f"compare/{base['head']}...{sha}": {"status": "ahead", "behind_by": 0,
                                               "merge_base_commit": {"sha": base["head"]}},
            f"actions/workflows/{WORKFLOWS[repo]}/runs?head_sha={sha}&event=push&branch=main&per_page=50":
                {"workflow_runs": [run | {"id": 70}]},
            f"actions/workflows/{base['pages_workflow']}/runs?head_sha={sha}&event=workflow_run&branch=main&per_page=50":
                {"workflow_runs": [run | {"id": 80}, run | {"id": 90, "conclusion": "failure"}]},
            "actions/runs/70/attempts/1/jobs?per_page=100": {"jobs": [{"id": 71, "name": base["job"]}]},
            f"actions/runs/70/artifacts?name={base['artifact']}&per_page=100":
                {"artifacts": [{"id": 72, "digest": "sha256:" + "d" * 64}]},
        }
        return audit, base, tree, api

    def pin(self, audit, member, tree, api, sha=B):
        return audit.adm_successor_pin(member, {member: sha}, {member: tree}, lambda _, path: api[path])

    def test_unchanged_instruments_select_the_successor_own_receipts(self):
        for member in ("PLAY", "SIM"):
            with self.subTest(member=member):
                audit, base, tree, api = self.setup_member(member)
                pin = self.pin(audit, member, tree, api)
                self.assertEqual((pin["head"], pin["base_head"], pin["ci_run"], pin["job_id"],
                                  pin["artifact_id"], pin["pages_run"], pin["changed"]),
                                 (B, base["head"], 70, 71, 72, 80, {}))
                self.assertEqual(set(audit.ADM_INSTRUMENTS[member]["cells"]), set(range(1, 16)))

    def test_changed_or_missing_instrument_blocks_only_its_cells(self):
        for member, path in (("PLAY", "scripts/qa_m0.py"), ("SIM", "scripts/qa-module.mjs")):
            for value in (A, None):
                with self.subTest(member=member, value=value):
                    audit, _, tree, api = self.setup_member(member)
                    tree[path] = value
                    cells = audit.ADM_INSTRUMENTS[member]["cells"]
                    expected = {n for n, paths in cells.items() if path in paths}
                    changed = self.pin(audit, member, tree, api)["changed"]
                    self.assertEqual(set(changed), expected)
                    self.assertTrue(0 < len(expected) < 15)

    def test_matrix_drift_is_not_a_successor_and_bad_provenance_fails_closed(self):
        import copy
        audit, base, tree, api = self.setup_member("PLAY")
        self.assertIsNone(self.pin(audit, "PLAY", tree | {audit.ADM_MATRIX: A}, api))
        compare = f"compare/{base['head']}...{B}"
        mutations = [
            lambda a: a[compare].update(status="diverged"),
            lambda a: a[compare].update(behind_by=1),
            lambda a: a[compare]["merge_base_commit"].update(sha=A),
        ]
        for key in list(api):
            if "runs?head_sha" in key:
                mutations.append(lambda a, k=key: a[k].update(workflow_runs=[]))
                mutations.append(lambda a, k=key: [r.update(run_attempt=2) for r in a[k]["workflow_runs"]])
            if "/jobs?" in key:
                mutations.append(lambda a, k=key: a[k].update(jobs=[]))
            if "/artifacts?" in key:
                mutations.append(lambda a, k=key: a[k].update(artifacts=[]))
        for mutate in mutations:
            bad = copy.deepcopy(api)
            mutate(bad)
            with self.assertRaises(ValueError):
                self.pin(audit, "PLAY", tree, bad)


class AdmPartialMatrixSuccessorTests(unittest.TestCase):
    """Owner correction of 2026-12-23: STEM-03/05 declared PARCIAL."""

    def partial_fixture(self, member):
        import implementation_audit as audit
        matrix, base = adm_current_fixture(member)
        pin = base | audit.ADM_PARTIAL_SUCCESSOR[member]
        block = matrix["stem_revalidation_20261223"]
        for n in pin["partial"]:
            matrix["cells"][n - 1]["estado_vigencia"] = "PARCIAL"
            block["cells"][f"STEM-{n:02d}"]["decision"] = "PARCIAL"
        block["counts"] = {"V": 13, "N": 0, "U": 0, "P": 2,
                           "base_01_08": "6/8", "extension_09_15": "7/7"}
        return audit, matrix, base, pin

    def test_only_the_reviewed_partial_shape_is_accepted(self):
        import copy
        for member in ("PLAY", "SIM"):
            with self.subTest(member=member):
                audit, matrix, base, pin = self.partial_fixture(member)
                audit.adm_identity(member, matrix, pin["matrix_blob"], pin)
                with self.assertRaises(ValueError):  # old blob cannot carry the new shape
                    audit.adm_identity(member, matrix, base["matrix_blob"], base)
                for mutate in (
                    lambda m: m["cells"][2].update(estado_vigencia="VIGENTE"),
                    lambda m: m["cells"][0].update(estado_vigencia="PARCIAL"),
                    lambda m: m["stem_revalidation_20261223"]["cells"]["STEM-05"].update(
                        decision="IMPLEMENTADO — VIGENTE"),
                    lambda m: m["stem_revalidation_20261223"]["counts"].update(V=15, P=0),
                ):
                    bad = copy.deepcopy(matrix)
                    mutate(bad)
                    with self.assertRaises(ValueError):
                        audit.adm_identity(member, bad, pin["matrix_blob"], pin)

    def test_successor_selects_partial_cells_and_keeps_receipt_inputs(self):
        helper = AdmSuccessorHeadTests()
        for member in ("PLAY", "SIM"):
            with self.subTest(member=member):
                audit, base, tree, api = helper.setup_member(member)
                successor = audit.ADM_PARTIAL_SUCCESSOR[member]
                corrected = tree | {audit.ADM_MATRIX: successor["matrix_blob"]}
                pin = helper.pin(audit, member, corrected, api)
                self.assertEqual((pin["matrix_blob"], pin["partial"], pin["base_head"]),
                                 (successor["matrix_blob"], (3, 5), base["head"]))
                self.assertNotIn("partial", helper.pin(audit, member, tree, api))
                self.assertEqual(audit.adm_input_identity(corrected), audit.adm_input_identity(tree))
                self.assertNotEqual(audit.adm_input_identity(tree | {audit.ADM_MATRIX: A}),
                                    audit.adm_input_identity(tree))


class CurrentAdmReviewTests(unittest.TestCase):
    def test_exact_pin_and_complete_15_cell_revalidation(self):
        import copy
        import implementation_audit as audit
        for member in ("PLAY", "SIM"):
            with self.subTest(member=member):
                matrix, pin = adm_current_fixture(member)
                audit.adm_identity(member, matrix, pin["matrix_blob"], pin)
                self.assertIs(audit.adm_current_pin(member, {member: pin["head"]},
                              {member: {audit.ADM_MATRIX: pin["matrix_blob"]}}), pin)
                self.assertIsNone(audit.adm_current_pin(member, {member: B},
                              {member: {audit.ADM_MATRIX: pin["matrix_blob"]}}))
                self.assertIsNone(audit.adm_current_pin(member, {member: pin["head"]},
                              {member: {audit.ADM_MATRIX: B}}))
                with self.assertRaises(ValueError):
                    audit.adm_identity(member, matrix, B, pin)
                for mutate in (
                    lambda m: m.update(cells=m["cells"][:-1]),
                    lambda m: m.update(cells=m["cells"][:-1] + [m["cells"][0]]),
                    lambda m: m["cells"][0].update(estado_legacy="PARCIAL"),
                    lambda m: m["cells"][0].update(estado_vigencia="PENDIENTE"),
                    lambda m: m["cells"][0].update(instrument=""),
                    lambda m: m["cells"][0].update(receipts={}),
                    lambda m: m.update(repository=audit.REPOS["SIM" if member == "PLAY" else "PLAY"]),
                    lambda m: m["stem_revalidation_20261223"]["counts"].update(V=14),
                    lambda m: m["stem_revalidation_20261223"].update(observed_head=B),
                    lambda m: m["stem_revalidation_20261223"]["cells"]["STEM-15"].update(
                        decision="IMPLEMENTADO"),
                    lambda m: m["stem_revalidation_20261223"].update(ci='{"ci_run": 1, "conclusion": "success"}'),
                    lambda m: m["stem_revalidation_20261223"]["local_e1"]["commands"][0].update(exit=1),
                    lambda m: m["stem_revalidation_20261223"].update(coordinator_gap=""),
                ):
                    bad = copy.deepcopy(matrix)
                    mutate(bad)
                    with self.assertRaises(ValueError):
                        audit.adm_identity(member, bad, pin["matrix_blob"], pin)

    def test_matrix_only_successor_and_exact_receipts(self):
        import copy
        import implementation_audit as audit
        for member in ("PLAY", "SIM"):
            with self.subTest(member=member):
                _, pin = adm_current_fixture(member)
                comparison = {"status": "ahead", "ahead_by": 1, "behind_by": 0,
                              "base_commit": {"sha": pin["source_head"]},
                              "merge_base_commit": {"sha": pin["source_head"]},
                              "files": [{"filename": audit.ADM_MATRIX, "status": "modified"}]}
                audit.adm_matrix_only(comparison, pin)
                proof = audit.adm_proof(pin)
                self.assertTrue(audit.adm_proof_matches(pin, proof))
                for mutate in (
                    lambda c: c.update(files=c["files"] + [{"filename": "data/x.js", "status": "modified"}]),
                    lambda c: c.update(behind_by=1), lambda c: c.update(ahead_by=2),
                    lambda c: c["base_commit"].update(sha=B),
                    lambda c: c["merge_base_commit"].update(sha=B),
                    lambda c: c.update(files=[{"filename": "qa/other.json", "status": "modified"}]),
                ):
                    bad = copy.deepcopy(comparison)
                    mutate(bad)
                    with self.assertRaises(ValueError):
                        audit.adm_matrix_only(bad, pin)
                for field in ("checkout", "run_id", "job_id", "artifact_id", "digest"):
                    bad = dict(proof)
                    bad[field] = B if field == "checkout" else 1 if field != "digest" else "sha256:" + B
                    self.assertFalse(audit.adm_proof_matches(pin, bad))
                pages = {"id": pin["pages_run"], "workflow_id": pin["pages_workflow"],
                         "event": "workflow_run", "head_sha": pin["head"], "head_branch": "main",
                         "status": "completed", "conclusion": "success", "run_attempt": 1,
                         "repository": {"full_name": audit.REPOS[member]}}
                audit.adm_pages_proof(audit.REPOS[member], pages, pin)
                for field, value in (("id", 1), ("workflow_id", 1), ("event", "push"),
                                     ("head_sha", B), ("head_branch", "other"),
                                     ("conclusion", "failure"), ("run_attempt", 2)):
                    bad = copy.deepcopy(pages)
                    bad[field] = value
                    with self.assertRaises(ValueError):
                        audit.adm_pages_proof(audit.REPOS[member], bad, pin)

    def test_current_checks_bind_checkout_and_account_for_isolated_queue_error(self):
        import implementation_audit as audit
        matrix, pin = adm_current_fixture("PLAY")
        digest = "d" * 64
        rows = [{"id": f"item-{n}", "status": "VERIFIED", "content_sha256": digest,
                 "observation_sha256": digest} for n in range(450)]
        graph = {"checkout_status": "CI_CHECKOUT_MATCH", "checkout": pin["head"],
                 "individual_b_recheck": {"records": rows}}
        result = audit.adm_check("PLAY", 5, matrix, {"criterion_dependency_evidence": graph}, pin)
        self.assertEqual(result["observations"], 450)
        stale = {"criterion_dependency_evidence": {**graph, "checkout": audit.ADM_REVIEW["PLAY"][0]}}
        with self.assertRaises(ValueError):
            audit.adm_check("PLAY", 5, matrix, stale, pin)
        with self.assertRaises(ValueError):
            audit.adm_check("PLAY", 5, matrix, {"criterion_dependency_evidence": graph})
        queue = {"continuity": {"checkout": pin["head"], "queue_checked": True,
                               "registered": 14, "results": [{} for _ in range(13)],
                               "errors": [{"block_id": "ESPANOL-01",
                                           "reason": "Pages identity mismatch"}]}}
        result = audit.adm_check("PLAY", 6, matrix, queue, pin, allow_isolated_errors=True)
        self.assertEqual((result["registered"], result["results"]), (14, 13))
        self.assertEqual(result["isolated_errors"][0]["block_id"], "ESPANOL-01")
        with self.assertRaises(ValueError):
            audit.adm_check("PLAY", 6, matrix, queue, pin)
        for mutate in (
            lambda q: q["continuity"]["errors"][0].update(reason=""),
            lambda q: q["continuity"]["results"].pop(),
            lambda q: q["continuity"].update(queue_checked=False),
            lambda q: q["continuity"].update(registered=15),
        ):
            import copy
            bad = copy.deepcopy(queue)
            mutate(bad)
            with self.assertRaises(ValueError):
                audit.adm_check("PLAY", 6, matrix, bad, pin, allow_isolated_errors=True)
        result = audit.adm_check("PLAY", 9, matrix, {}, pin)
        self.assertEqual(result["pages_run"], pin["pages_run"])
        self.assertEqual(result["pages_checkout"], pin["head"])
        self.assertEqual(result["new_pass"], 0)


class CurrentContractTests(unittest.TestCase):
    def setUp(self):
        import implementation_audit as m
        self.m = m
        self.branches = dict(AP="main", UNI="curriculum/mm110", PLAY="main", SIM="main",
                             LITE="qa/syntax-audit-in625-a1", PLUS="qa/syntax-audit-in625-a1")
        self.coord = dict(m.CURRENT_DEPENDENCIES)
        self.coord[m.CURRENT_CUT] = m.CURRENT_CUT_BLOB
        for name, digest in m.PROFILE_BLOBS.items():
            self.coord[m.ROOT + "v2.2/PROMPT_" + name + ".md"] = digest

    def inputs(self, member):
        m = self.m
        entry = SCI_PROMPT if member in ("LITE", "PLUS") else PROMPT
        tree = dict.fromkeys(m.LOCAL_AUTHORITY[member], A)
        tree.update(m.CURRENT_LOCAL[member])
        tree[entry] = m.CURRENT_ENTRIES[member]
        return tree, {"entry": entry, "entry_blob": tree[entry]}

    def check(self, member, tree=None, coord=None):
        original, policy = self.inputs(member)
        return self.m.current_authorities(member, original if tree is None else tree,
                                          self.coord if coord is None else coord,
                                          self.m.CURRENT_DEPENDENCIES, policy, self.branches)

    def test_native_authority_and_continuity_are_mandatory_per_role(self):
        for member in self.branches:
            with self.subTest(member=member):
                tree, policy = self.inputs(member)
                self.assertIn(MASTER, self.check(member))
                for path in self.m.CURRENT_LOCAL[member]:
                    with self.assertRaises(ValueError):
                        self.check(member, {**tree, path: B})
                for path in self.m.LOCAL_AUTHORITY[member]:
                    with self.assertRaises(ValueError):
                        self.check(member, {p: v for p, v in tree.items() if p != path})
                with self.assertRaises(ValueError):
                    self.check(member, {**tree, policy["entry"]: A})

    def test_profile_impact_is_local_and_diagnostics_are_shared(self):
        for path, affected in (
            (MASTER, self.branches), (PACE, self.branches), (PAIR, ("AP", "PLAY", "SIM")),
            (self.m.ROOT+"v2.2/PROMPT_SCI.md", ("AP", "LITE", "PLUS")),
            (self.m.ROOT+"v2.2/PROMPT_ADM.md", ("AP", "PLAY", "SIM")),
            (self.m.ROOT+"v2.2/PROMPT_UNI.md", ("AP", "PLAY", "SIM", "UNI")),
        ):
            for member in self.branches:
                with self.subTest(member=member, path=path):
                    changed = dict(self.coord, **{path: A})
                    if member in affected:
                        with self.assertRaises(ValueError):
                            self.check(member, coord=changed)
                    else:
                        self.assertEqual(self.check(member), self.check(member, coord=changed))

    def test_no_branch_or_product_substitution(self):
        self.branches["LITE"] = "main"
        self.branches["UNI"] = "main"
        for member in ("LITE", "PLUS", "UNI"):
            with self.assertRaises(ValueError):
                self.check(member)
        with self.assertRaises(ValueError):
            self.check("PLAY", self.inputs("SIM")[0])
        self.check("AP")

    def test_coordinator_review_preserves_prior_and_cannot_close_a_cell(self):
        m = self.m
        tree, policy = self.inputs("AP")
        tree.update(self.coord)
        policy["content_compatible"] = True
        policy["links"] = {p: dict(revision=B, blob=tree[p], same_content_as_main=True,
                                  revision_ancestor_of_main=True, status="COMPATIBLE_CONTENT")
                           for p in (MASTER, PACE)}
        prior = {"status": "REVIEW_REQUIRED", "role": m.ROLES["AP"],
                 "license": m.license_scope(tree, {}),
                 "reason": "canonical contract changed; review compatibility"}
        def reconcile(ancestor):
            out = {"AP": dict(prior)}
            m.reconcile_contracts(lambda *_: {"merge_base_commit": {"sha": ancestor}},
                                  {"AP": B}, self.branches, {"AP": tree}, m.CURRENT_DEPENDENCIES,
                                  {"AP": policy}, out)
            return out["AP"]
        with patch.object(m, "read_text", return_value=("", tree[PROMPT])):
            result = reconcile(m.CURRENT_COORDINATOR)
            self.assertEqual("INTEROPERABILITY_VERIFIED", result["status"])
            self.assertEqual(prior, result["historical_review"])
            for key in ("closure_authorized", "product_pass", "reuse_authorized",
                        "dispatch_authorized", "publication_authorized"):
                self.assertIs(False, result[key])
            self.assertEqual("REVIEW_REQUIRED", reconcile(A)["status"])
            prior["license"]["redistribution_authorized"] = True
            self.assertEqual("REVIEW_REQUIRED", reconcile(m.CURRENT_COORDINATOR)["status"])


class AdmReceiptReviewTests(unittest.TestCase):
    def test_archive_requires_producer_and_actual_reviewed_bytes(self):
        import implementation_audit as audit
        raw = b"reviewed"
        sha = hashlib.sha256(raw).hexdigest()
        pin = (1, 2, 3, "native", sha)
        artifact = dict(id=3, name="native", expired=False, digest="sha256:"+sha,
                        workflow_run=dict(id=1, head_sha=A))
        job = dict(id=2, run_id=1, head_sha=A, status="completed", conclusion="success")
        def read(data=raw):
            return audit.adm_reviewed_archive(
                lambda repo, path: {"actions/artifacts/3": artifact, "actions/jobs/2": job}[path],
                lambda repo, path: data, REPOS["PLAY"], A, pin)
        self.assertEqual(read()["artifact"], 3)
        with self.assertRaises(ValueError):
            read(b"changed")
        for row, changes in ((artifact, dict(expired=True)), (job, dict(head_sha=B)),
                             (job, dict(conclusion="failure")), (job, dict(run_id=4))):
            with patch.dict(row, changes), self.assertRaises(ValueError):
                read()

    def test_scope_and_isolation_without_new_closure(self):
        import implementation_audit as audit
        heads = {m: p["checkout"] for m,p in audit.ADM_DEC23.items()}
        trees = {m: {PROMPT: audit.PROFILE_ENTRIES[m]} for m in heads}
        cells = [dict(repository=REPOS[m], head=heads[m], stem=f"STEM-{n:02}", state="PARCIAL")
                 for m in heads for n in range(1,6)]
        def review(*args):
            if args[-1] == audit.ADM_DEC23["SIM"]["index"]:
                raise ValueError("expired")
            return {"artifact": args[-1][2]}
        with patch.object(audit, "adm_reviewed_archive", review):
            audit.annotate_adm_receipts(cells, heads, trees, None, None)
            self.assertEqual([c.get("adm_receipt_review", {}).get("status") for c in cells],
                ["EXACT_CHECKOUT", None, "PR_EVIDENCE_ONLY", "EXACT_CHECKOUT", "EXACT_CHECKOUT",
                 "REVIEW", None, "PR_EVIDENCE_ONLY", "EXACT_CHECKOUT", "REVIEW"])
            self.assertTrue(all(c["state"]=="PARCIAL" and not c.get("adm_receipt_review",{}).get("closure_authorized")
                                for c in cells))
            trees["PLAY"][PROMPT] = B
            audit.annotate_adm_receipts(cells, heads, trees, None, None)
            self.assertEqual(cells[0]["adm_receipt_review"]["status"], "HISTORICAL_ONLY")

    def test_only_review_documents_are_excluded_from_input_comparison(self):
        from implementation_audit import adm_input_identity
        t = {"qa/certification/criterion-impact.mjs": A, "qa/stem/STEM-05.md": B}
        self.assertEqual(adm_input_identity(t), adm_input_identity(t | {"qa/stem/STEM-05.md": A}))
        for path in ("qa/certification/criterion-impact.mjs", "qa/stem/arithmetic-pilot.json", PROMPT):
            self.assertNotEqual(adm_input_identity(t), adm_input_identity(t | {path: B}))


class AdmDecemberReceiptTests(unittest.TestCase):
    def test_successor_preserves_all_instrument_checks(self):
        helper = AdmSuccessorHeadTests()
        for member in ("PLAY", "SIM"):
            audit, base, tree, api = helper.setup_member(member)
            tree[audit.ADM_MATRIX] = audit.ADM_DEC26[member]["matrix_blob"]
            path = audit.ADM_INSTRUMENTS[member]["cells"][1][0]
            tree[path] = A
            pin = helper.pin(audit, member, tree, api)
            self.assertEqual((3, 5), pin["partial"])
            self.assertIn(path, pin["changed"][1])
            self.assertIsNone(helper.pin(audit, member, tree | {audit.ADM_MATRIX: A}, api))

    def test_local_decisions_are_not_transferred_to_successors(self):
        import json
        for member in ("PLAY", "SIM"):
            audit, matrix, _, _ = AdmPartialMatrixSuccessorTests().partial_fixture(member)
            cut = audit.ADM_DEC26[member]
            sha = cut["checkout"]
            raw = blob(json.dumps(matrix))
            trees = {member: {audit.ADM_MATRIX: raw["sha"]}}
            def get(repo, path):
                if path.startswith("contents/"):
                    return raw
                return dict(id=int(path.split("/")[-1]), head_sha=sha, head_branch="main",
                            event="push", repository={"full_name": repo}, run_attempt=1,
                            status="completed", conclusion="success")
            with patch.dict(cut, matrix_blob=raw["sha"]), patch.object(
                    audit, "adm_reviewed_archive", side_effect=lambda *args: {}) as check:
                def observe(head):
                    return audit.adm_matrix_observation(member, {member: head}, trees, get, None)
                result = observe(sha)
                self.assertEqual("EXACT_CHECKOUT", result["archive_scope"])
                self.assertEqual(15, len(result["rows"]))
                self.assertEqual(["STEM-03", "STEM-05"], [
                    k for k, v in result["rows"].items() if v["local_vigence"] == "PARCIAL"])
                self.assertFalse(result["closure_authorized"])
                self.assertEqual(len(cut["archives"]), check.call_count)
                self.assertEqual("HISTORICAL_ONLY", observe(B)["archive_scope"])
                check.side_effect = ValueError("digest")
                self.assertTrue(all("review" in x for x in observe(sha)["receipts"].values()))
                trees[member][audit.ADM_MATRIX] = A
                with self.assertRaises(ValueError):
                    observe(sha)


class Adm01ConsumerScopeTests(unittest.TestCase):
    def test_exact_successor_is_only_for_01(self):
        helper = AdmSuccessorHeadTests()
        for member in ("PLAY", "SIM"):
            audit, _, tree, api = helper.setup_member(member)
            tree.update(audit.ADM01_INPUTS[member])
            pin = helper.pin(audit, member, tree, api)
            self.assertNotIn(1, pin["changed"])
            self.assertIn(2, pin["changed"])
            self.assertEqual((3, 5), pin["partial"])
            self.assertFalse(audit.adm_instrument_delta(member, 1, tree | {"unrelated.md": B}))
            for path in audit.ADM01_INPUTS[member]:
                if path == audit.ADM_MATRIX:
                    self.assertIsNone(helper.pin(audit, member, tree | {path: B}, api))
                else:
                    self.assertEqual([path], audit.adm_instrument_delta(member, 1, tree | {path: B}))
                    self.assertEqual([path], audit.adm_instrument_delta(
                        member, 1, {p: v for p, v in tree.items() if p != path}))

    def test_runner_authority_is_conditional_on_full_sim_scope(self):
        helper = CurrentContractTests()
        helper.setUp()
        tree, _ = helper.inputs("SIM")
        tree.update(helper.m.ADM01_INPUTS["SIM"])
        self.assertIn(MASTER, helper.check("SIM", tree))
        for path in ("scripts/qa-module.mjs", "tests/qa-module.test.js", helper.m.ADM_MATRIX,
                     ".github/workflows/deploy.yml", "scripts/phuma-pair-baseline.mjs"):
            with self.assertRaises(ValueError):
                helper.check("SIM", tree | {path: B})

    def test_queue_provenance_and_completeness(self):
        import implementation_audit as audit
        import copy
        plan = dict(authority="WORK_BATCHES_ONLY_NO_PASS_NO_REUSE", new_pass=0, batch_limit=450,
                    unique_ids=1, batches=[dict(items=[dict(id="x")])])
        front = dict(production_batches=plan, entries=[dict(id="x")], counts=dict(selected=1))
        sim = dict(front, checkout=A, semanticPromotionAuthorized=False,
                   next=dict(authority="CURRENT_NATIVE_CURSOR_ONLY_NO_PASS_NO_REUSE",
                             remaining_native_ids=1, ids=["x"]))
        self.assertEqual(1, audit.adm01_consumer("SIM", sim, A)[0]["inventory"])
        for change in (dict(checkout=B), dict(semanticPromotionAuthorized=True),
                       dict(next=dict(sim["next"], ids=["y"])),
                       dict(production_batches=dict(plan, batches=plan["batches"] * 2))):
            with self.assertRaises(ValueError):
                audit.adm01_consumer("SIM", sim | change, A)
        play = dict(continuity=dict(checkout=A), fronts=[])
        for n in range(7):
            play["fronts"].append(dict(copy.deepcopy(front), scope=dict(topic=str(n)),
                adjudication=dict(repository=audit.REPOS["PLAY"], criteria_revision="7.11",
                    authority="DOSSIER_ASSEMBLY_ONLY_NO_PASS_NO_REUSE", new_pass=0,
                    publication_authorized=False),
                work_queue=dict(entries=[dict(id="x")], new_pass=0, publication_authorized=False)))
        self.assertEqual(7, len(audit.adm01_consumer("PLAY", play, A)))
        for key, value in (("repository", audit.REPOS["SIM"]), ("criteria_revision", "7.10"),
                           ("publication_authorized", True)):
            altered = copy.deepcopy(play)
            altered["fronts"][0]["adjudication"][key] = value
            with self.assertRaises(ValueError):
                audit.adm01_consumer("PLAY", altered, A)
        play["fronts"].pop()
        with self.assertRaises(ValueError):
            audit.adm01_consumer("PLAY", play, A)


class Adm02ConsumerScopeTests(unittest.TestCase):
    def test_successor_preserves_01_and_isolates_oracle_changes(self):
        helper = AdmSuccessorHeadTests()
        for member in ("PLAY", "SIM"):
            audit, _, tree, api = helper.setup_member(member)
            tree.update(audit.ADM01_INPUTS[member])
            tree.update(audit.ADM02_INPUTS[member])
            pin = helper.pin(audit, member, tree, api)
            self.assertNotIn(1, pin["changed"])
            self.assertNotIn(2, pin["changed"])
            self.assertIn(3, pin["changed"])
            self.assertEqual((3, 5), pin["partial"])
            self.assertFalse(audit.adm_instrument_delta(member, 2, tree | {"README.md": B}))
            for path in audit.ADM02_INPUTS[member]:
                if path == audit.ADM_MATRIX:
                    self.assertIsNone(helper.pin(audit, member, tree | {path: B}, api))
                    continue
                self.assertEqual([path], audit.adm_instrument_delta(member, 2, tree | {path: B}))
                self.assertEqual([path], audit.adm_instrument_delta(
                    member, 2, {k: v for k, v in tree.items() if k != path}))
            oracle = ("src/scoring/models.js" if member == "SIM" else
                      "qa/certification/rdg/visible-operation-oracle.mjs")
            self.assertFalse(audit.adm_instrument_delta(member, 1, tree | {oracle: B}))
            title = audit.ADM02_CONTROLS[member]
            self.assertIn(title, audit.adm_controls("ok 1 - " + title))
            self.assertNotIn(title, audit.adm_controls("ok 1 - " + title + " # SKIP"))

    def test_02_inventory_cannot_be_substituted(self):
        import implementation_audit as audit
        rows = [dict(id=str(i), content_sha256="a"*64) for i in range(450)]
        front = dict(block_id="MAT-ARIT-01", entries=rows,
                     scope=dict(area="matematicas", topic="Aritmética", subtopic="Operaciones"))
        q = dict(fronts=[front])
        audit.adm02_play_inventory(q, rows[::-1])
        for bad in (rows[:-1], rows[1:] + rows[1:2], rows[1:] + [dict(rows[0], id="other")],
                    rows[1:] + [dict(rows[0], content_sha256="b"*64)]):
            with self.assertRaises(ValueError):
                audit.adm02_play_inventory(q, bad)
        with self.assertRaises(ValueError):
            audit.adm02_play_inventory(dict(fronts=[front, front]), rows)

    def test_new_sim_tree_retains_01_authority(self):
        helper = CurrentContractTests()
        helper.setUp()
        tree, _ = helper.inputs("SIM")
        tree.update(helper.m.ADM01_INPUTS["SIM"])
        tree.update(helper.m.ADM02_INPUTS["SIM"])
        self.assertIn(MASTER, helper.check("SIM", tree))
        with self.assertRaises(ValueError):
            helper.check("SIM", tree | {"scripts/qa-module.mjs": B})


class Adm03ConsumerTests(unittest.TestCase):
    def test_03_changes_preserve_previous_pins(self):
        helper = AdmSuccessorHeadTests()
        for member in ("PLAY", "SIM"):
            audit, _, tree, api = helper.setup_member(member)
            tree.update(audit.ADM01_INPUTS[member])
            tree.update(audit.ADM02_INPUTS[member])
            tree.update(audit.ADM03_INPUTS[member])
            pin = helper.pin(audit, member, tree, api)
            self.assertEqual((5,), pin["partial"])
            for n in (1, 2, 3):
                self.assertNotIn(n, pin["changed"])
            for path in audit.ADM03_INPUTS[member]:
                if path != audit.ADM_MATRIX:
                    self.assertEqual([path], audit.adm_instrument_delta(member, 3, tree | {path: B}))
            self.assertNotIn(audit.ADM03_CONTROL, audit.adm_controls("ok 1 - " + audit.ADM03_CONTROL + " # SKIP"))

    def test_03_requires_exact_inventory_and_obligations(self):
        import implementation_audit as audit
        import json
        for member in ("PLAY", "SIM"):
            play = member == "PLAY"
            key = "content_sha256" if play else "content_hash"
            rows = [{"id": "a", key: "b"*64}]
            raw = json.dumps([["a", "b"*64]], separators=(",", ":")).encode()
            proof = dict(checkout=A, revision="7.11", authority="OBSERVATION_ONLY_NO_PASS_NO_REUSE",
                         records=1, inventory_sha256=hashlib.sha256(raw).hexdigest(),
                         repeated_content_groups=0, jobs=audit.ADM03_JOBS[member],
                         environment="ubuntu-latest / Node 24 / Bun" if play else "ubuntu-latest / Node 22",
                         command="bun install --frozen-lockfile" if play else "node scripts/phuma-pair-baseline.mjs",
                         decision="KEEP_DISTINCT_OBLIGATIONS", result="DECLARATIONS_ONLY",
                         changed=[], new_pass=0, reuse_authorized=False, saved_seconds=0)
            q = dict(fronts=[dict(entries=rows)]) if play else dict(entries=rows)
            self.assertEqual(proof, audit.adm03_observation(member, dict(q, stem03=proof), A))
            for delta in (dict(checkout=B), dict(changed=["x"]), dict(reuse_authorized=True),
                          dict(jobs=proof["jobs"][:1]), dict(saved_seconds=1), dict(command="other")):
                with self.assertRaises(ValueError):
                    audit.adm03_observation(member, dict(q, stem03=proof | delta), A)
            rows[0]["id"] = "other"
            with self.assertRaises(ValueError):
                audit.adm03_observation(member, dict(q, stem03=proof), A)


class Adm04ConsumerTests(unittest.TestCase):
    def test_four_isolated_instrument_sets(self):
        helper = AdmSuccessorHeadTests()
        for member in ("PLAY", "SIM"):
            audit, _, tree, api = helper.setup_member(member)
            for group in (audit.ADM01_INPUTS, audit.ADM02_INPUTS, audit.ADM03_INPUTS, audit.ADM04_INPUTS):
                tree.update(group[member])
            pin = helper.pin(audit, member, tree, api)
            self.assertEqual((5,), pin["partial"])
            for n in range(1, 5):
                self.assertNotIn(n, pin["changed"])
            for path in audit.ADM04_INPUTS[member]:
                if path != audit.ADM_MATRIX:
                    self.assertEqual([path], audit.adm_instrument_delta(member, 4, tree | {path: B}))
            runner = "scripts/qa_m0.py" if member == "PLAY" else "scripts/qa-module.mjs"
            self.assertFalse(audit.adm_instrument_delta(member, 3, tree | {runner: B}))
            self.assertNotIn(audit.ADM04_CONTROL, audit.adm_controls("ok 1 - " + audit.ADM04_CONTROL + " # SKIP"))

    def test_bound_zip_and_authority(self):
        import implementation_audit as audit
        import io, json, zipfile
        for member in ("PLAY", "SIM"):
            play = member == "PLAY"
            name = "m0-evidence.json" if play else "qa-m0.json"
            result = (dict(obligations=31, actual_executions=29, report_version=3) if play
                      else dict(obligations=7, syntax_invocations=1))
            report = {"stages" if play else "results": []}
            data = json.dumps(report).encode()
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w") as z:
                z.writestr(name, data)
            files = {name: report, "m0-verification.json": {}}
            obs = dict(revision="7.11", checkout=A, authority="OBSERVATION_ONLY_NO_PASS_NO_REUSE",
                       new_pass=0, dispatch_authorized=False, reuse_authorized=False,
                       decision="OBSERVED_NATIVE_M0", contract=hashlib.sha256(b"[]").hexdigest(),
                       report_sha256=hashlib.sha256(data).hexdigest(), **result)
            obs.pop("report_version", None)
            target = "runner_evidence.inspect_primary" if play else "runner_evidence.inspect_sim_primary"
            with patch(target, return_value=result):
                self.assertEqual(obs, audit.adm04_native(member, A, files, "", out.getvalue(), obs))
                for delta in (dict(checkout=B), dict(obligations=0), dict(report_sha256="a"*64),
                              dict(reuse_authorized=0), dict(contract="b"*64), dict(new_pass=1)):
                    with self.assertRaises(ValueError):
                        audit.adm04_native(member, A, files, "", out.getvalue(), obs | delta)

    def test_native_proof_cannot_cross_jobs_or_members(self):
        import implementation_audit as audit
        for member in ("PLAY", "SIM"):
            check = dict(matrix_blob=audit.ADM04_INPUTS[member][audit.ADM_MATRIX],
                         head=A, ci_run=12, job_id=23)
            receipt = dict(checkout=A, run_id=12, job_id=23)
            bound = dict(decision="OBSERVED_NATIVE_M0", receipt=receipt)
            self.assertEqual(bound, audit.adm_check(member, 4, {}, {"_verified_m0": bound}, check))
            for bad in [dict(review="unavailable"), bound | {"receipt": receipt | {"job_id": 24}},
                        bound | {"receipt": receipt | {"checkout": B}}]:
                with self.assertRaises(ValueError):
                    audit.adm_check(member, 4, {}, {"_verified_m0": bad}, check)


class Adm05ConsumerTests(unittest.TestCase):
    def test_05_changes_preserve_01_to_04_only_with_reviewed_inputs(self):
        helper = AdmSuccessorHeadTests()
        for member in ("PLAY", "SIM"):
            audit, _, tree, api = helper.setup_member(member)
            for group in (audit.ADM01_INPUTS, audit.ADM02_INPUTS, audit.ADM03_INPUTS,
                          audit.ADM04_INPUTS, audit.ADM05_INPUTS):
                tree.update(group[member])
            pin = helper.pin(audit, member, tree, api)
            self.assertFalse(pin["partial"])
            for n in range(1, 6):
                self.assertNotIn(n, pin["changed"])
            for path in audit.ADM05_INPUTS[member]:
                if path != audit.ADM_MATRIX:
                    self.assertEqual([path], audit.adm_instrument_delta(member, 5, tree | {path: B}))
            self.assertNotIn(audit.ADM05_CONTROL, audit.adm_controls("ok 2 - " + audit.ADM05_CONTROL + " # SKIP"))

    def test_05_rejects_foreign_rows_sources_dependencies_and_authority(self):
        import implementation_audit as audit
        from closure_vigence import digest
        for member in ("PLAY", "SIM"):
            play = member == "PLAY"
            criterion = (dict(status="BOUND_7_11", source_hashes=[dict(source_ref="a", source_sha256=A)])
                         if play else dict(source_status="BOUND_7.11", source_files=[dict(source_ref="a", source_sha256=A)]))
            row = dict(id="one", content_sha256=A, check_hash=B, content_hash=A)
            row["criteria" if play else "criterion_evidence"] = dict.fromkeys("ABCDEFGH", criterion)
            snapshot = {"planner": A}
            front = dict(entries=[dict(row, live_content_sha256=A)], criterion_evidence_index=[row],
                         current_dependency_hashes=snapshot, criterion_dependency_snapshot=dict(hashes=snapshot))
            ref = dict(repository=audit.REPOS[member], reference=dict(artifact=42),
                       dependency_sha256=digest([[["planner", A]]]))
            obs = dict(checkout=A, revision="7.11", authority="OBSERVATION_ONLY_NO_PASS_NO_REUSE",
                       new_pass=0, reuse_authorized=False, dispatch_authorized=False, graph_complete=False,
                       decision="REVIEW_FULL_NATIVE_SCOPE", reference=42, records=1,
                       states={"BOUND_7_11" if play else "BOUND_7.11": 8}, source_files=1,
                       dependency_sha256=ref["dependency_sha256"], changed=[], dependency_drift=False,
                       reason="MATCHED_WITH_RESIDUALS")
            q = dict(fronts=[front]) if play else front
            with patch.dict(audit.ADM05_INDEX, {member: digest([[row]])}):
                def check(**delta):
                    return audit.adm05_observation(member, dict(q, stem05=obs | delta), A, ref)
                self.assertEqual(1, check()["records"])
                for bad in (dict(checkout=B), dict(reuse_authorized=True), dict(new_pass=1),
                            dict(dependency_drift=True), dict(reference=43), dict(states={})):
                    with self.assertRaises(ValueError):
                        check(**bad)
                for target, key in ((snapshot, "planner"), (front["entries"][0], "id"),
                                    (criterion["source_hashes" if play else "source_files"][0], "source_sha256")):
                    with patch.dict(target, {key: B}), self.assertRaises(ValueError):
                        check()


class Adm06ConsumerTests(unittest.TestCase):
    def test_six_reviewed_scopes_and_earlier_pins(self):
        helper = AdmSuccessorHeadTests()
        for member in ("PLAY", "SIM"):
            audit, _, tree, api = helper.setup_member(member)
            for group in (audit.ADM01_INPUTS, audit.ADM02_INPUTS, audit.ADM03_INPUTS,
                          audit.ADM04_INPUTS, audit.ADM05_INPUTS, audit.ADM06_INPUTS):
                tree.update(group[member])
            pin = helper.pin(audit, member, tree, api)
            self.assertFalse(pin["partial"])
            for n in range(1, 7):
                self.assertNotIn(n, pin["changed"])
            for path in audit.ADM06_INPUTS[member]:
                if path != audit.ADM_MATRIX:
                    self.assertEqual([path], audit.adm_instrument_delta(member, 6, tree | {path: B}))
            for title in audit.ADM06_CONTROLS[member]:
                self.assertNotIn(title, audit.adm_controls("ok 4 - " + title + " # SKIP"))

    def test_continuity_rejects_substitutions_and_restarted_attempts(self):
        import implementation_audit as audit
        for member in ("PLAY", "SIM"):
            play = member == "PLAY"
            repo = audit.REPOS[member]
            item = dict(id="id", content_sha256=A)
            plan = dict(batches=[dict(items=[item])], adm_operational=dict(first_wave=[0]))
            front = dict(entries=[dict(id="id", content_sha256=A, content_hash=A)], production_batches=plan)
            old = dict(attempt=1, moments=["M1"], writers={"id": "owner"}, version=2, history=[],
                       repository=repo, scope="ADM-PAA-BANK", authority="CONTINUITY_ATTEMPT_ONLY_NO_PASS")
            event = dict(event="OBSERVED", checkout=A, branch="main", attempt=1, restarted=False)
            attempt = dict(old, checkout=A, branch="main", history=[event])
            queue = dict(registered=1, results=[dict(scope="one")], unregistered=0, unregistered_scopes=[],
                         catalog=1, errors=[], queue_checked=True, checkout=A, new_pass=0,
                         authority="OBSERVATION_ONLY_NO_PASS_NO_REUSE")
            q = (dict(fronts=[front], continuity=queue, dispatch=dict(lanes=["one"])) if play else
                 dict(front, checkout=A, continuity_attempt=attempt, next=dict(ids=["id"])))
            ref = dict(repository=repo, revision="7.11", decision="RECOVER_EXISTING", new_pass=0,
                       reference=dict(artifact=100), reuse_authorized=False, dispatch_authorized=False,
                       source_blobs={p: v for p, v in audit.ADM06_INPUTS[member].items() if p != audit.ADM_MATRIX},
                       projection=audit.adm06_projection(member, q))
            def verify():
                audit.adm06_review(member, q, A, ref)
                audit.adm06_attempt(play, dict(continuity_attempt=old), q, False)
            verify()
            changes = [(item, "id", "other"), (item, "content_sha256", B),
                       (queue if play else attempt, "checkout", B)]
            if play:
                changes.extend([(queue, "errors", ["missing"]), (q["dispatch"], "lanes", ["other"])])
            else:
                changes.extend([(event, "restarted", True), (attempt, "writers", {}),
                                (attempt, "moments", []), (q["next"], "ids", ["other"])])
            for obj, key, value in changes:
                with self.subTest(member=member, key=key), patch.dict(obj, {key: value}), self.assertRaises(ValueError):
                    verify()


class Adm07ConsumerTests(unittest.TestCase):
    def test_reviewed_provider_and_consumer_preserve_previous_controls(self):
        helper = AdmSuccessorHeadTests()
        for member in ("PLAY", "SIM"):
            audit, _, tree, api = helper.setup_member(member)
            for group in (audit.ADM01_INPUTS, audit.ADM02_INPUTS, audit.ADM03_INPUTS, audit.ADM04_INPUTS,
                          audit.ADM05_INPUTS, audit.ADM06_INPUTS, audit.ADM07_INPUTS):
                tree.update(group[member])
            pin = helper.pin(audit, member, tree, api)
            for n in range(1, 8):
                self.assertNotIn(n, pin["changed"])
            for path in audit.ADM07_INPUTS[member]:
                if path != audit.ADM_MATRIX:
                    self.assertEqual([path], audit.adm_instrument_delta(member, 7, tree | {path: B}))

    def test_only_identical_aggregate_metadata_crosses_the_pair(self):
        import implementation_audit as audit
        obs = audit.ADM07_OBSERVATION
        planner = dict(checkout=A, revision="7.11", decision="REVIEW_FULL_NATIVE_SCOPE",
                       reuse_authorized=False, dispatch_authorized=False, new_pass=0)
        results = []
        for member in ("PLAY", "SIM"):
            ref = dict(repository=audit.REPOS[member], scope=obs["scope"], authority=obs["authority"],
                       source_blobs={p: h for p, h in audit.ADM07_INPUTS[member].items() if p != audit.ADM_MATRIX},
                       provider_revision=obs["checkout"], provider_sha256=obs["digest"], plan_sha256=obs["plan_sha256"],
                       new_pass=0, reuse_authorized=False, dispatch_authorized=False,
                       planner=dict(revision="7.11", decision="EXCLUDED_FROM_ACADEMIC_REUSE",
                                    fallback="REVIEW_FULL_NATIVE_SCOPE"))
            q = dict(stem05=planner, checkout=A, continuity=dict(checkout=A))
            if member == "SIM":
                q["play_cell_provider"] = obs
            def check():
                return audit.adm07_result(member, q, A, ref, obs)
            results.append(check())
            for target, values in [(ref, dict(provider_sha256=B)), (ref, dict(repository="foreign")),
                                   (planner, dict(reuse_authorized=True)), (planner, dict(checkout=B))]:
                with patch.dict(target, values), self.assertRaises(ValueError):
                    check()
            if member == "SIM":
                changed = [dict(row) for row in obs["byObjective"]]
                changed[0]["matched"] -= 1
                changed[1]["matched"] += 1
                for bad in (None, dict(obs, byObjective=changed), dict(obs, items=[]),
                            dict(obs, publication_authorized=True), dict(obs, digest=B), dict(obs, new_pass=False)):
                    with patch.dict(q, play_cell_provider=bad), self.assertRaises(ValueError):
                        check()
        self.assertEqual(results[0], results[1])
        self.assertFalse(results[0]["reuse_authorized"])


class Adm13LineageTests(unittest.TestCase):
    def test_compatible_inputs_and_indirect_changes(self):
        helper = AdmSuccessorHeadTests()
        for member in ("PLAY", "SIM"):
            audit, _, tree, api = helper.setup_member(member)
            for n in range(1, 14):
                group = (getattr(audit, f"adm_stem{n:02}").INPUTS if n in (8, 9)
                         else getattr(audit, f"ADM{n:02}_INPUTS"))
                tree.update(group[member])
            tree["README.md"] = B
            pin = helper.pin(audit, member, tree, api)
            for n in range(1, 14):
                self.assertNotIn(n, pin["changed"])
            for path in audit.ADM13_INPUTS[member]:
                if path != audit.ADM_MATRIX:
                    self.assertEqual([path], audit.adm_instrument_delta(member, 13, tree | {path: B}))

    def test_successor_identity_and_scope(self):
        import implementation_audit as audit
        repo = audit.REPOS["SIM"]
        owner = dict(full_name=repo)
        pr = dict(merged=True, head=dict(sha=A, repo=owner, ref="next"), base=dict(ref="main", repo=owner))
        run = dict(id=1, event="pull_request", head_sha=A, repository=owner, head_repository=owner,
                   workflow_id=2, run_attempt=1, status="completed", conclusion="success")
        ref = dict(observed_head=B, controls="required")
        lines = ["Syncing repository: " + repo, "HEAD is now at ccccccc Merge " + A + " into " + B,
                 "git log -1 --format=%H", "c"*40, "BASE_SHA: " + B, "required"]
        def check(p=pr, r=run, log=lines):
            return audit.adm13_lineage(repo, p, r, A, 2, dict(run_id=1), log, ref)
        self.assertEqual(check(), "c"*40)
        pr["head"]["ref"] = "adm/celula-m2-witness-visible-binding"
        for delta in (dict(head_repository=dict(full_name="fork")), dict(run_attempt=2),
                      dict(event="push"), dict(head_sha=B), dict(conclusion="failure")):
            with self.assertRaises(ValueError):
                check(r=run | delta)
        for changed in (lines[:-1], lines + ["required"], lines[:1] + lines[2:]):
            with self.assertRaises(ValueError):
                check(log=changed)

    def test_study_reordering_preserves_exact_results_only(self):
        import implementation_audit as audit
        import io, json, zipfile
        from closure_vigence import digest
        name = "adm-cell-repaired-study-browser-h"
        rows = [dict(id=str(i), correct=True) for i in range(150)]
        expected = digest(dict(records=sorted(rows, key=lambda r: r["id"])))
        def check(items, sha=A):
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w") as z:
                z.writestr(name[:-2] + ".json", json.dumps(dict(checkout=sha, records=items)))
            return audit.adm13_browser(out.getvalue(), name, A, expected)
        self.assertEqual(check(rows[::-1]), 150)
        for bad in [rows[:-1], rows[1:] + [rows[1]], [dict(rows[0], correct=False)] + rows[1:]]:
            with self.assertRaises(ValueError):
                check(bad)
        with self.assertRaises(ValueError):
            check(rows, B)

    def test_merge_tree_and_producer_are_both_required(self):
        import implementation_audit as audit
        member = "PLAY"
        repo = audit.REPOS[member]
        number, run_id, workflow, head = audit.ADM13_SUCCESSORS[member]
        owner = dict(full_name=repo)
        ref = dict(repository=repo, mechanism="STEM-13", branch="main", criteria_revision="7.11",
                   planner="REVIEW_FULL_NATIVE_SCOPE", expected={}, new_pass=0,
                   reuse_authorized=False, publication_authorized=False, observed_head=B, controls="required",
                   source_blobs={p: b for p, b in audit.ADM13_INPUTS[member].items()
                                 if p != audit.ADM_MATRIX and not p.startswith(".github/scripts/")})
        pr = dict(number=number, merged=True, head=dict(sha=head, repo=owner), base=dict(ref="main", repo=owner),
                  merge_commit_sha=A)
        run = dict(id=run_id, event="pull_request", head_sha=head, repository=owner, head_repository=owner,
                   workflow_id=workflow, run_attempt=1, status="completed", conclusion="success")
        tested = "c"*40
        def commit(sha):
            return dict(sha=sha, tree=dict(sha=B), parents=[dict(sha=B), dict(sha=head)])
        pages = {f"pulls/{number}": pr, f"actions/runs/{run_id}": run,
                 f"git/commits/{tested}": commit(tested), f"git/commits/{A}": commit(A)}
        lines = ["Syncing repository: " + repo, "HEAD is now at ccccccc Merge " + head + " into " + B,
                 "git log -1 --format=%H", tested, "BASE_SHA: " + B, "required"]
        def check():
            return audit.adm13_observe(member, dict(head=A), ref, lambda repo, path: pages[path],
                                       lambda repo, path: "\n".join(lines).encode())
        with patch.object(audit.adm_stem09, "jobs_for", return_value={"preflight": dict(id=1, run_id=run_id)}), \
                patch.object(audit.adm_stem09, "step"):
            self.assertEqual(check()["tested"], tested)
            pages[f"git/commits/{A}"]["tree"]["sha"] = A
            with self.assertRaisesRegex(ValueError, "untested merge tree"):
                check()
            pages[f"git/commits/{A}"] = commit(A)
            pages[f"git/commits/{tested}"]["parents"].reverse()
            with self.assertRaisesRegex(ValueError, "wrong merge parents"):
                check()


class Adm09PublicationTests(unittest.TestCase):
    def test_reviewed_shared_sources(self):
        helper = AdmSuccessorHeadTests()
        for member in ("PLAY", "SIM"):
            audit, _, tree, api = helper.setup_member(member)
            for n in range(1, 14):
                group = (getattr(audit, f"adm_stem{n:02}").INPUTS if n in (8, 9)
                         else getattr(audit, f"ADM{n:02}_INPUTS"))
                tree.update(group[member])
            tree.update(audit.ADM09_STRICT[member])
            pin = helper.pin(audit, member, tree, api)
            for n in range(1, 14):
                self.assertNotIn(n, pin["changed"])
            for path in audit.ADM09_STRICT[member]:
                if path != audit.ADM_MATRIX:
                    self.assertIn(path, audit.adm_instrument_delta(member, 9, tree | {path: B}))

    def test_report_only_successor(self):
        import implementation_audit as audit
        for member in ("PLAY", "SIM"):
            page, jobs = AdmPagesPublicationTests().fixture(member)
            steps = jobs["jobs"][1]["steps"]
            steps.append(dict(name="Verificar SHA servido por GitHub Pages", status="completed", conclusion="success"))
            doc = "qa/stem/STEM-09.md"
            def leaf(path, sha):
                return dict(path=path, sha=sha, type="blob", mode="100644")
            def tree(sha):
                return dict(sha=sha, truncated=False, tree=[leaf(doc, sha), leaf(audit.ADM_MATRIX, A)])
            after = tree(B)
            data = {"git/ref/heads/main": {"object": {"sha": B}},
                    "actions/runs/11/attempts/1/jobs?per_page=100": jobs,
                    f"compare/{A}...{B}": dict(status="ahead", behind_by=0, merge_base_commit=dict(sha=A)),
                    "git/trees/"+A+"?recursive=1": tree(A), "git/trees/"+B+"?recursive=1": after}
            for sha in (A, B):
                data["git/commits/"+sha] = dict(sha=sha, tree=dict(sha=sha))
            def read(marker=A):
                return audit.observe_adm_pages(lambda repo, path: data[path], member, A, page,
                                               lambda _: (marker+"\n").encode(), document_head=B)
            result = read()
            self.assertTrue(result["verified_document_successor"])
            self.assertFalse(result["current_live_verified"])
            self.assertEqual(result["documentation_delta"], [doc])
            self.assertEqual(result["checkout"], A)
            self.assertEqual(read(B)["status"], "UNKNOWN")
            from unittest.mock import patch
            ci, pages = page["workflow_runs"]
            ci["created_at"] = "2026-12-10T09:59:00Z"
            pages["updated_at"] = "2026-12-10T10:03:00Z"
            data.update({"actions/runs/10": ci, "actions/runs/11": pages})
            def get(repo, path):
                if path.startswith("actions/runs?head_sha=" + A + "&branch=main&"):
                    return page
                return data[path]
            def observe(deploy):
                stage = dict(live_verified=False, deploy=deploy,
                             consumption=dict(json_contract="UNIQUE_KEYS_FINITE_V1"))
                return audit.adm09_release(get, member, dict(head=B), stage, {})
            with patch.object(audit, "read_pages_marker", return_value=(A+"\n").encode()):
                proof = observe("skipped")
                self.assertEqual((proof["checkout"], proof["documentation_delta"]), (A, [doc]))
                with self.assertRaises(ValueError):
                    observe("failure")
            for obj, key, value in ((after, "truncated", True), (after["tree"][0], "mode", "120000"),
                                    (after["tree"][1], "sha", B), (steps[-1], "conclusion", "skipped"),
                                    (data["git/ref/heads/main"]["object"], "sha", A),
                                    (data[f"compare/{A}...{B}"], "behind_by", 1)):
                prior, obj[key] = obj[key], value
                self.assertEqual(read()["status"], "UNKNOWN")
                obj[key] = prior

    def test_contract_and_publication_interval(self):
        import implementation_audit as audit
        page, _ = AdmPagesPublicationTests().fixture("PLAY")
        ci, pages = page["workflow_runs"]
        ci["created_at"] = "2026-12-10T09:59:00Z"
        pages["updated_at"] = "2026-12-10T10:03:00Z"
        stage = dict(live_verified=True, consumption=dict(json_contract="UNIQUE_KEYS_FINITE_V1"))
        current = dict(checkout=A, run_id=10, pages_run=11, deploy_job=21)
        def result():
            return audit.adm09_release(lambda repo, path: {"actions/runs/10":ci, "actions/runs/11":pages}[path],
                                       "PLAY", dict(head=A), stage, current)
        self.assertEqual(result()["publication_seconds"], 240)
        for obj, key, value in ((stage, "consumption", {}), (ci, "head_sha", B), (pages, "run_attempt", 2),
                                (pages, "updated_at", "2026-12-09T12:03:00Z")):
            prior, obj[key] = obj[key], value
            with self.assertRaises(ValueError):
                result()
            obj[key] = prior


class UniAuthorityBoundaryObservationTests(unittest.TestCase):
    def test_pinned_authority_and_unrelated_change(self):
        import implementation_audit as audit
        pins = dict(audit.UNI_V6_TRANSITIVE_BLOBS)
        pins.update({p: blob for p, (_, blob) in audit.UNI_BOUNDARY_OBSERVED.items()})
        tracked = set(audit.UNI_V6_TRANSITIVE_BLOBS)
        head = "a" * 40
        first = audit.uni_dependency_boundary(pins, {}, head, tracked)
        second = audit.uni_dependency_boundary(
            {**pins, "unrelated.md": "b" * 40}, {}, head, tracked)
        self.assertEqual(first["authority_dependency_review"], second["authority_dependency_review"])
        self.assertFalse(first["authority_dependency_review"]["requires_review"])
        self.assertFalse(first["boundary_complete"])
        self.assertFalse(first["reuse_authorized"])

    def test_changed_missing_and_unpinned_authority_require_review(self):
        import implementation_audit as audit
        pins = dict(audit.UNI_V6_TRANSITIVE_BLOBS)
        changed = "sistema-maestro/RUNBOOK.md"
        missing = "sistema-maestro/GATES.md"
        pins[changed] = "b" * 40
        del pins[missing]
        pins["unreviewed.md"] = "c" * 40
        result = audit.uni_dependency_boundary(
            pins, {}, "a" * 40, {changed, missing, "unreviewed.md"})
        review = result["authority_dependency_review"]
        self.assertTrue(review["requires_review"])
        self.assertEqual(review["dependencies"][changed]["status"], "CHANGED_UNREVIEWED")
        self.assertEqual(review["dependencies"][missing]["status"], "MISSING")
        self.assertEqual(review["dependencies"]["unreviewed.md"]["status"], "UNPINNED")
        self.assertFalse(result["dispatch_authorized"])
        self.assertFalse(result["product_pass"])


class UniAuthorityCurrentClosureTests(unittest.TestCase):
    def fixture(self):
        import implementation_audit as a
        spec = a.UNI_BASE_REVIEW["cells"]["STEM-01"]
        head = spec["current_scope"]["checkout"]
        tree = {**spec["blobs"], **a.UNI_V6_LOCAL, **a.UNI_V6_TRANSITIVE_BLOBS}
        contract = {
            "status": "INTEROPERABILITY_VERIFIED",
            "reviewed_entry_blob": a.UNI_V6_ENTRY,
            "local_authority_blobs": dict(a.UNI_V6_LOCAL),
            "transitive_dependencies": {"complete": True, "closure": list(a.UNI_V6_TRANSITIVE_BLOBS)},
            "uni_v2_2_links": {p: {"revision": r, "blob": b} for p, (r, b) in a.UNI_V6_URL_PINS.items()},
            "dependency_boundary": {"consumer_head": head, "boundary_complete": False,
                                    "authority_dependency_review": {"requires_review": False}}}
        return a, head, tree, contract

    def test_exact_scoped_receipt_without_global_reuse(self):
        a, head, tree, contract = self.fixture()
        cell = {"state": "PARCIAL", "head": head, "closure_authorized": False}
        review = a.apply_uni_base_closure(cell, 1, {"UNI": tree}, contract, {"integrated": True, "head": "c" * 40})
        self.assertTrue(cell["closure_authorized"])
        self.assertEqual(cell["state"], "IMPLEMENTADO")
        self.assertEqual(head, "3cfbe3ff85795bfda1677f3506905eeaa901b604")
        self.assertEqual(review["checkout"], head)
        self.assertEqual(review["reviewed_checkout"], head)
        self.assertIsNone(review["record_equivalence"])
        self.assertEqual(review["reviewed_provenance"], {
            "run_id": 53077001035, "attempt": 1, "job_id": 164357614201,
            "artifact_id": 18376618450,
            "digest": "sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
            "tests_run": 1516})
        self.assertEqual(
            a.UNI_BASE_REVIEW["cells"]["STEM-01"]["current_scope"]["contracts"],
            review["reviewed_provenance"])
        self.assertEqual(set(review["reviewed_tests"]), {
            "test_stem_policy_sentinel.SentinelTests.test_alerts_without_promotion",
            "test_stem_policy_sentinel.SentinelTests.test_authority_precedence_local_only_and_foreign_change_inert",
            "test_stem_policy_sentinel.SentinelTests.test_comments_not_findings",
            "test_stem_policy_sentinel.SentinelTests.test_guarded_repair_idempotent",
            "test_stem_policy_sentinel.SentinelTests.test_unknown_build_not_repaired",
        })
        self.assertFalse(review["reuse_authorized"])
        self.assertFalse(review["publication_authorized"])

    def test_missing_or_changed_scope_never_closes(self):
        from copy import deepcopy
        a, head, tree, contract = self.fixture()
        cases = [(None, tree, head), (contract, tree, "b" * 40),
                 (contract, {**tree, "sistema-maestro/RUNBOOK.md": "b" * 40}, head)]
        incomplete = deepcopy(contract)
        incomplete["transitive_dependencies"]["complete"] = False
        cases.append((incomplete, tree, head))
        wrong = deepcopy(contract)
        wrong["dependency_boundary"]["consumer_head"] = "b" * 40
        cases.append((wrong, tree, head))
        for review, current_tree, checkout in cases:
            cell = {"state": "IMPLEMENTADO", "head": checkout, "closure_authorized": True}
            a.apply_uni_base_closure(cell, 1, {"UNI": current_tree}, review)
            self.assertEqual(cell["state"], "PARCIAL")
            self.assertFalse(cell["closure_authorized"])

    def test_changed_receipt_or_authority_is_not_reused(self):
        from copy import deepcopy
        from unittest.mock import patch
        a, head, tree, contract = self.fixture()
        wrong = deepcopy(contract)
        wrong["dependency_boundary"]["authority_dependency_review"]["requires_review"] = True
        self.assertFalse(a.reviewed_uni_stem01_current({"UNI": tree}, head, wrong)["closure_authorized"])
        wrong = deepcopy(contract)
        wrong["uni_v2_2_links"][next(iter(wrong["uni_v2_2_links"]))]["blob"] = "b" * 40
        self.assertFalse(a.reviewed_uni_stem01_current({"UNI": tree}, head, wrong)["closure_authorized"])
        spec = deepcopy(a.UNI_BASE_REVIEW)
        spec["cells"]["STEM-01"]["current_scope"]["contracts"]["artifact_id"] = 1
        with patch.object(a, "UNI_BASE_REVIEW", spec):
            self.assertFalse(a.reviewed_uni_stem01_current({"UNI": tree}, head, contract)["closure_authorized"])
        for field, value in (("run_id", 1), ("attempt", 2), ("job_id", 1), ("artifact_id", 1),
                             ("digest", "sha256:" + "0" * 64), ("tests_run", 1345)):
            spec = deepcopy(a.UNI_BASE_REVIEW)
            spec["cells"]["STEM-01"]["current_scope"]["contracts"][field] = value
            with self.subTest(receipt=field), patch.object(a, "UNI_BASE_REVIEW", spec):
                self.assertFalse(a.reviewed_uni_stem01_current({"UNI": tree}, head, contract)["closure_authorized"])
        spec = deepcopy(a.UNI_BASE_REVIEW)
        spec["cells"]["STEM-01"]["current_scope"]["tests"] = ("unrelated",) * 5
        with patch.object(a, "UNI_BASE_REVIEW", spec):
            self.assertFalse(a.reviewed_uni_stem01_current({"UNI": tree}, head, contract)["closure_authorized"])
        spec = deepcopy(a.UNI_BASE_REVIEW)
        spec["cells"]["STEM-01"]["current_scope"]["checkout"] = "aa1b00487251dde3c430080271fa2f355b252e0f"
        with patch.object(a, "UNI_BASE_REVIEW", spec):
            self.assertFalse(a.reviewed_uni_stem01_current({"UNI": tree}, head, contract)["closure_authorized"])
        self.assertFalse(a.reviewed_uni_stem01_current(
            {"UNI": tree}, "aa1b00487251dde3c430080271fa2f355b252e0f", contract)["closure_authorized"])

    def test_candidate_coordinator_cannot_close(self):
        a, head, tree, contract = self.fixture()
        cell = {"state": "IMPLEMENTADO", "head": head, "closure_authorized": True}
        review = a.apply_uni_base_closure(cell, 1, {"UNI": tree}, contract,
                                          {"integrated": False, "head": "c" * 40})
        self.assertFalse(cell["closure_authorized"])
        self.assertEqual(cell["state"], "PARCIAL")
        self.assertTrue(review["candidate_scope_review"]["closure_authorized"])
        self.assertFalse(a.uni_coordinator_integration({"AP": {}}, "c" * 40)["integrated"])


class UniContinuityCurrentClosureTests(unittest.TestCase):
    def fixture(self):
        import implementation_audit as a
        head = a.UNI_STEM06_CURRENT["checkout"]
        tree = dict(a.UNI_STEM06_CURRENT["blobs"])
        return a, head, tree

    def test_exact_current_scope_receipt_and_witnesses(self):
        a, head, tree = self.fixture()
        cell = {"state": "PARCIAL", "head": head, "closure_authorized": False}
        review = a.apply_uni_base_closure(cell, 6, {"UNI": tree})
        self.assertTrue(cell["closure_authorized"])
        self.assertEqual(cell["state"], "IMPLEMENTADO")
        self.assertEqual(cell["missing_paths"], [])
        self.assertEqual(head, "3cfbe3ff85795bfda1677f3506905eeaa901b604")
        self.assertEqual(review["status"], "IMPLEMENTATION_SCOPE_VERIFIED")
        self.assertEqual(review["authority"], "REVIEWED_STEM_BASE_IMPLEMENTATION_ONLY")
        self.assertEqual(review["scope"], "UNI_CONTINUIDAD_RAMA_CHECKPOINT_SIN_PROMOCION")
        self.assertEqual(review["checkout"], head)
        self.assertEqual(review["reviewed_checkout"], head)
        self.assertEqual(review["reviewed_provenance"], {
            "run_id": 53077001035, "attempt": 1, "job_id": 164357614201,
            "artifact_id": 18376618450,
            "digest": "sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
            "tests_run": 1516, "module_tests": 26})
        self.assertEqual(a.UNI_STEM06_CURRENT["contracts"], review["reviewed_provenance"])
        self.assertEqual(len(review["reviewed_tests"]), 26)
        self.assertEqual(set(review["reviewed_tests"]), set(a.UNI_STEM06_CURRENT["tests"]))
        self.assertIn("test_stem_branch_continuity.BranchContinuityTests.test_coordinator_stem_vigence_extension_is_compatible",
                      review["reviewed_tests"])
        self.assertIn("test_stem_branch_continuity.BranchContinuityTests.test_malformed_coordinator_stem_vigence_extension_fails_closed",
                      review["reviewed_tests"])
        self.assertIn("test_continuity.TestV41Operational.test_main_stem_vigence_checkpoint_is_accepted",
                      review["reviewed_tests"])
        self.assertIn("test_continuity.TestV41Operational.test_malformed_stem_vigence_checkpoint_is_rejected",
                      review["reviewed_tests"])
        self.assertEqual(cell["observed_blobs"], {f"UNI:{p}": b for p, b in tree.items()})
        self.assertFalse(review["reuse_authorized"])
        self.assertFalse(review["certification_transfer"])
        self.assertFalse(review["publication_authorized"])
        # Historical base pins remain intact and still require review at the newer tree.
        self.assertEqual(a.UNI_BASE_REVIEW["cells"]["STEM-06"]["module_tests"], 22)
        self.assertFalse(a.reviewed_uni_base_closure(6, {"UNI": tree})["closure_authorized"])

    def test_missing_or_changed_scope_never_closes(self):
        a, head, tree = self.fixture()
        broken = dict(tree)
        broken.pop(next(iter(broken)))
        changed = dict(tree)
        changed[next(iter(changed))] = "c" * 40
        cases = [(None, head), (broken, head), (changed, head), (tree, "b" * 40)]
        for current_tree, checkout in cases:
            cell = {"state": "IMPLEMENTADO", "head": checkout, "closure_authorized": True}
            a.apply_uni_base_closure(cell, 6, {"UNI": current_tree})
            self.assertEqual(cell["state"], "PARCIAL")
            self.assertFalse(cell["closure_authorized"])

    def test_changed_receipt_blobs_or_witnesses_are_rejected(self):
        from copy import deepcopy
        from unittest.mock import patch
        a, head, tree = self.fixture()
        for field, value in (("run_id", 1), ("attempt", 2), ("job_id", 1), ("artifact_id", 1),
                             ("digest", "sha256:" + "0" * 64), ("tests_run", 1345),
                             ("module_tests", 25)):
            spec = deepcopy(a.UNI_STEM06_CURRENT)
            spec["contracts"][field] = value
            with self.subTest(receipt=field), patch.object(a, "UNI_STEM06_CURRENT", spec):
                self.assertFalse(a.reviewed_uni_stem06_current({"UNI": tree}, head)["closure_authorized"])
        for field, value in (
            ("tests", tuple("test_continuity.X.test_" + str(i) for i in range(26))),
            ("tests", tuple(["unrelated"] * 26)),
            ("test_results_sha256", "0" * 64),
            ("blob_map_sha256", "0" * 64),
            ("checkout", "b" * 40),
        ):
            spec = deepcopy(a.UNI_STEM06_CURRENT)
            spec[field] = value
            with self.subTest(spec=field), patch.object(a, "UNI_STEM06_CURRENT", spec):
                self.assertFalse(a.reviewed_uni_stem06_current({"UNI": tree}, head)["closure_authorized"])
        spec = deepcopy(a.UNI_STEM06_CURRENT)
        spec["blobs"][next(iter(spec["blobs"]))] = "c" * 40
        with patch.object(a, "UNI_STEM06_CURRENT", spec):
            self.assertFalse(a.reviewed_uni_stem06_current({"UNI": tree}, head)["closure_authorized"])
        self.assertFalse(a.reviewed_uni_stem06_current({}, head)["closure_authorized"])
        self.assertFalse(a.reviewed_uni_stem06_current({"UNI": tree}, "b" * 40)["closure_authorized"])
        self.assertEqual(len(a.UNI_STEM06_CURRENT["tests"]), 26)


class UniMatrixConsumerIdentityTests(unittest.TestCase):
    def test_exact_consumer_and_rejection_of_coordinator_head(self):
        import implementation_audit as a
        heads = {"AP": "a" * 40, "UNI": "b" * 40}
        branches = {"AP": "main", "UNI": "curriculum/mm110"}
        rows = [{"repository": a.REPOS["AP"], "head": heads["UNI"],
                 "branch": branches["UNI"]} for _ in range(15)]
        self.assertEqual(a.matrix_cell_head("AP", heads, branches), heads["UNI"])
        self.assertEqual(a.validate_consumer_matrix_identity(rows, heads, branches)["cells"], 15)
        rows[0]["head"] = heads["AP"]
        with self.assertRaises(ValueError):
            a.validate_consumer_matrix_identity(rows, heads, branches)

class UniStem01RecordEquivalenceTests(unittest.TestCase):
    def fixture(self):
        import json
        import implementation_audit as a
        baseline, head = "a"*40, "b"*40
        paths = ("continuity.json", "sistema-maestro/stem/STEM-01.md")
        old = {paths[0]: json.dumps({"active_module_id":"M9","last_verified_commands":["old"]}),
               paths[1]: "# STEM-01\n"}
        new = {paths[0]: json.dumps({"active_module_id":"M9","last_verified_commands":["STEM-01 UNI corte","old"]}),
               paths[1]: old[paths[1]]+"\n## Corte\n"}
        tree = {p:"c"*40 for p in paths}
        diff = {"status":"ahead","base_commit":{"sha":baseline},"merge_base_commit":{"sha":baseline},
                "total_commits":1,"commits":[{"sha":head}],
                "files":[{"filename":p,"status":"modified","sha":tree[p]} for p in paths]}
        def read(get, repo, sha, path):
            return (old[path],"d"*40) if sha==baseline else (new[path],tree[path])
        return a,baseline,head,tree,diff,new,read

    def test_record_append_preserves_scope(self):
        from unittest.mock import patch
        a,b,h,tree,diff,new,read=self.fixture()
        with patch.object(a,"read_text",side_effect=read):
            proof=a.uni_stem01_record_equivalence(lambda *_:diff,b,h,tree)
        self.assertTrue(proof["verified"])
        self.assertEqual(set(proof["files"]),set(tree))

    def test_other_stem_record_append_preserves_history(self):
        from unittest.mock import patch
        a,b,h,tree,diff,new,read=self.fixture()
        old_path="sistema-maestro/stem/STEM-01.md"
        new_path="sistema-maestro/stem/STEM-05.md"
        new[new_path]=new[old_path]
        tree[new_path]=tree.pop(old_path)
        diff["files"][1]["filename"]=new_path
        def renamed(get,repo,sha,path):
            if path==new_path and sha==h:
                return new[new_path],tree[new_path]
            return read(get,repo,sha,old_path if path==new_path else path)
        with patch.object(a,"read_text",side_effect=renamed):
            self.assertTrue(a.uni_stem01_record_equivalence(lambda *_:diff,b,h,tree)["verified"])
        new[new_path]="# STEM-05 rewritten"
        with patch.object(a,"read_text",side_effect=renamed):
            self.assertFalse(a.uni_stem01_record_equivalence(lambda *_:diff,b,h,tree)["verified"])

    def test_nonrecord_or_modified_history_rejected(self):
        import json
        from copy import deepcopy
        from unittest.mock import patch
        for case in ("source","ancestry","module","history","tree","truncated"):
            a,b,h,tree,diff,new,read=self.fixture()
            if case=="source": diff["files"][0]["filename"]="web/app.js"
            if case=="ancestry": diff["merge_base_commit"]["sha"]="e"*40
            if case=="module":
                v=json.loads(new["continuity.json"]); v["active_module_id"]="M10"
                new["continuity.json"]=json.dumps(v)
            if case=="history": new["sistema-maestro/stem/STEM-01.md"]="# changed"
            if case=="tree": tree["continuity.json"]="e"*40
            if case=="truncated": diff["total_commits"]=2
            with self.subTest(case=case),patch.object(a,"read_text",side_effect=read):
                self.assertFalse(a.uni_stem01_record_equivalence(lambda *_:diff,b,h,tree)["verified"])

    def test_successor_requires_exact_proof_and_still_checks_contract(self):
        a,baseline,tree,contract=UniAuthorityCurrentClosureTests().fixture()
        head="b"*40
        contract["dependency_boundary"]["consumer_head"]=head
        self.assertFalse(a.reviewed_uni_stem01_current({"UNI":tree},head,contract)["closure_authorized"])
        contract["stem01_record_equivalence"]={"verified":True,"baseline":baseline,"head":head,
            "authority":"STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"}
        result=a.reviewed_uni_stem01_current({"UNI":tree},head,contract)
        self.assertTrue(result["closure_authorized"])
        self.assertFalse(result["reuse_authorized"])
        contract["dependency_boundary"]["authority_dependency_review"]["requires_review"]=True
        self.assertFalse(a.reviewed_uni_stem01_current({"UNI":tree},head,contract)["closure_authorized"])

    def test_appended_notes_and_pointer_updates_preserve_record_scope(self):
        import json
        from unittest.mock import patch
        a,b,h,tree,diff,new,read=self.fixture()
        old=json.loads(new["continuity.json"])
        old["last_verified_commands"]=["old"]
        old.update({"repo_head_sha":"1"*40,"qa_ci_verified_sha":"2"*40,
                    "last_observed_at":"2026-12-29T00:00:00Z","next_action":"old"})
        base=json.dumps(old)
        updated=dict(old)
        updated.update({"repo_head_sha":"3"*40,"qa_ci_verified_sha":"4"*40,
                        "last_observed_at":"2026-12-30T00:00:00Z","next_action":"new",
                        "last_verified_commands":["old","STEM-01 UNI corte"]})
        new["continuity.json"]=json.dumps(updated)
        def read2(get,repo,sha,path):
            if sha==b and path=="continuity.json": return base,"e"*40
            return read(get,repo,sha,path)
        with patch.object(a,"read_text",side_effect=read2):
            self.assertTrue(a.uni_stem01_record_equivalence(lambda *_:diff,b,h,tree)["verified"])
        for field,value in (("active_module_id","M10"),("last_observed_at",5),
                            ("repo_head_sha","not-a-sha"),("next_action",None)):
            bad=dict(updated); bad[field]=value
            new["continuity.json"]=json.dumps(bad)
            with self.subTest(field=field),patch.object(a,"read_text",side_effect=read2):
                self.assertFalse(a.uni_stem01_record_equivalence(lambda *_:diff,b,h,tree)["verified"])
        for commands in (["old","otra nota"],["STEM-01 UNI corte"],
                         ["STEM-01 UNI corte","old","extra"]):
            bad=dict(updated); bad["last_verified_commands"]=commands
            new["continuity.json"]=json.dumps(bad)
            with self.subTest(commands=commands),patch.object(a,"read_text",side_effect=read2):
                self.assertFalse(a.uni_stem01_record_equivalence(lambda *_:diff,b,h,tree)["verified"])


    def test_h27_notes_at_both_ends_keep_previous_block_intact(self):
        import json
        from unittest.mock import patch
        a,b,h,tree,diff,new,read=self.fixture()
        old=json.loads(new["continuity.json"])
        old["last_verified_commands"]=["old1","old2"]
        base=json.dumps(old)
        def read2(get,repo,sha,path):
            if sha==b and path=="continuity.json": return base,"e"*40
            return read(get,repo,sha,path)
        def verdict(commands):
            v=dict(old); v["last_verified_commands"]=commands
            new["continuity.json"]=json.dumps(v)
            with patch.object(a,"read_text",side_effect=read2):
                return a.uni_stem01_record_equivalence(lambda *_:diff,b,h,tree)
        ok=verdict(["Corte STEM UNI curricular x","old1","old2","STEM-01 UNI y"])
        self.assertTrue(ok["verified"])
        self.assertEqual(ok["authority"],"STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE")
        for commands in (["STEM-01 UNI a","old1","STEM-01 UNI b","old2"],
                         ["Corte STEM UNI a","old1","old2 editada","STEM-01 UNI b"],
                         ["Corte STEM UNI a","old2","old1"],
                         ["Corte STEM UNI a","old1"],
                         ["Corte ADM a","old1","old2"],
                         ["Corte STEM UNIx","old1","old2"],
                         ["old1","old2","MM-110 M10 avance"]):
            with self.subTest(commands=commands):
                self.assertFalse(verdict(commands)["verified"])


    def test_h27_whole_sections_inserted_once_outside_sync_block(self):
        import implementation_audit as a
        f=a.uni_record_sections_added
        o="# T\n<!-- stem-sync:v1 -->\n## A\n\nx\n<!-- /stem-sync:v1 -->\n\n## Evo\n\ntexto\n"
        for good in (o+"\n## N\n\nn\n", o.replace("## Evo","## N\n\nn\n\n## Evo"),
                     o.replace("\n","\r\n")+"\r\n## N\r\n",
                     # H-27 cumulative successor: one cut above the policy and one at the end
                     o.replace("## Evo","## N\n\nn\n\n## Evo")+"\n## M\n\nm\n",
                     o+"\n## N\n\nfuera de `stem-sync:v1`\n"):
            with self.subTest(good=good):
                self.assertTrue(f(o.replace("\n","\r\n") if "\r" in good else o,good))
        bad=(o, o.replace("texto","texto editado"), o.replace("texto","te## X\nx\nxto"),
             o.replace("## Evo","nota\n\n## Evo"), o.replace("## Evo","## Evo\n\nnota"),
             o.replace("## Evo\n\ntexto\n","## N\n\nn\n"), o.replace("## Evo","## N\n\n<!-- /stem-sync:v1 -->\n\n## Evo"),
             o[:-3], o.replace("texto","## N\n\nn\n\ntexto"), o.replace("## A","## N\n\nn\n\n## A"))
        for b in bad:
            with self.subTest(bad=b):
                self.assertFalse(f(o,b))


class UniStem07RecordEquivalenceTests(unittest.TestCase):
    def fixture(self):
        import implementation_audit as audit
        baseline=audit.UNI_STEM07_CURRENT["checkout"]; head="b"*40
        tree=dict(audit.STEM07_REVIEW["blobs"])
        c={"repository":audit.REPOS["AP"],"stem":"STEM-07","scope":"Recursos MM110",
           "head":head,"state":"PARCIAL","closure_authorized":False,
           "missing_paths":[],"evidence":None,"branch":"curriculum/mm110"}
        contract={"stem07_record_equivalence":{"verified":True,"baseline":baseline,"head":head,
            "authority":"STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"}}
        return audit,baseline,head,tree,c,contract

    def test_record_successor_restores_scope_without_reuse(self):
        from closure_vigence import native_record
        audit,baseline,head,tree,c,contract=self.fixture()
        scoped=audit.apply_uni_stem07_closure(c,tree,contract)
        self.assertTrue(scoped["closure_authorized"])
        self.assertFalse(scoped["reuse_authorized"])
        self.assertEqual(scoped["checkout"],head)
        self.assertEqual(scoped["reviewed_checkout"],baseline)
        self.assertEqual(c["state"],"IMPLEMENTADO")
        heads={"AP":"a"*40,"UNI":head}
        self.assertIsNotNone(native_record(c,heads["AP"],heads))

    def test_missing_or_mismatched_proof_fails_closed(self):
        from copy import deepcopy
        from closure_vigence import native_record
        audit,baseline,head,tree,c,contract=self.fixture()
        self.assertFalse(audit.reviewed_uni_stem07_current(tree,head)["closure_authorized"])
        for change in ({"verified":False},{"head":"c"*40},{"baseline":"c"*40},
                       {"authority":"OTHER"}):
            proof=dict(contract["stem07_record_equivalence"]); proof.update(change)
            with self.subTest(change=change):
                self.assertFalse(audit.reviewed_uni_stem07_current(
                    tree,head,{"stem07_record_equivalence":proof})["closure_authorized"])
        audit.apply_uni_stem07_closure(c,tree,contract)
        heads={"AP":"a"*40,"UNI":head}
        bad=deepcopy(c); bad["evidence"]["record_equivalence"]["head"]="c"*40
        self.assertIsNone(native_record(bad,heads["AP"],heads))
        bad=deepcopy(c); bad["evidence"]["reviewed_checkout"]="c"*40
        self.assertIsNone(native_record(bad,heads["AP"],heads))
        corrupt=dict(tree); corrupt[next(iter(corrupt))]="c"*40
        self.assertFalse(audit.reviewed_uni_stem07_current(
            corrupt,head,contract)["closure_authorized"])


class UniH25CellReviewTests(unittest.TestCase):
    """H-25: coordinator cell pins aligned to the exact 3cfbe3f receipt."""

    HEAD = "3cfbe3ff85795bfda1677f3506905eeaa901b604"

    def tree(self):
        import implementation_audit as a
        blobs = {}
        for key in ("STEM-09", "STEM-10", "STEM-11", "STEM-12", "STEM-13", "STEM-14", "STEM-15"):
            blobs.update(a.UNI_EXTENDED_REVIEW["cells"][key]["blobs"])
        blobs.update(a.UNI_BASE_REVIEW["cells"]["STEM-04"]["blobs"])
        return {"UNI": blobs}

    def test_extended_and_base_cells_verified_on_exact_head(self):
        import implementation_audit as a
        tree = self.tree()
        self.assertEqual(a.UNI_EXTENDED_REVIEW["checkout"], self.HEAD)
        self.assertEqual(a.UNI_BASE_REVIEW["checkout"], self.HEAD)
        for index in range(9, 16):
            review = a.reviewed_uni_extended_closure(index, tree)
            self.assertTrue(review["closure_authorized"], (index, review.get("reason")))
            self.assertEqual(review["reviewed_provenance"]["tests_run"], 1516)
            self.assertFalse(review["reuse_authorized"])
            self.assertFalse(review["publication_authorized"])
        base = a.reviewed_uni_base_closure(4, tree)
        self.assertTrue(base["closure_authorized"], base.get("reason"))
        self.assertEqual(base["reviewed_provenance"]["module_tests"], 27)
        self.assertFalse(base["reuse_authorized"])

    def test_changed_blob_checkout_or_receipt_fails_closed(self):
        from copy import deepcopy
        from unittest.mock import patch
        import implementation_audit as a
        tree = self.tree()
        broken = dict(tree["UNI"])
        broken["sistema-maestro/stem/uni_receipts.py"] = "c" * 40
        self.assertFalse(a.reviewed_uni_extended_closure(9, {"UNI": broken})["closure_authorized"])
        spec = deepcopy(a.UNI_EXTENDED_REVIEW)
        spec["provenance"]["contracts"]["tests_run"] = 1349
        with patch.object(a, "UNI_EXTENDED_REVIEW", spec):
            self.assertFalse(a.reviewed_uni_extended_closure(9, tree)["closure_authorized"])
        spec = deepcopy(a.UNI_EXTENDED_REVIEW)
        spec["provenance"]["contracts"]["digest"] = "sha256:" + "0" * 64
        with patch.object(a, "UNI_EXTENDED_REVIEW", spec):
            self.assertFalse(a.reviewed_uni_extended_closure(9, tree)["closure_authorized"])
        spec = deepcopy(a.UNI_EXTENDED_REVIEW)
        spec["checkout"] = "337bac441f4efa8b87916af66344af718772386f"
        with patch.object(a, "UNI_EXTENDED_REVIEW", spec):
            self.assertFalse(a.reviewed_uni_extended_closure(9, tree)["closure_authorized"])
        spec = deepcopy(a.UNI_BASE_REVIEW)
        spec["provenance"]["contracts"]["tests_run"] = 1297
        with patch.object(a, "UNI_BASE_REVIEW", spec):
            self.assertFalse(a.reviewed_uni_base_closure(4, tree)["closure_authorized"])
        base_broken = dict(tree["UNI"])
        base_broken["sistema-maestro/scripts/mm110_closure_inventory.py"] = "c" * 40
        self.assertFalse(a.reviewed_uni_base_closure(4, {"UNI": base_broken})["closure_authorized"])


class UniStem05DependencyReceiptTests(unittest.TestCase):
    def valid_receipt(self):
        import implementation_audit as a
        checkout="a"*40
        manifest="b"*40
        inventory="c"*40
        provenance={"contracts":{"run_id":101,"attempt":1},"browser":{"run_id":102,"attempt":1}}
        file_ref={"path":"sistema-maestro/scripts/oracle.py","sha256":"c"*64,"git_blob_sha":"d"*40}
        families=[]
        for i in range(1,68):
            oid=f"mm110-f{i:02d}"
            refs={"contract":{"objective_id":oid,"module_id":f"M{i//7}",
                              "activity_id":f"A{i:02d}","route_id":f"R{i:02d}",
                              "objective_contract_sha256":"a"*64,"module_contract_sha256":"b"*64,
                              "trace_contract_sha256":"c"*64,"activity_contract_sha256":"d"*64,
                              "route_contract_sha256":"e"*64,"acceptance_test_ids":[f"T{i:02d}"],
                              "implementation_files":[file_ref]},
                  "oracle":{"oracle_id":f"O{i:02d}","diagnostic_oracle_id":f"DO{i:02d}",
                            "oracle_contract_sha256":"a"*64,"diagnostic_oracle_contract_sha256":"b"*64,
                            "files":[file_ref],"independent_test_files":[file_ref] if i==1 else []},
                  "fixtures":{"fixture_ids":[f"FX{i:02d}"],"scenario_ids":[f"S{i:02d}"],
                              "item_ids":[f"I{i:02d}"],"acceptance_test_ids":[f"T{i:02d}"],
                              "files":[file_ref]},
                  "components":{"component_ids":[f"C{i:02d}"],"files":[file_ref]},
                  "route":{"route_id":f"R{i:02d}","route_path":f"routes/R{i:02d}.json",
                           "files":[file_ref]},
                  "design":{"design_reference_sha256":"a"*64,"files":[file_ref]},
                  "lab":{"family_sha256":"b"*64,"scenario_ids":[f"S{i:02d}"],
                         "analytical_modules":[file_ref],"analytical_oracle_files":[file_ref],
                         "applicability":{"course_oracle_id":f"CO{i:02d}",
                                          "formative_oracle":"lab.exact/check",
                                          "scenario_test":"test_lab.Scenario.test_case",
                                          "status":"REVIEW_REQUIRED","external_lab":"NOT_PROPOSED",
                                          "certification_transfer":False}},
                  "math_adapter":{"files":[],"equivalence_test_files":[],
                                  "oracle_files":[file_ref],"oracle_equivalence_test_files":[file_ref],
                                  "receipt_projection_files":[file_ref],"receipt_projection_test_files":[file_ref],
                                  "scope_files":[],"projection_function":"mm110_acceptance_receipts.project_amsmath"},
                  "probe":{"group_sha256":"c"*64},
                  "support":{"support_links":[]},"guide":{"supplements_sha256":"d"*64},
                  "source":{"source_refs":[f"SRC{i:02d}"],"source_refs_sha256":"d"*64},
                  "prerequisites":{"prerequisite_ids":[],"module_dependencies":[],
                                   "module_objective_ids":[oid]}}
            families.append({"family":f"F{i:02d}","objective_id":oid,
                             "module_id":f"M{i//7}","prerequisite_ids":[],
                             "module_dependencies":[],"module_objective_ids":[oid],
                             "fingerprint_sha256":f"{i:064x}",
                             "dependency_refs":refs,
                             "suite_fingerprints":{"contracts":f"{i+100:064x}",
                                                   "browser":f"{i+200:064x}"},
                             "suite_environment_fingerprints":{"contracts":f"{i+300:064x}",
                                                               "browser":f"{i+400:064x}"},
                             "complete":True,"missing":[]})
        dependency={"schema":"stem-05-dependency-fingerprint/v2",
                    "aggregation":"SUITE_SPECIFIC_TYPED_DEPENDENCIES_V2",
                    "authority":"DEPENDENCY_FINGERPRINT_DIAGNOSTIC_ONLY_NO_PASS",
                    "graph_complete":True,
                    "baseline":{"last_verified_checkpoint_sha":checkout},
                    "head":{"checkout_sha":checkout},
                    "candidate":{"checkout_sha":checkout},
                    "suite_environments":{"contracts":{"image_os":"ubuntu26","python_version":"3.12.16"},
                                           "browser":{"image_os":"ubuntu24","python_version":"3.12.16"}},
                    "suite_shared_fingerprints":{"contracts":"d"*64,"browser":"e"*64},
                    "shared_fingerprint_sha256":"f"*64,
                    "shared_dependencies":[{"path":"sistema-maestro/requirements-dev.txt",
                                            "sha256":"f"*64,"git_blob_sha":"1"*40}],
                    "families":families,
                    "comparison":{"complete":False,"status":"FIRST_NATIVE_TRACKED_BASELINE",
                                  "family_impacts":[]}}
        receipt={"schema_version":"stem-uni-receipts/v2","status":"OBSERVED",
                 "authority":"DIAGNOSTIC_ONLY_NO_PASS",
                 "selection":"PINNED_PRIOR_VERIFIED_CHECKPOINT",
                 "checkout":checkout,"manifest_blob":manifest,
                 "provenance":provenance,
                 "raw_receipt_schemas":{"baseline":"mm110-suite-receipt/v2",
                                        "head":"mm110-suite-receipt/v2"},
                 "suite_observations":{"contracts":"COMPLETE","browser":"COMPLETE"},
                 "registered_modules_observed":10,"registered_modules_total":10,
                 "lab":{"authority":"DIAGNOSTIC_ONLY_NO_PASS","checkout":checkout,
                        "inventory_blob":inventory,"families_total":67,
                        "families_all_scenarios_observed_ok":67,"scenarios_total":162,
                        "scenarios_observed_ok":162,"browser_receipt_complete":True},
                 "dependency_fingerprints":dependency}
        live={"verified":True,"checkout":checkout,"provenance":provenance}
        spec=deepcopy(a.UNI_RECEIPT_REVIEW)
        spec.update({"manifest_blob":manifest,"lab_inventory_blob":inventory,
                     "modules":10,"families":67,"scenarios":162})
        return receipt,live,spec

    def test_complete_first_baseline_verifies_implementation_not_reuse(self):
        import implementation_audit as a
        receipt,live,spec=self.valid_receipt()
        with patch.object(a,"UNI_RECEIPT_REVIEW",spec):
            result=a.reviewed_uni_receipt_closure(receipt,live)
        self.assertTrue(result["closure_authorized"])
        self.assertEqual("IMPLEMENTATION_SCOPE_VERIFIED",result["status"])
        self.assertEqual(67,result["dependency_fingerprints"]["families"])
        self.assertEqual("FIRST_NATIVE_TRACKED_BASELINE",
                         result["dependency_fingerprints"]["comparison_status"])
        self.assertEqual(1,result["dependency_fingerprints"]["independent_oracle_test_refs"])
        self.assertEqual(1,result["dependency_fingerprints"]["lab_module_refs"])
        self.assertEqual(1,result["dependency_fingerprints"]["lab_analytical_test_refs"])
        self.assertEqual(0,result["dependency_fingerprints"]["math_adapter_implementation_refs"])
        self.assertEqual(0,result["dependency_fingerprints"]["math_adapter_equivalence_test_refs"])
        self.assertEqual(1,result["dependency_fingerprints"]["math_oracle_refs"])
        self.assertEqual(1,result["dependency_fingerprints"]["math_oracle_equivalence_test_refs"])
        self.assertEqual(1,result["dependency_fingerprints"]["math_projection_refs"])
        self.assertEqual(1,result["dependency_fingerprints"]["math_projection_test_refs"])
        self.assertEqual(0,result["dependency_fingerprints"]["math_scope_refs"])
        self.assertFalse(result["reuse_authorized"])
        self.assertFalse(result["certification_transfer"])

    def test_missing_or_mismatched_dependency_evidence_fails_closed(self):
        import implementation_audit as a
        cases=[]
        receipt,live,spec=self.valid_receipt()
        broken=deepcopy(receipt);broken["dependency_fingerprints"]["graph_complete"]=False
        cases.append(broken)
        broken=deepcopy(receipt);broken["dependency_fingerprints"]["families"].pop()
        cases.append(broken)
        broken=deepcopy(receipt);broken["dependency_fingerprints"]["families"][1]["objective_id"]="mm110-f01"
        cases.append(broken)
        broken=deepcopy(receipt);broken["dependency_fingerprints"]["suite_environments"].pop("browser")
        cases.append(broken)
        broken=deepcopy(receipt);broken["dependency_fingerprints"]["families"][0]["suite_fingerprints"].pop("browser")
        cases.append(broken)
        broken=deepcopy(receipt);broken["dependency_fingerprints"]["candidate"]["checkout_sha"]="d"*40
        cases.append(broken)
        broken=deepcopy(receipt);broken["dependency_fingerprints"]["comparison"]["status"]="UNKNOWN"
        cases.append(broken)
        broken=deepcopy(receipt);broken["schema_version"]="stem-uni-receipts/v1"
        cases.append(broken)
        broken=deepcopy(receipt);broken["raw_receipt_schemas"]["head"]="mm110-suite-receipt/v1"
        cases.append(broken)
        broken=deepcopy(receipt);broken["dependency_fingerprints"]["shared_dependencies"][0].pop("git_blob_sha")
        cases.append(broken)
        broken=deepcopy(receipt);broken["dependency_fingerprints"]["families"][0]["dependency_refs"]["contract"]["implementation_files"]=[]
        cases.append(broken)
        broken=deepcopy(receipt);broken["dependency_fingerprints"]["families"][0]["dependency_refs"]["math_adapter"].pop("equivalence_test_files")
        cases.append(broken)
        broken=deepcopy(receipt);broken["dependency_fingerprints"]["families"][0]["suite_environment_fingerprints"].pop("browser")
        cases.append(broken)
        for broken in cases:
            with patch.object(a,"UNI_RECEIPT_REVIEW",spec):
                result=a.reviewed_uni_receipt_closure(broken,live)
            self.assertFalse(result["closure_authorized"],result)

    def test_apply_does_not_promote_cell_when_dependency_graph_is_incomplete(self):
        import implementation_audit as a
        receipt,live,spec=self.valid_receipt()
        receipt["dependency_fingerprints"]["families"].pop()
        cell={"state":"PARCIAL"}
        with patch.object(a,"UNI_RECEIPT_REVIEW",spec):
            result=a.apply_uni_receipt_closure(cell,receipt,live)
        self.assertFalse(result["closure_authorized"])
        self.assertEqual("PARCIAL",cell["state"])
        self.assertFalse(cell.get("closure_authorized",False))

import implementation_audit as audit


class UniStem07CapabilityReceiptTests(unittest.TestCase):
    def fixture(self):
        head="f"*40
        inventory_path="sistema-maestro/stem/mm110-reuse-inventory.json"
        validator_path="sistema-maestro/stem/mm110_inventory.py"
        inventory_blob="a"*40
        validator_blob="b"*40
        continuity_blob="9"*40
        tree={inventory_path:inventory_blob,validator_path:validator_blob,"continuity.json":continuity_blob}
        nodes=[]
        for i in range(30):
            path=f"sistema-maestro/pilot/capability_source_{i:02d}.py"
            blob=f"{i+1:040x}"
            tree[path]=blob
            nodes.append({"id":f"source:local-{i}","kind":"source",
                "repository":"c2melendez/Academia_Play","path":path,"commit":head,
                "blob":blob,"usage":"REUSE_LOCAL"})
        plus="32bf9554f27e2ec2b31275289351a4f8735ac990"
        lite="17aac53d01fd9e30888f825192488defa3fc1544"
        for i,(repo,commit) in enumerate((("c2melendez/precision-lab-plus",plus),
                                           ("c2melendez/precision-lab-plus",plus),
                                           ("c2melendez/precision-lab-lite",lite),
                                           ("c2melendez/precision-lab-lite",lite))):
            nodes.append({"id":f"source:external-{i}","kind":"source","repository":repo,
                "path":f"reference/{i}.tsx","commit":commit,"blob":f"{i+50:040x}",
                "usage":"ADAPT_REFERENCE_ONLY"})
        for i in range(8):
            nodes.append({"id":f"capability:{i}","kind":"capability"})
        edges=[{"from":f"capability:{i%8}","to":f"source:{i%34}","relation":"uses"} for i in range(80)]
        graph={"complete":True,"status":"CANDIDATE_GRAPH_COMPLETE","nodes":nodes,"edges":edges,
               "node_count":len(nodes),"edge_count":len(edges),"sha256":"c"*64}
        names=[
          "test_stem_mm110_inventory.MM110ReuseInventoryTests."+name for name in (
            "test_schema_v1_remains_readable_as_legacy",
            "test_v2_capability_graph_is_complete_and_pinned",
            "test_capability_dependency_cycle_is_rejected",
            "test_engine_remains_unregistered",
            "test_feedback_is_not_exam_help",
            "test_external_precision_lab_reference_is_not_redistributable",
            "test_capability_status_cannot_grant_pass",
            "test_capability_source_cannot_be_missing",
            "test_capability_source_must_match_consumer_head")]
        names += [f"test_stem_mm110_inventory.MM110ReuseInventoryTests.test_case_{i}" for i in range(24)]
        contract_counts={"inventory_validator":33,"pilot_page":3,"guided_bridges":40,
                         "lab_unit_tests":32,"teacher_local":1}
        browser_counts={"f01_area_grid":21,"m1_area_grid":21,"math_input_keyboard":7,
                        "retry_feedback":2,"visual_labs":1,"family_labs":162,
                        "individual_lab_pages":7}
        contracts={"run_id":1,"attempt":1,"job_id":2,"artifact_id":3,
                   "tests_run":1520,"digest":"sha256:"+"d"*64,
                   "test_prefix_counts":contract_counts,"inventory_test_names":names}
        browser={"run_id":4,"attempt":1,"job_id":5,"artifact_id":6,
                 "tests_run":324,"digest":"sha256:"+"e"*64,
                 "test_prefix_counts":browser_counts}
        precision={"authority":"PROVENANCE_ONLY_NO_PASS_NO_REDISTRIBUTION",
          "certification_transfer":False,"repositories":{
            "c2melendez/precision-lab-plus":{"allowed_commits":[plus],"license_status":"UNDECLARED_RESTRICTED"},
            "c2melendez/precision-lab-lite":{"allowed_commits":[lite],"license_status":"UNDECLARED_RESTRICTED"}}}
        reuse={"schema_version":2,"inventory_status":"STATIC_SHARED_CAPABILITY_INVENTORY_REVIEW",
          "consumer_head_sha":head,"tested_checkout":head,"capability_count":8,
          "capability_kinds":["renderer","editor","contextual_keyboard","lab","feedback","runtime","engine"],
          "inventory_blob":inventory_blob,"validator_blob":validator_blob,"capability_graph":graph,
          "precision_lab_provenance":precision,
          "license_statuses":{"c2melendez/precision-lab-plus":"UNDECLARED_RESTRICTED",
                              "c2melendez/precision-lab-lite":"UNDECLARED_RESTRICTED"},
          "pass":False,"product_acceptance":False,"reuse_authorized":False,
          "redistribution_authorized":False,"certification_transfer":False}
        captests={"status":"CURRENT_CONSUMER_E1_MATCHED","current_consumer_e1_matched":True,
                  "checkout":head,"inventory_test_count":33,"contracts":contracts,"browser":browser}
        receipt={"checkout":head,"reuse_inventory":reuse,"capability_test_provenance":captests,
                 "continuity_record":{"repo_head_sha":head,"qa_ci_verified_sha":head,
                    "active_branch":"curriculum/mm110","next_action":"Continue STEM-02","blob":continuity_blob},
                 "continuity_alignment":"ALIGNED",
                 "continuity":{"repo_head_sha":head,"actual_branch_head_sha":head,
                    "qa_ci_verified_sha":head,"branch":"curriculum/mm110","alignment":"ALIGNED",
                    "stale_next_action_ignored":False,"next_action":"Continue STEM-02",
                    "continuity_blob":continuity_blob}}
        live={"verified":True,"checkout":head}
        return head,tree,receipt,live

    def test_exact_head_capability_receipt_verifies_scope(self):
        head,tree,receipt,live=self.fixture()
        result=audit.reviewed_uni_stem07_current_receipt(tree,head,receipt,live)
        self.assertEqual("IMPLEMENTATION_SCOPE_VERIFIED",result["status"])
        self.assertTrue(result["closure_authorized"])
        self.assertTrue(result["current_receipt_verified"])
        self.assertFalse(result["reuse_authorized"])
        self.assertFalse(result["redistribution_authorized"])
        self.assertEqual(8,result["reuse_inventory"]["capability_count"])
        self.assertGreaterEqual(len(result["reviewed_blobs"]),30)

    def test_capability_receipt_rejects_stale_checkout(self):
        head,tree,receipt,live=self.fixture()
        receipt["checkout"]="e"*40
        result=audit.reviewed_uni_stem07_current_receipt(tree,head,receipt,live)
        self.assertFalse(result["closure_authorized"])

    def test_capability_receipt_rejects_unverified_import(self):
        head,tree,receipt,live=self.fixture()
        live["verified"]=False
        result=audit.reviewed_uni_stem07_current_receipt(tree,head,receipt,live)
        self.assertFalse(result["closure_authorized"])

    def test_capability_receipt_rejects_incomplete_graph(self):
        head,tree,receipt,live=self.fixture()
        receipt["reuse_inventory"]["capability_graph"]["complete"]=False
        result=audit.reviewed_uni_stem07_current_receipt(tree,head,receipt,live)
        self.assertFalse(result["closure_authorized"])

    def test_capability_receipt_rejects_unlicensed_external_reuse(self):
        head,tree,receipt,live=self.fixture()
        receipt["reuse_inventory"]["precision_lab_provenance"]["repositories"]["c2melendez/precision-lab-plus"]["license_status"]="LICENSED_REVIEWED"
        result=audit.reviewed_uni_stem07_current_receipt(tree,head,receipt,live)
        self.assertFalse(result["closure_authorized"])

    def test_capability_receipt_rejects_missing_negative_test_witness(self):
        head,tree,receipt,live=self.fixture()
        receipt["capability_test_provenance"]["contracts"]["inventory_test_names"]=[
            t for t in receipt["capability_test_provenance"]["contracts"]["inventory_test_names"]
            if "test_capability_dependency_cycle_is_rejected" not in t]
        result=audit.reviewed_uni_stem07_current_receipt(tree,head,receipt,live)
        self.assertFalse(result["closure_authorized"])

    def test_stale_continuity_requires_exact_record_only_reconciliation(self):
        head,tree,receipt,live=self.fixture()
        receipt["continuity_record"]["repo_head_sha"]="e"*40
        receipt["continuity_alignment"]="STALE_REPO_HEAD_SHA"
        receipt["continuity"].update({"repo_head_sha":"e"*40,"alignment":"STALE_REPO_HEAD_SHA",
                                      "stale_next_action_ignored":True,"next_action":None})
        result=audit.reviewed_uni_stem07_current_receipt(tree,head,receipt,live)
        self.assertFalse(result["closure_authorized"])
        contract={"stem07_record_equivalence":{"verified":True,"baseline":"e"*40,"head":head,
            "authority":"STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"}}
        result=audit.reviewed_uni_stem07_current_receipt(tree,head,receipt,live,contract)
        self.assertTrue(result["closure_authorized"])
        self.assertEqual("RECONCILED",result["continuity_reconciliation"]["status"])

    def test_stale_continuity_does_not_expose_next_action(self):
        head,tree,receipt,live=self.fixture()
        receipt["continuity_alignment"]="STALE_REPO_HEAD_SHA"
        receipt["continuity"].update({"repo_head_sha":"e"*40,"alignment":"STALE_REPO_HEAD_SHA",
                                      "stale_next_action_ignored":True,"next_action":"stale action"})
        result=audit.reviewed_uni_stem07_current_receipt(tree,head,receipt,live,{})
        self.assertFalse(result["closure_authorized"])
