"""Integrated course hub mobile navigation and shared session."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_course_http import Server

class CourseBrowser(unittest.TestCase):
    def test_expansion_route_locked_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    page.get_by_role("link",name="Rutas de números complejos y sistemas").click()
                    expect(page.locator("#start")).to_be_disabled()
                    expect(page.locator("#availability")).to_contain_text("F01, F12, F13, F16")
                    page.locator("#family").select_option("P19-C2")
                    expect(page.locator("#availability")).to_contain_text("P19-C1")
                    expect(page.locator("#family option")).to_have_count(7)
                    for family,dependency in (("P19-C3","P19-C2"),("P19-S1","F34"),("P19-S2","P19-S1"),("P19-S3","F44"),("P19-S4","F28")):
                        page.locator("#family").select_option(family)
                        expect(page.locator("#availability")).to_contain_text(dependency)
                        expect(page.locator("#start")).to_be_disabled()
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)



    def test_expansion_recovery_and_draft_mobile(self):
        from unittest.mock import patch
        from mm110_course_http import Course
        from mm110_expansion_route import INDEX
        sys.path.insert(0,str(ROOT/"tests"))
        from test_mm110_expansion_route import ANS
        with patch.object(Course,"expansion_readiness",return_value=[]):
            with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                try:
                    with sync_playwright() as pw:
                        browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                        base="http://127.0.0.1:"+str(server.server_port);page.goto(base+"/ampliaciones-ruta?family=P19-S1")
                        expect(page.locator("#family")).to_have_value("P19-S1")
                        self.assertTrue(page.request.get(base+"/api/mm110/expansion-route/status").ok)
                        for stage in ("A","B","C1","C1"):
                            page.locator("#start").click()
                            expect(page.locator("#heading")).to_have_text("P19-S1 · "+stage)
                            a=page.request.get(base+"/api/mm110/expansion-route/status").json()["active"]
                            for i,v in enumerate(ANS[a["id"]]):page.locator("#value-"+str(i)).fill(v)
                            reason=INDEX[a["id"]]["reason"]
                            if stage=="C1":reason=(reason+1)%3
                            page.locator('input[name="reason"][value="'+str(reason)+'"]').check()
                            page.reload()
                            expect(page.locator("#draft-note")).to_contain_text("Borrador de respuestas recuperado")
                            self.assertEqual(a,page.request.get(base+"/api/mm110/expansion-route/status").json()["active"])
                            for i,v in enumerate(ANS[a["id"]]):expect(page.locator("#value-"+str(i))).to_have_value(v)
                            expect(page.locator('input[name="reason"][value="'+str(reason)+'"]')).to_be_checked()
                            if stage=="A":
                                page.locator("#value-0").fill("2,1,8;1,-1,1")
                                page.locator("#submit").click()
                                expect(page.locator("#guided-row-0")).to_contain_text("Revisa esta parte")
                                expect(page.locator("#guided-row-1")).to_contain_text("Construcción correcta")
                                expect(page.locator("#value-0")).to_have_attribute("aria-invalid","true")
                                expect(page.locator("#value-0")).to_be_focused()
                                page.locator("#value-0").fill(ANS[a["id"]][0])
                                expect(page.locator("#guided-row-0")).to_be_hidden()
                                wrong=(reason+1)%3
                                page.locator('input[name="reason"][value="'+str(wrong)+'"]').check()
                                page.locator("#submit").click()
                                expect(page.locator("#reason-review")).to_be_visible()
                                expect(page.locator('input[name="reason"][value="'+str(wrong)+'"]')).to_be_focused()
                                page.locator('input[name="reason"][value="'+str(reason)+'"]').check()
                                expect(page.locator("#reason-review")).to_be_hidden()
                                print("MM110_P1919_GUIDED_BROWSER field diagnostics, invalidation and focus; guided retry without credit",flush=True)
                            elif stage=="C1":
                                expect(page.locator("[id^='guided-row-']")).to_have_count(0)
                            page.locator("#submit").click()
                            expect(page.locator("#next")).to_be_focused()
                            self.assertIsNone(page.evaluate("(key)=>sessionStorage.getItem(key)","mm110-route-draft:"+a["attempt_id"]))
                            page.locator("#next").click()
                            expect(page.locator("#availability")).to_be_focused()
                        expect(page.locator("#start")).to_be_disabled()
                        expect(page.locator("#availability")).to_contain_text("Etapa C1 sin variantes inéditas")
                        expect(page.locator("#recovery")).to_contain_text("no repone variantes")
                        before=page.request.get(base+"/api/mm110/expansion-route/status").json()
                        expect(page.locator("#review-link")).to_have_attribute("href","/ampliaciones?family=P19-S1")
                        page.locator("#review-link").click()
                        expect(page.locator("#family")).to_have_value("P19-S1")
                        page.locator("#start").click()
                        page.locator("#guide-toggle").click()
                        for i,v in enumerate(("4","12","3","2")):page.locator("#value-"+str(i)).fill(v)
                        page.locator("#submit").click()
                        expect(page.locator("#feedback")).to_contain_text("sin crédito")
                        page.locator("#return-route").click()
                        expect(page.locator("#family")).to_have_value("P19-S1")
                        expect(page.locator("#start")).to_be_disabled()
                        self.assertEqual(before,page.request.get(base+"/api/mm110/expansion-route/status").json())
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        self.assertEqual([],result["violations"])
                        print("MM110_P1917_RECOVERY tab-local draft reload; no-credit targeted review; durable exhaustion; keyboard focus; mobile axe",flush=True)
                        browser.close()
                finally:server.shutdown();thread.join(timeout=5)

    def test_expansion_route_structured_mobile(self):
        """Real HTTP, store and oracle; isolate native readiness only.
        P19.6 HTTP integration separately proves authentic native prerequisites.
        Expansion dependencies are still checked from the actual persistent store.
        """
        from unittest.mock import patch
        from mm110_course_http import Course
        from mm110_expansion_route import INDEX, FAMILIES
        sys.path.insert(0,str(ROOT/"tests"))
        from test_mm110_expansion_route import ANS
        original=Course.expansion_readiness
        def expansion_only(course,learner,family):
            return [f for f in original(course,learner,family) if f.startswith("P19-")]
        with patch.object(Course,"expansion_readiness",expansion_only):
            with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                try:
                    with sync_playwright() as pw:
                        browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                        base="http://127.0.0.1:"+str(server.server_port);page.goto(base+"/ampliaciones-ruta")
                        expect(page.locator("#family option")).to_have_count(7)
                        expect(page.locator("#start")).to_be_enabled()
                        for family in FAMILIES:
                            page.locator("#family").select_option(family)
                            expect(page.locator("#start")).to_be_enabled()
                            for stage in ("A","B","C1","C2","T"):
                                print("MM110_P199_BROWSER_STAGE",family,stage,flush=True)
                                page.locator("#start").click()
                                expect(page.locator("#heading")).to_have_text(family+" · "+stage)
                                a=page.request.get(base+"/api/mm110/expansion-route/status").json()["active"]
                                self.assertEqual(stage,a["stage"])
                                self.assertNotIn("checks",a);self.assertNotIn("reason",a)
                                if stage=="A":
                                    page.reload()
                                    expect(page.locator("#heading")).to_have_text(family+" · "+stage)
                                    self.assertEqual(a["attempt_id"],page.request.get(base+"/api/mm110/expansion-route/status").json()["active"]["attempt_id"])
                                for i,(field,answer) in enumerate(zip(a["fields"],ANS[a["id"]])):
                                    raw=page.locator("#value-"+str(i))
                                    kind=field["format"]
                                    if kind=="complex":
                                        # A structured complex entry; free text remains available for equivalent forms.
                                        if a["id"]=="P19-C1-A-1" and i==0:
                                            cells=[["6","2"]]
                                        else:
                                            raw.fill(answer);continue
                                    elif answer=="vacío" and kind in ("affine2","affine3","pairs"):
                                        cells=[]
                                    else:
                                        cells=[v.split(",") for v in answer.split(";")]
                                    if "source_rows" in field or "previous_field" in field:
                                        page.locator("#matrix-load-"+str(i)).click()
                                        expect(raw).to_have_value("")
                                        if "source_rows" in field:
                                            source=field["source_rows"]
                                        else:
                                            source=[r.split(",") for r in ANS[a["id"]][field["previous_field"]].split(";")]
                                        for j,row in enumerate(source):
                                            for k,value in enumerate(row):
                                                expect(page.locator("#builder-"+str(i)+"-"+str(j)+"-"+str(k))).to_have_value(str(value))
                                        # Perform the actual requested row operations via guided controls.
                                        operations=([(0,1,"1")] if family=="P19-S1" else [(1,0,"-2"),(2,0,"-1")] if i==0 else [(2,1,"-1")])
                                        for target,origin,factor in operations:
                                            page.locator("#matrix-op-"+str(i)).select_option("add")
                                            page.locator("#matrix-target-"+str(i)).select_option(str(target))
                                            page.locator("#matrix-source-"+str(i)).select_option(str(origin))
                                            page.locator("#matrix-factor-"+str(i)).fill(factor)
                                            page.locator("#matrix-apply-"+str(i)).click()
                                        for j,row in enumerate(cells):
                                            for k,value in enumerate(row):
                                                expect(page.locator("#builder-"+str(i)+"-"+str(j)+"-"+str(k))).to_have_value(value)
                                        expect(raw).to_have_value("")
                                        print("MM110_P1915_MATRIX_BUILD",family,i,flush=True)
                                    count=page.locator("#builder-count-"+str(i))
                                    if count.count():count.select_option(str(len(cells)))
                                    for j,row in enumerate(cells):
                                        for k,value in enumerate(row):
                                            cell=page.locator("#builder-"+str(i)+"-"+str(j)+"-"+str(k))
                                            if cell.evaluate("e=>e.tagName")== "SELECT":cell.select_option(value)
                                            else:cell.fill(value)
                                    if stage in ("C1","C2","T"):
                                        expect(page.locator(".math-preview")).to_have_count(0)
                                    if kind=="row4":
                                        self.assertEqual(4,len(cells[0]))
                                        expect(page.locator("#builder-"+str(i)+" input")).to_have_count(4)
                                        expect(page.locator("#builder-"+str(i))).to_contain_text("Constante")
                                    if kind=="membership":
                                        self.assertEqual(5,len(cells))
                                        expect(page.locator("#builder-"+str(i)+" select")).to_have_count(5)
                                        expect(page.locator("#preview-"+str(i))).to_have_count(0)
                                    if stage in ("A","B") and kind in ("complex","roots","roots4","pairs","region","affine2","rows2","rows3"):
                                        preview=page.locator("#preview-"+str(i))
                                        expect(preview).to_be_visible()
                                        if kind.startswith("rows"):
                                            table=preview.locator("table")
                                            expect(table.locator("tbody tr")).to_have_count(len(cells))
                                            if stage=="A":
                                                page.locator("#matrix-op-"+str(i)).select_option("add")
                                                page.locator("#matrix-target-"+str(i)).select_option("0")
                                                page.locator("#matrix-source-"+str(i)).select_option("1")
                                                page.locator("#matrix-factor-"+str(i)).fill("1/2")
                                                page.locator("#matrix-apply-"+str(i)).click()
                                                expect(raw).to_have_value("")
                                                page.locator("#matrix-factor-"+str(i)).fill("-1/2")
                                                page.locator("#matrix-apply-"+str(i)).click()
                                                for j,row in enumerate(cells):
                                                    for k,value in enumerate(row):
                                                        expect(page.locator("#builder-"+str(i)+"-"+str(j)+"-"+str(k))).to_have_value(value)
                                        else:
                                            expect(preview.locator("svg")).to_be_visible()
                                            if kind=="region":
                                                # SVG horizontal/vertical lines have a zero-size
                                                # geometric dimension despite a painted stroke.
                                                # Check the visible SVG, actual segment length,
                                                # computed paint and ordering, not bbox visibility.
                                                strict=preview.locator("line[data-boundary='strict']")
                                                inclusive=preview.locator("line[data-boundary='inclusive']")
                                                expected_strict=sum(row[3] in ("<",">") for row in cells)
                                                expect(strict).to_have_count(expected_strict)
                                                expect(inclusive).to_have_count(len(cells)-expected_strict)
                                                expect(preview.locator("line[data-boundary-underlay='strict']")).to_have_count(expected_strict)
                                                evidence=preview.locator("svg").evaluate("""svg=>{
                                                    const lines=[...svg.querySelectorAll("line[data-boundary]")];
                                                    return lines.map(e=>{
                                                        const s=getComputedStyle(e),u=e.previousElementSibling;
                                                        return {type:e.dataset.boundary,length:e.getTotalLength(),
                                                            horizontal:e.y1.baseVal.value===e.y2.baseVal.value,
                                                            dash:s.strokeDasharray,stroke:s.stroke,width:parseFloat(s.strokeWidth),
                                                            displayed:s.display!=="none"&&s.visibility==="visible"&&Number(s.opacity)>0&&Number(s.strokeOpacity)>0,
                                                            underlay:u?.dataset.boundaryUnderlay==="strict"&&
                                                                ["x1","x2","y1","y2"].every(k=>u.getAttribute(k)===e.getAttribute(k))&&
                                                                getComputedStyle(u).stroke==="rgb(255, 255, 255)"&&
                                                                parseFloat(getComputedStyle(u).strokeWidth)>parseFloat(s.strokeWidth)}
                                                    })
                                                }""")
                                                self.assertEqual(["inclusive"]*(len(cells)-expected_strict)+["strict"]*expected_strict,[v["type"] for v in evidence])
                                                for v in evidence:
                                                    self.assertTrue(v["displayed"] and v["length"]>0 and v["width"]>0 and v["stroke"]!="none",v)
                                                    if v["type"]=="strict":
                                                        self.assertNotEqual("none",v["dash"])
                                                        self.assertTrue(v["underlay"],v)
                                                    else:self.assertEqual("none",v["dash"])
                                                if stage=="A":
                                                    self.assertTrue(any(v["horizontal"] and v["type"]=="strict" for v in evidence))
                                                    expect(preview.locator("polygon")).to_have_count(1)
                                                else:
                                                    # Contradictory coincident boundaries have no
                                                    # positive-area shading; strict remains on top.
                                                    expect(preview.locator("polygon")).to_have_count(0)
                                                    self.assertEqual("strict",evidence[-1]["type"])
                                                expect(preview.locator(".preview-description")).to_contain_text("no decide factibilidad ni acotación")
                                                print("MM110_P1910_REGION_PAINT",stage,evidence,flush=True)
                                            elif kind=="pairs" and cells:
                                                expect(preview.locator("circle")).to_have_count(len(cells))
                                            elif kind=="complex":
                                                expect(preview.locator("circle")).to_have_count(1)
                                    if family=="P19-C3" and stage=="A" and i==0:
                                        raw.fill("1,0,1")
                                        page.locator("#builder-0-0-0").fill("")
                                        page.locator("#builder-apply-0").click()
                                        expect(raw).to_have_value("1,0,1")
                                        expect(page.locator("#builder-0 .builder-status")).to_contain_text("Completa")
                                        page.locator("#builder-0-0-0").fill(cells[0][0])
                                    page.locator("#builder-apply-"+str(i)).click()
                                    expect(page.locator("#builder-"+str(i)+" .builder-status")).to_contain_text("Aún no se ha evaluado")
                                    if kind!="complex":expect(raw).to_have_value(answer)
                                    else:expect(raw).to_have_value("(6)+(2)*i")
                                if stage=="A":
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"),family)
                                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                                    self.assertEqual([],result["violations"],family)
                                reason=INDEX[a["id"]]["reason"]
                                page.locator('input[name="reason"][value="'+str(reason)+'"]').check()
                                page.locator("#submit").click()
                                expect(page.locator("#feedback")).to_contain_text("Respuesta aceptada")
                                expect(page.locator("#next")).to_be_focused()
                                page.locator("#next").click()
                                expect(page.locator("#setup")).to_be_visible()
                                expect(page.locator("#family")).to_have_value(family)
                                if stage!="T":expect(page.locator("#start")).to_be_enabled()
                        report=page.request.get(base+"/api/mm110/expansion-route/status").json()
                        self.assertTrue(all(f["completed"] and f["autonomous_evidence"]==3 for f in report["families"]))
                        print("MM110_P197_STRUCTURED_BROWSER 35 real stages; seven families; native readiness isolated; exact server grading; structured and free entry; 320px; reload and axe",flush=True)
                        print("MM110_P198_PREVIEWS guided complex/roots/pairs/regions and exact reversible matrix operations; family preserved on reload; no exam previews",flush=True)
                        from test_mm110_expansion_exam import ANS as EXAM_ANS
                        from mm110_expansion_exam import INDEX as EXAM_INDEX
                        page.goto(base+"/ampliaciones-examen")
                        expect(page.locator("#start")).to_be_enabled()
                        page.locator("#start").click()
                        expect(page.locator("#heading")).to_have_text("P19-C1 · E")
                        for n,family in enumerate(FAMILIES):
                            print("MM110_P199_BROWSER_EXAM",family,flush=True)
                            expect(page.locator("#heading")).to_have_text(family+" · E")
                            state=page.request.get(base+"/api/mm110/expansion-exam/status").json()
                            self.assertIsNone(state["review"])
                            if n==3:
                                page.reload()
                                expect(page.locator("#heading")).to_have_text(family+" · E")
                                self.assertEqual(state,page.request.get(base+"/api/mm110/expansion-exam/status").json())
                            a=state["exam"]["current"]
                            expect(page.locator(".math-preview")).to_have_count(0)
                            for i,value in enumerate(EXAM_ANS[a["id"]]):page.locator("#value-"+str(i)).fill(value)
                            reason=EXAM_INDEX[a["id"]]["reason"]
                            if n==0:reason=(reason+1)%3
                            page.locator('input[name="reason"][value="'+str(reason)+'"]').check()
                            page.locator("#submit").click()
                            expect(page.locator("#feedback")).to_have_text("Respuesta registrada. El resultado se mostrará al finalizar.")
                            expect(page.locator("#exam-review")).to_be_hidden()
                            page.locator("#next").click()
                        expect(page.locator("#exam-finish")).to_be_visible()
                        page.reload()
                        expect(page.locator("#exam-finish")).to_be_visible()
                        expect(page.locator("#exam-review")).to_be_hidden()
                        page.locator("#exam-finish").click()
                        expect(page.locator("#exam-score")).to_contain_text("6 de 7")
                        expect(page.locator("#exam-review-title")).to_be_focused()
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                        page.reload()
                        expect(page.locator("#exam-score")).to_contain_text("6 de 7")
                        print("MM110_P197_EXAM_BROWSER mobile; delayed review; incorrect reason; persisted score; no grade during exam",flush=True)
                        browser.close()
                finally:server.shutdown();thread.join(timeout=5)

    def test_expansion_foundations_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    page.get_by_role("link",name="Explorar fundamentos de las ampliaciones").click()
                    expect(page.locator("#family option")).to_have_count(7)
                    page.locator("#family").select_option("P19-S4")
                    page.locator("#start").click();expect(page.locator("#title")).to_be_focused()
                    page.locator("#guide-toggle").click()
                    expect(page.locator("#guide-step-0")).to_have_count(0)
                    for i,v in enumerate(("1","1","0","1")):page.locator("#value-"+str(i)).fill(v)
                    page.get_by_role("button",name="Comprobar construcción").click()
                    expect(page.locator("#value-1")).to_be_focused()
                    expect(page.locator("#row-1")).to_have_text("Revisar")
                    page.locator("#value-1").fill("0")
                    page.get_by_role("button",name="Comprobar construcción").click()
                    expect(page.locator("#feedback")).to_contain_text("Construcción correcta")
                    expect(page.locator("#feedback")).to_contain_text("sin crédito")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    print("MM110_P193_FOUNDATION_BROWSER 320px; corrective feedback; no credit",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)



    def test_expansion_foundations_progressive_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base+"/ampliaciones")
                    expect(page.locator("#family option")).to_have_count(7)
                    before=page.request.get(base+"/api/mm110/status").json()
                    def open_case(family,key):
                        page.locator("#family").select_option(family)
                        page.locator("#exercise").select_option(family+"-"+key)
                        page.locator("#start").click()
                        expect(page.locator("#guide-step-0")).to_be_visible()
                        expect(page.locator("#guide-step-1")).to_be_hidden()
                    def fill(values):
                        for i,v in values.items():page.locator("#value-"+str(i)).fill(v)
                    def advance():
                        page.locator("#guide-check-0").click()
                        expect(page.locator("#guide-step-1")).to_be_visible()
                        expect(page.locator("#guide-title-1")).to_be_focused()
                    def finish(values):
                        fill(values);page.locator("#guide-check-1").click()
                        expect(page.locator("#submit")).to_be_visible()
                        page.locator("#submit").click()
                        expect(page.locator("#feedback")).to_contain_text("Construcción correcta")
                        expect(page.locator("#feedback")).to_contain_text("sin crédito")
                    open_case("P19-C1","1")
                    expect(page.locator(".product-grid input")).to_have_count(4)
                    fill({0:"8",1:"-4",2:"6",3:"-3"})
                    page.locator("#guide-check-0").click()
                    expect(page.locator("#value-3")).to_be_focused()
                    expect(page.locator("#guide-step-1")).to_be_hidden()
                    fill({3:"3"});advance()
                    fill({4:"11",5:"2"})
                    fill({0:"7"});expect(page.locator("#guide-step-1")).to_be_hidden()
                    fill({0:"8"});advance()
                    finish({4:"11",5:"2"})
                    page.locator("#guide-toggle").click()
                    expect(page.locator("#guide-step-0")).to_have_count(0)
                    expect(page.locator("#value-4")).to_have_value("11")
                    expect(page.locator("#submit")).to_be_visible()
                    page.locator("#guide-toggle").click()
                    expect(page.locator("#guide-step-1")).to_be_hidden()
                    expect(page.locator("#value-0")).to_have_value("8")
                    open_case("P19-C1","2")
                    fill({0:"9",1:"7",2:"5"});advance();finish({3:"9/5",4:"7/5"})
                    for key,first,last in (("1","-16",{1:"3",2:"2",3:"2"}),("2","0",{1:"-2",2:"0",3:"1"})):
                        open_case("P19-C2",key)
                        expect(page.locator("#discriminant-graph")).to_be_hidden()
                        fill({0:first});advance()
                        expect(page.locator("#discriminant-graph")).to_be_visible()
                        finish(last)
                    for key,coef,D,last in (("1",["1","-1","-6"],"25",{1:"-2",2:"-2",3:"3",4:"3"}),("2",["1","-4","4"],"0",{1:"2",2:"4",3:"1"})):
                        open_case("P19-S3",key)
                        for i,v in enumerate(coef):page.locator("#difference-"+str(i)).fill(v if i!=1 else "0")
                        fill({0:D});page.locator("#guide-check-0").click()
                        expect(page.locator("#difference-1")).to_be_focused()
                        expect(page.locator("#guide-step-1")).to_be_hidden()
                        page.locator("#difference-1").fill(coef[1]);advance()
                        with page.expect_request(lambda req: req.url.endswith("/expansion-foundations/check") and req.method=="POST" and all(v!="" for v in req.post_data_json["values"])) as final_request:
                            finish(last)
                        payload=final_request.value.post_data_json
                        self.assertEqual([D]+list(last.values()),payload["values"])
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        self.assertEqual([],result["violations"])
                    self.assertEqual(before,page.request.get(base+"/api/mm110/status").json())
                    print("MM110_P1912_GUIDED six original constructions; server partial checks; error correction; withdrawal; real graphs after D; difference coefficients; no credit; mobile axe",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)


    def test_expansion_foundations_remaining_guided_mobile(self):
        sys.path.insert(0,str(ROOT/"tests"))
        from test_mm110_expansion_foundations import ANSWERS
        scenarios=(
            ("P19-C3-1",((0,1),(2,3)),{1:("9","4")}),
            ("P19-C3-2",((1,2,3),(0,)),{}),
            ("P19-S1-1",((0,1),(2,3)),{0:("0",)}),
            ("P19-S1-2",((0,1),(2,)),{0:("0","0","0","1")}),
            ("P19-S2-1",((2,),(1,),(0,)),{}),
            ("P19-S2-2",((0,1),(2,)),{0:("0","0","0","0","1")}),
            ("P19-S4-1",((0,1),(2,3)),{0:("6","1","0","0","6","1")}),
            ("P19-S4-2",((0,1),(2,3)),{0:("3","0","1","1")}),
        )
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base+"/ampliaciones")
                    expect(page.locator("#family option")).to_have_count(7)
                    before=page.request.get(base+"/api/mm110/status").json()
                    catalog=page.request.get(base+"/api/mm110/expansion-foundations").json()
                    self.assertEqual(14,len(catalog["cases"]))
                    for ident,steps,aux in scenarios:
                        print("MM110_P1913_CASE",ident,flush=True)
                        page.locator("#family").select_option(ident.rsplit("-",1)[0])
                        page.locator("#exercise").select_option(ident)
                        page.locator("#start").click()
                        expect(page.locator("#guide-step-0")).to_be_visible()
                        expect(page.locator("#submit")).to_be_hidden()
                        for n,ids in enumerate(steps):
                            expect(page.locator("#guide-step-"+str(n))).to_be_visible()
                            if n+1<len(steps):expect(page.locator("#guide-step-"+str(n+1))).to_be_hidden()
                            for j in ids:page.locator("#value-"+str(j)).fill(ANSWERS[ident][j])
                            if n in aux:
                                for j,v in enumerate(aux[n]):page.locator("#aux-"+str(j)).fill(v)
                                # A mathematically wrong auxiliary value must prevent advance.
                                page.locator("#aux-0").fill(str(int(aux[n][0])+1))
                                page.locator("#guide-check-"+str(n)).click()
                                expect(page.locator("#aux-0")).to_be_focused()
                                expect(page.locator("#aux-status")).to_contain_text("Revisa")
                                page.locator("#aux-0").fill(aux[n][0])
                            else:
                                j=ids[0];page.locator("#value-"+str(j)).fill(str(int(ANSWERS[ident][j])+1))
                                page.locator("#guide-check-"+str(n)).click()
                                expect(page.locator("#value-"+str(j))).to_be_focused()
                                page.locator("#value-"+str(j)).fill(ANSWERS[ident][j])
                            page.locator("#guide-check-"+str(n)).click()
                            if n+1<len(steps):expect(page.locator("#guide-title-"+str(n+1))).to_be_focused()
                            else:expect(page.locator("#submit")).to_be_focused()
                        with page.expect_request(lambda req:req.url.endswith("/expansion-foundations/check") and req.method=="POST") as final_request:
                            page.locator("#submit").click()
                            expect(page.locator("#feedback")).to_contain_text("Construcción correcta")
                        self.assertEqual(ANSWERS[ident],final_request.value.post_data_json["values"])
                        expect(page.locator("#feedback")).to_contain_text("sin crédito")
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"),ident)
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        self.assertEqual([],result["violations"],ident)
                        # Editing an accepted prerequisite invalidates dependent stages.
                        first=steps[0][0]
                        page.locator("#value-"+str(first)).fill(str(int(ANSWERS[ident][first])+1))
                        expect(page.locator("#guide-step-1")).to_be_hidden()
                        expect(page.locator("#submit")).to_be_hidden()
                        expect(page.locator("#feedback")).to_have_text("")
                        page.locator("#value-"+str(first)).fill(ANSWERS[ident][first])
                        page.locator("#guide-toggle").click()
                        expect(page.locator("#guide-step-0")).to_have_count(0)
                        for j,v in enumerate(ANSWERS[ident]):expect(page.locator("#value-"+str(j))).to_have_value(v)
                        page.locator("#submit").click()
                        expect(page.locator("#feedback")).to_contain_text("Construcción correcta")
                    self.assertEqual(before,page.request.get(base+"/api/mm110/status").json())
                    print("MM110_P1913_GUIDED eight remaining foundations; exact partial checks; local auxiliary witnesses and reduction; three-stage substitution; invalidation and free entry; unchanged mastery; mobile axe",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_guided_bridge_build_and_withdraw_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url)
                    page.get_by_role("link",name="Explorar puentes conceptuales").click()
                    expect(page.locator("#family option")).to_have_count(148)
                    expect(page.locator("#bridge-progress")).to_contain_text("0 de 148 recorridos terminados; 0 en curso; 148 sin iniciar")
                    expect(page.locator('#family option[value="F05-cubo"]')).to_have_count(1)
                    page.locator("#family").select_option("F04")
                    page.locator("#start").click()
                    expect(page.locator("#phase")).to_contain_text("Predicción")
                    expect(page.locator("#cell-0")).to_have_count(0)
                    expect(page.locator("#title")).to_be_focused()
                    expect(page.locator("#bridge-progress")).to_contain_text("0 de 148 recorridos terminados; 1 en curso; 147 sin iniciar")
                    expect(page.locator("#bridge-selection")).to_contain_text("Predicción")
                    expect(page.locator("#title")).to_have_attribute("aria-describedby","phase stimulus")
                    page.locator("#answer").fill("11")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    expect(page.locator(".diagram svg")).to_be_visible()
                    page.set_viewport_size({"width":320,"height":844})
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.set_viewport_size({"width":390,"height":844})
                    page.locator("#text-only").check()
                    expect(page.locator(".diagram")).to_be_hidden()
                    expect(page.locator("#cell-0")).to_be_visible()
                    page.locator("#text-only").uncheck()
                    expect(page.locator(".diagram svg")).to_be_visible()
                    page.locator("#text-only").check()
                    for i,v in enumerate(("2","8","3","-12")):page.locator("#cell-"+str(i)).fill(v)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-2")).to_have_attribute("aria-invalid","true")
                    expect(page.locator("#row-status-2")).to_have_text("Revisar")
                    expect(page.locator("#cell-2")).to_have_attribute("aria-describedby","row-status-2")
                    expect(page.locator("#cell-2")).to_be_focused()
                    page.keyboard.press("ControlOrMeta+a")
                    page.keyboard.type("1/0")
                    page.locator("#submit").click()
                    expect(page.locator("#row-status-2")).to_contain_text("denominador distinto de cero")
                    expect(page.locator("#cell-2")).to_be_focused()
                    expect(page.locator("#cell-0")).to_have_value("2")
                    expect(page.locator("#cell-1")).to_have_value("8")
                    expect(page.locator("#cell-3")).to_have_value("-12")
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    page.keyboard.press("ControlOrMeta+a")
                    page.keyboard.type("-3")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    expect(page.locator(".diagram")).to_be_hidden()
                    correct=page.get_by_label("Cada término de un factor multiplica cada término del otro.",exact=True)
                    expect(page.locator("#reason-group")).to_have_attribute("aria-describedby","feedback")
                    wrong=page.locator('input[name="reason"][value="'+("1" if correct.get_attribute("value")=="0" else "0")+'"]')
                    wrong.check()
                    page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa la justificación")
                    expect(wrong).to_be_enabled()
                    expect(wrong).to_be_checked()
                    expect(wrong).to_be_focused()
                    expect(page.locator("#form")).to_have_attribute("aria-busy","false")
                    expect(wrong).to_have_attribute("aria-describedby","feedback")
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    expect(page.locator(".diagram")).to_be_hidden()
                    correct.check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    expect(page.locator("#fields")).to_contain_text("2x²+5x-12")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator(".diagram")).to_have_count(0)
                    expect(page.locator("#fields")).not_to_contain_text("2x²+5x-12")
                    page.reload()
                    expect(page.locator("#family")).to_have_value("F04")
                    expect(page.locator("#bridge-selection")).to_contain_text("Retiro")
                    page.locator("#family").select_option("F04")
                    page.locator("#start").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    page.locator("#answer").fill("-13")
                    page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    expect(page.locator("#bridge-progress")).to_contain_text("1 de 148 recorridos terminados; 0 en curso; 147 sin iniciar")
                    expect(page.locator('#family option[value="F04"]')).to_contain_text("Recorrido terminado")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("MM110_BRIDGE_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                    self.assertEqual([],result["violations"])
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.locator("#family").select_option("F05-cubo")
                    page.locator("#start").click()
                    expect(page.locator("#title")).to_contain_text("cubo")
                    page.locator("#answer").fill("-84")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    for i,v in enumerate(("8","-84","294","-343")):page.locator("#cell-"+str(i)).fill(v)
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("Los coeficientes de un cubo provienen de multiplicar tres factores, con multiplicidades 1,3,3,1.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    page.locator("#answer").fill("18")
                    page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    page.locator("#family").select_option("F09-division")
                    page.locator("#start").click()
                    expect(page.locator("#phase")).to_contain_text("Predicción")
                    expect(page.locator("#answer")).to_have_attribute("aria-describedby","answer-format")
                    page.locator("#answer").fill("[-7,-7] union [-2,-2] union [5,5]")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    expect(page.locator("#cell-0")).to_have_attribute("aria-describedby","row-format-0 row-status-0")
                    expect(page.locator("#row-format-0")).to_contain_text("Usa intervalos")
                    for i,v in enumerate(("[5,5]","[-2,-2]","[-7,-7]","2","[-7,-7] union [-2,-2] union [5,5]")):page.locator("#cell-"+str(i)).fill(v)
                    page.locator("#cell-0").fill("[5,5")
                    page.locator("#submit").click()
                    expect(page.locator("#row-status-0")).to_contain_text("extremos racionales")
                    expect(page.locator("#cell-0")).to_be_focused()
                    expect(page.locator("#cell-1")).to_have_value("[-2,-2]")
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    page.locator("#cell-0").fill("[5,5]")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("El divisor debe estar definido y ser distinto de cero, además de las restricciones del dividendo.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    page.locator("#answer").fill("[-8,-8] union [1,1] union [4,4]")
                    page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    page.locator("#family").select_option("F09-division-desarrollada")
                    page.locator("#start").click()
                    expect(page.locator("#phase")).to_contain_text("Predicción")
                    page.locator("#answer").fill("[-6,-6] union [-5,-5] union [2,2] union [3,3] union [4,4]")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    for i,v in enumerate(["[-6,-6] union [4,4]","[3,3] union [4,4]","[-6,-6] union [2,2]","[-6,-6] union [-5,-5]","11","30","-5","6","[-6,-6] union [-5,-5] union [2,2] union [3,3] union [4,4]"]):page.locator("#cell-"+str(i)).fill(v)
                    page.locator("#cell-8").fill("[2,2] union [3,3]")
                    page.locator("#submit").click()
                    expect(page.locator("#cell-8")).to_have_attribute("aria-invalid","true")
                    expect(page.locator("#cell-8")).to_be_focused()
                    page.locator("#cell-8").fill("[-6,-6] union [-5,-5] union [2,2] union [3,3] union [4,4]")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("Primero se factorizan los cuatro polinomios; los ceros de ambos denominadores y del numerador del divisor se excluyen antes de cancelar.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    page.locator("#answer").fill("[-4,-4] union [-3,-3] union [1,1] union [4,4] union [5,5]")
                    page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    print("MM110_P20_F09_BROWSER expanded division, corrected missing exclusions and unaided withdrawal",flush=True)
                    page.locator("#family").select_option("F19-filtro-signo")
                    page.locator("#start").click()
                    expect(page.locator("#phase")).to_contain_text("Predicción")
                    page.locator("#answer").fill("[-3,-3] union [2,2]")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    for i,v in enumerate(("[-10/3,inf)","[-2,inf)","[-3,-3] union [2,2]","[-3,-3] union [2,2]")):page.locator("#cell-"+str(i)).fill(v)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-3")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-3").fill("[2,2]")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("Cuadrar puede introducir candidatos; el miembro derecho debe ser no negativo y verificarse la igualdad original.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    page.locator("#answer").fill("[0,0] union [1,1]")
                    page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    page.locator("#family").select_option("F26-diferencia-racional")
                    page.locator("#start").click()
                    expect(page.locator("#phase")).to_contain_text("Predicción")
                    page.locator("#answer").fill("[-4,-4] union [7,7]")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    expect(page.locator(".diagram svg")).to_be_visible()
                    for i,v in enumerate(("[-4,-4] union [7,7]","2","19","[-19/2,-19/2]","[-19/2,-4] union (7,inf)")):page.locator("#cell-"+str(i)).fill(v)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-4")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-4").fill("[-19/2,-4) union (7,inf)")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("Se lleva todo a un miembro y se analiza el signo del cociente en su dominio original.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator(".diagram")).to_have_count(0)
                    page.locator("#answer").fill("(-17,-6) union (5,inf)")
                    page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    page.locator("#family").select_option("F31-extremo")
                    page.locator("#start").click()
                    expect(page.locator("#phase")).to_contain_text("Predicción")
                    page.locator("#answer").fill("7")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    expect(page.locator(".diagram svg")).to_be_visible()
                    for i,v in enumerate(("7","-5","61","61")):page.locator("#cell-"+str(i)).fill(v)
                    expect(page.locator('[data-cartesian-point="B"]')).to_have_count(1)
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("Cada coordenada del extremo se obtiene como dos veces la del centro menos la del extremo conocido.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator(".diagram")).to_have_count(0)
                    page.locator("#answer").fill("8")
                    page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    page.locator("#family").select_option("F43-frontera-salto")
                    page.locator("#start").click()
                    expect(page.locator("#phase")).to_contain_text("Predicción")
                    page.locator("#answer").fill("18")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    expect(page.locator('[data-segment-end="open"]')).to_have_count(1)
                    for i,v in enumerate(("14","14","13","[0,9]","4")):page.locator("#cell-"+str(i)).fill(v)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-1")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-1").fill("18")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("La condición del tramo decide el valor en la frontera; un límite no incluido no es el valor de la función.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator(".diagram")).to_have_count(0)
                    page.locator("#answer").fill("15")
                    page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    page.locator("#family").select_option("F54-preimagen-rama")
                    page.locator("#start").click()
                    expect(page.locator("#phase")).to_contain_text("Predicción")
                    page.locator("#answer").fill("[0,inf)")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    expect(page.locator(".diagram svg")).to_be_visible()
                    for i,v in enumerate(("(-inf,4]","[2,2]","[0,inf)","[0,4]")):page.locator("#cell-"+str(i)).fill(v)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-3")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-3").fill("[0,2) union (2,4]")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("El dominio compuesto exige las restricciones de ambas funciones, incluida la rama interior.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator(".diagram")).to_have_count(0)
                    page.locator("#answer").fill("[1,3) union (3,5]")
                    page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    page.locator("#family").select_option("F60-exponente-racional")
                    page.locator("#start").click()
                    page.locator("#answer").fill("3");page.locator("#submit").click()
                    for i,v in enumerate(("9","27","-1/3","27/8")):page.locator("#cell-"+str(i)).fill(v)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-2")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-2").fill("1/3");page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("El denominador del exponente indica raíz; el signo negativo indica recíproco.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    page.locator("#answer").fill("8/125");page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    page.get_by_role("link",name="Volver al curso MM-110").click()
                    expect(page.locator("#m1-state")).to_contain_text("Ruta bloqueada")
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_guided_rational_signs_and_hole_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url)
                    page.goto(url+"/m4-f26")
                    expect(page.locator("#bridge-link")).to_have_attribute("href","/puentes#F26")
                    page.locator("#bridge-link").click()
                    expect(page.locator("#family")).to_have_value("F26")
                    page.locator("#start").click()
                    expect(page.locator("#phase")).to_contain_text("Predicción")
                    expect(page.locator("[data-algebra-model]")).to_have_count(0)
                    page.locator("#answer").fill("2");page.locator("#submit").click()
                    expect(page.locator("[data-algebra-model=signs]")).to_be_visible()
                    for i,v in enumerate(("1","-2","3","1","-1","-1","1","(-2,3]")):page.locator("#cell-"+str(i)).fill(v)
                    expect(page.locator('[data-mark="Hueco"]')).to_have_count(1)
                    expect(page.locator('[data-mark="Polo"]')).to_have_count(1)
                    expect(page.locator('[data-mark="Cero"]')).to_have_count(1)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-7")).to_have_attribute("aria-invalid","true")
                    expect(page.locator("#row-status-7")).to_have_text("Revisar")
                    page.locator("#cell-7").fill("(-2,1) union (1,3]")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("Los polos y huecos nunca pertenecen al dominio; un cero permitido sí puede incluirse.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator("[data-algebra-model]")).to_have_count(0)
                    page.locator("#answer").fill("(-inf,-1] union (4,inf)")
                    page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("El caso nuevo no fue aceptado")
                    expect(page.locator("#feedback")).to_contain_text("polo -1 excluidos")
                    expect(page.locator("#route")).to_have_attribute("href","/m4-f26")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("MM110_BRIDGE_F26_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                    self.assertEqual([],result["violations"])
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.get_by_role("link",name="Volver al curso MM-110").click()
                    expect(page.locator("#m4-state")).to_contain_text("Ruta bloqueada")
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_guided_cartesian_construction_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m5-f29")
                    expect(page.locator("#bridge-link")).to_have_attribute("href","/puentes#F29")
                    page.locator("#bridge-link").click()
                    expect(page.locator("#family")).to_have_value("F29")
                    page.locator("#start").click()
                    expect(page.locator("[data-cartesian-point]")).to_have_count(0)
                    page.locator("#answer").fill("3");page.locator("#submit").click()
                    expect(page.locator("[data-algebra-model=cartesian]")).to_be_visible()
                    for i,v in enumerate(("-3","2","3","-2")):page.locator("#cell-"+str(i)).fill(v)
                    expect(page.locator("[data-cartesian-point=Q]")).to_have_count(1)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-3")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-3").fill("2");page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("Reflejar en el eje y invierte x y conserva y.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator("[data-algebra-model]")).to_have_count(0)
                    page.locator("#answer").fill("7");page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    expect(page.locator("#route")).to_have_attribute("href","/m5-f29")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_guided_equal_scale_lines_and_unbounded_generator(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":320,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/puentes#F33")
                    expect(page.locator("#family")).to_have_value("F33")
                    page.locator("#start").click()
                    page.locator("#answer").fill("6");page.locator("#submit").click()
                    expect(page.locator("[data-equal-units=true]")).to_be_visible()
                    for i,v in enumerate(("6","4","-2/3","2")):
                        page.locator("#cell-"+str(i)).fill(v)
                    line=page.locator("[data-cartesian-line=r]")
                    expect(line).to_have_count(1)
                    endpoints=lambda loc:loc.evaluate("e=>['x1','y1','x2','y2'].map(k=>Number(e.getAttribute(k)))")
                    x1,y1,x2,y2=endpoints(line)
                    self.assertAlmostEqual(2/3,(y2-y1)/(x2-x1),places=8)
                    self.assertTrue(any(abs(x-b)<1e-7 for x in (x1,x2) for b in (116,298)))
                    self.assertGreater(abs(x2-x1),6*9.1)
                    page.locator("#cell-3").fill("1");page.locator("#submit").click()
                    expect(page.locator("#cell-3")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-3").fill("2");page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.locator("#family").select_option("F34")
                    page.locator("#start").click()
                    page.locator("#answer").fill("0");page.locator("#submit").click()
                    for i,v in enumerate(("4","2","3/2","-3","0")):
                        page.locator("#cell-"+str(i)).fill(v)
                    r=endpoints(page.locator("[data-cartesian-line=r]"))
                    s=endpoints(page.locator("[data-cartesian-line=s]"))
                    dot=(r[2]-r[0])*(s[2]-s[0])+(r[3]-r[1])*(s[3]-s[1])
                    self.assertAlmostEqual(0,dot,places=7)
                    page.locator("#cell-4").fill("1");page.locator("#submit").click()
                    expect(page.locator("#cell-4")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-4").fill("0");page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.locator("#family").select_option("F41")
                    page.locator("#start").click()
                    page.locator("#answer").fill("3");page.locator("#submit").click()
                    for i,v in enumerate(("3","1","0","1","3","[0,3]")):
                        page.locator("#cell-"+str(i)).fill(v)
                    expect(page.locator("[data-generator-ray]")).to_have_count(0)
                    expect(page.locator("[data-generator-range-infinity]")).to_have_count(0)
                    expect(page.locator("[data-generator-range-end=closed]")).to_have_count(2)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-5")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-5").fill("[0,inf)")
                    expect(page.locator("[data-generator-range-infinity=positive]")).to_have_count(1)
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    expect(page.locator("[data-generator-ray]")).to_have_count(2)
                    expect(page.locator("[data-generator-range-end=closed]")).to_have_count(1)
                    page.locator("#text-only").check()
                    expect(page.locator(".diagram")).to_be_hidden()
                    expect(page.locator("#reason-group")).to_be_visible()
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    print("MM110_LAB_LINES_GENERATOR F33/F34 infinite equal-scale lines; F41 sample vs unbounded range",flush=True)
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_guided_function_domain_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m6-f38")
                    expect(page.locator("#bridge-link")).to_have_attribute("href","/puentes#F38")
                    page.locator("#bridge-link").click()
                    expect(page.locator("#family")).to_have_value("F38")
                    page.locator("#start").click()
                    expect(page.locator("[data-algebra-model]")).to_have_count(0)
                    page.locator("#answer").fill("-3");page.locator("#submit").click()
                    expect(page.locator("[data-algebra-model=function]")).to_be_visible()
                    for i,v in enumerate(("[-3,inf)","(-inf,2) union (2,inf)","[-3,inf)")):page.locator("#cell-"+str(i)).fill(v)
                    expect(page.locator("[data-function-end=open]")).to_have_count(2)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-2")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-2").fill("[-3,2) union (2,inf)");page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("La raíz par admite cero; el denominador nunca admite cero. Se intersectan ambas condiciones.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator("[data-algebra-model]")).to_have_count(0)
                    page.locator("#answer").fill("(-inf,-1) union (-1,5]");page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    expect(page.locator("#route")).to_have_attribute("href","/m6-f38")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("MM110_BRIDGE_F38_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                    self.assertEqual([],result["violations"])
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_guided_rational_hole_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m7-f48")
                    expect(page.locator("#bridge-link")).to_have_attribute("href","/puentes#F48")
                    page.locator("#bridge-link").click()
                    expect(page.locator("#family")).to_have_value("F48")
                    page.locator("#start").click()
                    page.locator("#answer").fill("2");page.locator("#submit").click()
                    expect(page.locator("[data-algebra-model=poly-rational]")).to_be_visible()
                    for i,v in enumerate(("2","-3/2","4","-1","(-inf,4) union (4,inf)")):page.locator("#cell-"+str(i)).fill(v)
                    expect(page.locator("[data-poly-point=Hueco][data-poly-end=open]")).to_have_count(1)
                    expect(page.locator("[data-poly-asymptote=vertical]")).to_have_count(1)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-4")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-4").fill("(-inf,2) union (2,4) union (4,inf)")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("Cancelar solo produce una expresión equivalente en el dominio original; el hueco permanece excluido.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator("[data-algebra-model]")).to_have_count(0)
                    page.locator("#answer").fill("(-inf,-3) union (-3,1) union (1,inf)");page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    expect(page.locator("#route")).to_have_attribute("href","/m7-f48")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_guided_physical_boundary_and_preimage_level(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":320,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/puentes#F51")
                    expect(page.locator("#family")).to_have_value("F51")
                    page.locator("#start").click()
                    page.locator("#answer").fill("6");page.locator("#submit").click()
                    expect(page.locator("[data-algebra-model=poly-rational]")).to_be_visible()
                    for i,v in enumerate(("6","12","72","64","[0,12]")):
                        page.locator("#cell-"+str(i)).fill(v)
                    endpoints=page.locator("[data-poly-end=open]")
                    expect(endpoints).to_have_count(2)
                    self.assertEqual(["45","360"],endpoints.evaluate_all("(els)=>els.map(e=>e.getAttribute('cx'))"))
                    expect(page.locator("[data-poly-point='Máx.']")).to_have_count(1)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-4")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-4").fill("(0,12)");page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    expect(endpoints).to_have_count(2)
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.locator("#family").select_option("F55")
                    page.locator("#start").click()
                    page.locator("#answer").fill("4");page.locator("#submit").click()
                    expect(page.locator("[data-algebra-model=composition]")).to_be_visible()
                    level=page.locator("[data-preimage-level='4']")
                    expect(level).to_have_count(1)
                    y=level.get_attribute("y1")
                    for i,v in enumerate(("3","0","4","1","[3,3]")):
                        page.locator("#cell-"+str(i)).fill(v)
                    self.assertEqual(y,level.get_attribute("y1"))
                    expect(page.locator("[data-preimage-count]")).to_have_text("Cantidad propuesta: 1")
                    expect(page.locator("[data-preimage-set]")).to_have_text("Conjunto propuesto: [3,3]")
                    page.locator("#submit").click()
                    expect(page.locator("#cell-0")).to_have_attribute("aria-invalid","true")
                    expect(page.locator("#cell-3")).to_have_attribute("aria-invalid","true")
                    expect(page.locator("#cell-4")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-0").fill("4")
                    page.locator("#cell-3").fill("2")
                    page.locator("#cell-4").fill("[-1,-1] union [3,3]")
                    expect(page.locator("[data-preimage-count]")).to_have_text("Cantidad propuesta: 2")
                    expect(page.locator("[data-preimage-set]")).to_have_text("Conjunto propuesto: [-1,-1] union [3,3]")
                    page.locator("#text-only").check()
                    expect(page.locator(".diagram")).to_be_hidden()
                    expect(page.locator("#cell-4")).to_be_visible()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    expect(page.locator(".diagram")).to_be_hidden()
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    print("MM110_LAB_VISUAL_BOUNDARIES F51 open endpoints; F55 fixed level and distinct count/set; text alternative",flush=True)
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_guided_composed_domain_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m8-f54")
                    expect(page.locator("#bridge-link")).to_have_attribute("href","/puentes#F54")
                    page.locator("#bridge-link").click()
                    expect(page.locator("#family")).to_have_value("F54")
                    page.locator("#start").click()
                    page.locator("#answer").fill("2");page.locator("#submit").click()
                    expect(page.locator("[data-algebra-model=composition]")).to_be_visible()
                    for i,v in enumerate(("[2,inf)","(-inf,4) union (4,inf)","[2,inf)")):page.locator("#cell-"+str(i)).fill(v)
                    expect(page.locator("[data-composite-end=open]")).to_have_count(2)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-2")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-2").fill("[2,4) union (4,inf)");page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("Se exige que g esté definida y que su salida pertenezca al dominio de f.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator("[data-algebra-model]")).to_have_count(0)
                    page.locator("#answer").fill("(-inf,-1) union (-1,7/3]");page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    expect(page.locator("#route")).to_have_attribute("href","/m8-f54")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_guided_request_lock_and_feedback_freshness(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":320,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/puentes#F24")
                    expect(page.locator("#family")).to_have_value("F24")
                    page.locator("#start").click()
                    page.locator("#answer").fill("3")
                    page.locator("#submit").click()
                    expect(page.locator("#cell-2")).to_be_visible()
                    for i,v in enumerate(("(-1,inf)","(-inf,3]","(-1,3] union basura")):
                        page.locator("#cell-"+str(i)).fill(v)
                    snapshots=[]
                    def observe(route):
                        # While the request is intercepted the server has not
                        # received it. Record the actual DOM, then release it.
                        snapshots.append(page.evaluate("""() => ({
                            busy:document.querySelector('#form').getAttribute('aria-busy'),
                            submit:document.querySelector('#submit').disabled,
                            start:document.querySelector('#start').disabled,
                            family:document.querySelector('#family').disabled,
                            editor:document.querySelector('#cell-2').readOnly
                        })"""))
                        route.continue_()
                    page.route("**/api/mm110/bridges/submit",observe)
                    for proposed in ("(-1,3] union basura","(-1,1/0)","(-1,3]"):
                        page.locator("#cell-2").fill(proposed)
                        expect(page.locator("#row-status-2")).to_have_text("")
                        with page.expect_response(lambda response: response.url.endswith("/bridges/submit") and response.request.method=="POST") as pending:
                            page.locator("#submit").click()
                        reply=pending.value.json()
                        if proposed!="(-1,3]":
                            self.assertEqual("BUILD",reply["phase"])
                            self.assertEqual("FORMAT",reply["row_status"][2])
                            expect(page.locator("#row-status-2")).to_contain_text("Formato inválido")
                            expect(page.locator("#cell-2")).to_be_editable()
                        else:
                            self.assertEqual("EXPLAIN",reply["phase"])
                            expect(page.locator("#phase")).to_contain_text("Justificación")
                        expect(page.locator("#submit")).to_be_enabled()
                        expect(page.locator("#form")).to_have_attribute("aria-busy","false")
                    self.assertEqual([{"busy":"true","submit":True,"start":True,"family":True,"editor":True}]*3,snapshots)
                    print("MM110_BRIDGE_REQUEST_LOCK 3 intercepted requests, fresh feedback and no lost transition",flush=True)
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_guided_interval_syntax_and_logarithm_reflection(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":320,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/puentes#F24")
                    expect(page.locator("#family")).to_have_value("F24")
                    page.locator("#start").click()
                    page.locator("#answer").fill("3");page.locator("#submit").click()
                    expect(page.locator("[data-algebra-model=intervals]")).to_be_visible()
                    for i,v in enumerate(("(-1,inf)","(-inf,3]","(-1,3]")):
                        page.locator("#cell-"+str(i)).fill(v)
                    marks=page.locator("[data-mark=interval-end]")
                    expect(marks).to_have_count(4)
                    for bad in ("(-1,3] union basura","(-1,1/0)","(-1,3.5]","(999999999999/999999999998,1]"):
                        page.locator("#cell-2").fill(bad)
                        expect(marks).to_have_count(2)
                        expect(page.locator("#row-status-2")).to_have_text("")
                        with page.expect_response(lambda response: response.url.endswith("/bridges/submit") and response.request.method=="POST") as response:
                            page.locator("#submit").click()
                        reply=response.value
                        self.assertEqual(200,reply.status)
                        self.assertEqual(["CORRECT","CORRECT","FORMAT"],reply.json()["row_status"])
                        expect(page.locator("#row-status-2")).to_contain_text("Formato inválido")
                        expect(page.locator("#submit")).to_be_enabled()
                    page.locator("#cell-2").fill("(-1,3]")
                    with page.expect_response(lambda response: response.url.endswith("/bridges/submit") and response.request.method=="POST") as response:
                        page.locator("#submit").click()
                    self.assertEqual("EXPLAIN",response.value.json()["phase"])
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    expect(marks).to_have_count(4)
                    page.locator("#family").select_option("F62")
                    page.locator("#start").click()
                    page.locator("#answer").fill("-3");page.locator("#submit").click()
                    expect(page.locator("[data-log-reflection=true]")).to_be_visible()
                    expect(page.locator("[data-log-reference]")).to_have_count(0)
                    for i,v in enumerate(("-2","0","2","4","-3")):
                        page.locator("#cell-"+str(i)).fill(v)
                    expect(page.locator("[data-log-pair]")).to_have_count(10)
                    p=page.locator("[data-log-pair='0-exp']")
                    q=page.locator("[data-log-pair='0-log']")
                    def xy(loc):
                        return loc.evaluate("e=>[Number(e.getAttribute('cx')),Number(e.getAttribute('cy'))]")
                    x,y=xy(p);u,w=xy(q)
                    self.assertAlmostEqual(x+w,324,places=7)
                    self.assertAlmostEqual(u+y,324,places=7)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-0")).to_have_attribute("aria-invalid","true")
                    expect(page.locator("[data-log-reference]")).to_have_count(0)
                    page.locator("#cell-0").fill("-3");page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    expect(page.locator("[data-log-reference]")).to_have_count(4)
                    expect(page.locator("[data-log-pair]")).to_have_count(10)
                    page.locator("#text-only").check()
                    expect(page.locator(".diagram")).to_be_hidden()
                    page.get_by_label("El logaritmo recupera el exponente: aʸ=x, con base positiva distinta de 1 y argumento positivo.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator("[data-log-pair]")).to_have_count(0)
                    page.locator("#answer").fill("-4");page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    print("MM110_LAB_INTERVAL_INVERSE strict visual syntax; F62 reflection and delayed reference curves",flush=True)
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_guided_log_domain_filter_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m9-f66")
                    expect(page.locator("#bridge-link")).to_have_attribute("href","/puentes#F66")
                    page.locator("#bridge-link").click()
                    expect(page.locator("#family")).to_have_value("F66")
                    page.locator("#start").click()
                    page.locator("#answer").fill("1");page.locator("#submit").click()
                    expect(page.locator("[data-algebra-model=exp-log]")).to_be_visible()
                    for i,v in enumerate(("(1,inf)","[-4,-4] union [3,3]","[-4,-4] union [3,3]","10")):page.locator("#cell-"+str(i)).fill(v)
                    expect(page.locator("[data-log-candidate='1']")).to_have_count(4)
                    page.locator("#submit").click()
                    expect(page.locator("#cell-2")).to_have_attribute("aria-invalid","true")
                    page.locator("#cell-2").fill("[3,3]");page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Justificación")
                    page.get_by_label("Condensar conserva equivalencia solo donde ambos argumentos originales son positivos; se filtran los candidatos.",exact=True).check()
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Contraste")
                    page.locator("#submit").click()
                    expect(page.locator("#phase")).to_contain_text("Retiro")
                    expect(page.locator("[data-algebra-model]")).to_have_count(0)
                    page.locator("#answer").fill("[4,4]");page.locator("#submit").click()
                    expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
                    expect(page.locator("#route")).to_have_attribute("href","/m9-f66")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("MM110_BRIDGE_F66_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                    self.assertEqual([],result["violations"])
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_direct_probe_logarithm_recovery_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url)
                    expect(page.locator("#support")).to_be_visible()
                    page.locator("#support-target").select_option("F62")
                    edge=page.locator("#support-list li").filter(has_text="Logaritmo de potencia reconocible")
                    edge.get_by_role("link").click()
                    expect(page.locator("#group")).to_have_value("F62")
                    expect(page.locator("#group option")).to_have_count(67)
                    page.locator("#start").click()
                    page.locator("#answer").fill("3")
                    page.get_by_label("log_a(b) es el exponente k tal que a^k=b, con base válida.",exact=True).check()
                    page.get_by_role("button",name="Comprobar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa el fundamento")
                    page.locator("#next").click()
                    page.locator("#start").click()
                    page.locator("#answer").fill("3")
                    page.get_by_label("log_a(b) es el exponente k tal que a^k=b, con base válida.",exact=True).check()
                    page.get_by_role("button",name="Comprobar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Respuesta aceptada")
                    page.locator("#next").click()
                    expect(page.locator("#components")).to_contain_text("Observada sin ayuda")
                    expect(page.locator("#start")).to_be_visible()
                    page.locator("#start").click()
                    page.locator("#answer").fill("-4")
                    page.get_by_label("Una base recíproca invierte el signo del exponente al representar el mismo argumento.",exact=True).check()
                    page.get_by_role("button",name="Comprobar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Respuesta aceptada")
                    page.locator("#next").click()
                    expect(page.locator("#start")).to_be_hidden()
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_direct_probe_recovery_mobile_and_no_credit(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url)
                    expect(page.locator("#support")).to_be_visible()
                    page.locator("#support-target").select_option("F30")
                    edge=page.locator("#support-list li").filter(has_text="Pitágoras")
                    expect(edge).to_contain_text("Aún no observada")
                    edge.get_by_role("link").click()
                    expect(page.locator("#group")).to_have_value("F30")
                    page.locator("#start").click()
                    expect(page.locator("#prompt")).to_contain_text("3 y 4")
                    expect(page.locator("#prompt")).to_be_focused()
                    page.keyboard.press("Tab")
                    expect(page.locator("#answer")).to_be_focused()
                    page.keyboard.type("7")
                    page.get_by_label("El cuadrado de la hipotenusa es la suma de los cuadrados de los catetos.",exact=True).check()
                    page.get_by_role("button",name="Comprobar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa el fundamento")
                    expect(page.locator("#next")).to_be_focused()
                    page.keyboard.press("Enter")
                    expect(page.locator("#group")).to_be_focused()
                    expect(page.locator("#components")).to_contain_text("Revisar tras intento")
                    page.locator("#start").click()
                    expect(page.locator("#prompt")).to_contain_text("5 y 12")
                    page.locator("#answer").fill("13")
                    page.get_by_label("El cuadrado de la hipotenusa es la suma de los cuadrados de los catetos.",exact=True).check()
                    page.get_by_role("button",name="Comprobar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Respuesta aceptada")
                    expect(page.locator("#next")).to_be_focused()
                    page.keyboard.press("Enter")
                    expect(page.locator("#group")).to_be_focused()
                    expect(page.locator("#components")).to_contain_text("Observada sin ayuda")
                    expect(page.locator("#start")).to_be_visible()
                    page.locator("#start").click()
                    page.locator("#answer").fill("10")
                    page.get_by_label("La distancia euclidiana es la raíz de la suma de cuadrados de diferencias de coordenadas.",exact=True).check()
                    page.get_by_role("button",name="Comprobar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Respuesta aceptada")
                    expect(page.locator("#next")).to_be_focused()
                    page.keyboard.press("Enter")
                    expect(page.locator("#group")).to_be_focused()
                    expect(page.locator("#start")).to_be_hidden()
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("MM110_PROBE_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                    self.assertEqual([],result["violations"])
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    page.get_by_role("link",name="Volver al curso MM-110").click()
                    expect(page.locator("#m5-state")).to_contain_text("Ruta bloqueada")
                    page.locator("#support-target").select_option("F30")
                    expect(page.locator("#support-list li").filter(has_text="Pitágoras")).to_contain_text("Observada sin ayuda")
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_direct_probe_failed_refresh_keeps_feedback_and_keyboard_retry(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/diagnostico#F30")
                    expect(page.locator("#group")).to_have_value("F30")
                    page.locator("#start").click()
                    expect(page.locator("#prompt")).to_be_focused()
                    expect(page.locator("#prompt")).to_contain_text("3 y 4")
                    page.keyboard.press("Tab")
                    expect(page.locator("#answer")).to_be_focused()
                    page.keyboard.type("5")
                    page.get_by_label("El cuadrado de la hipotenusa es la suma de los cuadrados de los catetos.",exact=True).check()
                    page.get_by_role("button",name="Comprobar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Respuesta aceptada")
                    expect(page.locator("#next")).to_be_focused()
                    feedback=page.locator("#feedback").inner_text()
                    # Simulate a lost network response after successful assessment.
                    # The actual diagnosis and retry still use the real local server.
                    def fail_refresh(route):
                        self.assertEqual("GET",route.request.method)
                        route.abort()
                    page.route("**/api/mm110/probes",fail_refresh,times=1)
                    page.keyboard.press("Enter")
                    expect(page.locator("#request-error")).to_contain_text("Intenta nuevamente")
                    expect(page.locator("#question")).to_be_visible()
                    expect(page.locator("#feedback")).to_have_text(feedback)
                    expect(page.locator("#form")).to_be_hidden()
                    expect(page.locator("#controls")).to_be_hidden()
                    expect(page.locator("#next")).to_be_focused()
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.keyboard.press("Enter")
                    expect(page.locator("#group")).to_be_focused()
                    expect(page.locator("#question")).to_be_hidden()
                    expect(page.locator("#components")).to_contain_text("Observada sin ayuda")
                    expect(page.locator("#request-error")).to_have_text("")
                    page.locator("#start").click()
                    # Correct first response must not consume the next component.
                    expect(page.locator("#prompt")).not_to_have_text("")
                    expect(page.locator("#prompt")).not_to_contain_text("3 y 4")
                    expect(page.locator("#prompt")).to_be_focused()
                    print("MM110_P183_PROBE_RETRY 320px; feedback and focus preserved; actual next observation",flush=True)
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_support_recovers_signs_from_hub(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url)
                    expect(page.locator("#support")).to_be_visible()
                    expect(page.locator("#support-target option")).to_have_count(67)
                    expect(page.locator("#support-target optgroup")).to_have_count(10)
                    expect(page.locator("#dependency-map")).to_be_visible()
                    expect(page.locator("#review-priorities")).to_be_visible()
                    expect(page.locator("#priority-REVIEW_AFTER_ATTEMPT")).to_contain_text("No hay recomendaciones")
                    page.locator("#priority-CHECK_NOT_OBSERVED summary").click()
                    expect(page.locator("#priority-CHECK_NOT_OBSERVED li").filter(has_text="foundation-sign")).to_have_count(1)
                    expect(page.locator("#dependency-summary")).to_contain_text("67 familias, 168 conexiones únicas")
                    expect(page.locator("#dependency-summary")).to_contain_text("66 directas o indirectas")
                    page.locator("#dependency-map summary").click()
                    expect(page.locator("#dependency-dependents button")).to_have_count(14)
                    page.locator("#dependency-dependents button").filter(has_text="F03").click()
                    expect(page.locator("#support-target")).to_have_value("F03")
                    expect(page.locator("#dependency-foundations button").filter(has_text="F01")).to_be_visible()
                    page.locator("#dependency-foundations button").filter(has_text="F01").click()
                    expect(page.locator("#support-target")).to_have_value("F01")
                    page.locator("#support-target").select_option("F66")
                    expect(page.locator("#dependency-dependents")).to_contain_text("Ninguna otra familia")
                    expect(page.locator("#dependency-foundations button")).to_have_count(3)
                    page.locator("#support-target").select_option("F63")
                    expect(page.locator("#support-list li").filter(has_text="Preimagen afín").get_by_role("link")).to_have_attribute("href","/m8-f54")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    page.locator("#support-target").select_option("F03")
                    edge=page.locator("#support-list li").filter(has_text="foundation-sign")
                    expect(edge).to_contain_text("Aún no observada")
                    edge.get_by_role("link").click()
                    expect(page.locator("#item")).to_have_value("f01-a-sign-positive")
                    page.locator("#start").click()
                    page.locator("#answer").fill("-15")
                    page.locator('input[name="reason"][value="0"]').check()
                    page.locator("#form button[type=submit]").click()
                    expect(page.locator("#feedback")).to_contain_text("signos")
                    page.goto(url)
                    page.locator("#support-target").select_option("F03")
                    edge=page.locator("#support-list li").filter(has_text="foundation-sign")
                    expect(edge).to_contain_text("Revisar tras un intento")
                    expect(page.locator("#priority-REVIEW_AFTER_ATTEMPT li").filter(has_text="foundation-sign")).to_have_count(1)
                    edge.get_by_role("link").click()
                    expect(page.locator("#item")).to_have_value("f01-a-sign-recovery")
                    page.locator("#start").click()
                    page.locator("#answer").fill("24")
                    page.locator('input[name="reason"][value="0"]').check()
                    page.locator("#form button[type=submit]").click()
                    expect(page.locator("#feedback")).to_contain_text("Respuesta aceptada")
                    page.goto(url)
                    page.locator("#support-target").select_option("F03")
                    expect(page.locator("#support-list li").filter(has_text="foundation-sign")).to_contain_text("Observada sin ayuda")
                    expect(page.locator("#review-priorities li").filter(has_text="foundation-sign")).to_have_count(0)
                    expect(page.locator("#m1-state")).to_contain_text("Ruta bloqueada")
                    expect(page.locator("#support-list li").filter(has_text="Coeficiente ausente").get_by_role("link")).to_have_attribute("href","/m1#F02")
                    page.locator("#support-list li").filter(has_text="Coeficiente ausente").get_by_role("link").click()
                    expect(page.locator("#review-title")).to_contain_text("F02")
                    expect(page.locator("#practice-mode")).to_have_value("free")
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_cumulative_review_survives_failed_availability_refresh(self):
        from test_mm110_m3_cumulative import complete as complete3,values as v3
        from test_mm110_m4_cumulative import complete as complete4,values as v4
        from test_mm110_m5_oracle import values as v5
        from test_mm110_m6_route import values as v6
        from test_mm110_m7_route import values as v7
        from test_mm110_m8_route import values as v8
        from test_mm110_m9_route import values as v9
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    course=server.course;u=course.m2.learner_for_token(token)
                    # Isolate the exam UI: fixture grants only. All route mastery,
                    # exam answers and review records use real stores and oracles.
                    with course.m1.connect() as db:
                        for n in range(3,10):
                            db.execute("INSERT OR IGNORE INTO mm110_access VALUES (?,?,?)",(u,"M"+str(n),"mm110-local-course-access-r1"))
                    for n,values in enumerate((v3,v4,v5,v6,v7,v8,v9),3):
                        with self.subTest(module=n):
                            stores=getattr(course,f"m{n}_stores");exam=getattr(course,f"m{n}_exam")
                            if n==3:complete3(stores,u)
                            elif n==4:complete4(stores,u)
                            else:
                                for store in stores.values():
                                    for _ in range(5):
                                        a=store.start(u);p,z,k=values(a)
                                        self.assertTrue(store.submit(u,a["attempt_id"],z,k,p)["accepted"])
                            e=exam.start(u);key=e["exam_id"]
                            while not e["ready_to_finish"]:
                                a=e["current"];p,z,k=values(a)
                                e=exam.submit(u,key,a["attempt_id"],p,z,k)["exam"]
                            r=exam.finish(u,key)
                            self.assertEqual(len(stores),r["score"])
                            page.goto(base+f"/m{n}-exam")
                            expect(page.locator("#last")).to_be_visible()
                            page.locator("#last").click()
                            expect(page.locator("#review-heading")).to_be_focused()
                            expect(page.locator("#score")).to_contain_text(f"{len(stores)} de {len(stores)}")
                            score=page.locator("#score").inner_text();review=page.locator("#reviews").inner_text()
                            for url,kind in ((f"**/api/m{n}-exam/status","abort"),("**/api/mm110/status","503")):
                                def fail(route):
                                    if kind=="abort":route.abort()
                                    else:route.fulfill(status=503,content_type="application/json",body='{"error":"unavailable"}')
                                page.route(url,fail,times=1)
                                page.locator("#again").focus();page.keyboard.press("Enter")
                                expect(page.locator("#error")).to_be_focused()
                                expect(page.locator("#review")).to_be_visible()
                                expect(page.locator("#setup")).to_be_hidden()
                                expect(page.locator("#score")).to_have_text(score)
                                self.assertEqual(review,page.locator("#reviews").inner_text())
                                expect(page.locator("#again")).to_be_enabled()
                                self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                                page.keyboard.press("Shift+Tab")
                                expect(page.locator("#again")).to_be_focused()
                            page.keyboard.press("Enter")
                            expect(page.locator("#status")).to_be_focused()
                            expect(page.locator("#review")).to_be_hidden()
                            expect(page.locator("#last")).to_be_visible()
                            page.locator("#last").click()
                            expect(page.locator("#score")).to_have_text(score)
                            self.assertEqual(r,exam.finish(u,key))
                            print("MM110_P184_EXAM_RETRY M"+str(n)+" 320px; review retained on two failures; keyboard recovery",flush=True)
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_hub_navigation(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url)
                    expect(page.locator("#m1-state")).to_contain_text("Ruta bloqueada")
                    expect(page.locator("#m9-coverage")).to_contain_text("0 de 40 observadas")
                    expect(page.locator("#m0-coverage")).to_contain_text("0 de 8 observadas")
                    expect(page.locator("#m0-coverage")).to_contain_text("no equivale a certificación")
                    expect(page.locator("#m1-coverage")).to_contain_text("0 de 40 observadas")
                    expect(page.locator("#m1-coverage")).to_contain_text("no equivale a certificación")
                    expect(page.locator("#m2-coverage")).to_contain_text("0 de 38 observadas")
                    expect(page.locator("#m9-coverage")).to_contain_text("no equivale a certificación")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("MM110_COURSE_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                    self.assertEqual([],result["violations"])
                    page.get_by_role("link",name="Abrir repaso y ruta M1").click()
                    expect(page.get_by_role("link",name="Volver al curso MM-110")).to_be_visible()
                    expect(page.locator("#activity")).to_be_enabled()
                    page.get_by_role("link",name="Volver al curso MM-110").click()
                    expect(page.locator("#m2-state")).to_contain_text("Ruta bloqueada")
                    page.get_by_role("link",name="Aprender distributividad y equivalencia").click()
                    expect(page.get_by_role("link",name="Volver al curso MM-110")).to_be_visible()
                    page.get_by_role("link",name="Volver al curso MM-110").click()
                    expect(page.locator("#m0-state")).to_contain_text("Ruta disponible")
                    self.assertEqual(token,next(c["value"] for c in page.context.cookies() if c["name"]=="mm110"))
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)
