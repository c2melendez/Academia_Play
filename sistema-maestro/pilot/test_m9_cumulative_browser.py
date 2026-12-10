import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m9_route import complete,values
def fill_m9_answer(page, item, field, value, log_form="ratio"):
    if item["operation"] == "log_eq":
        names = ("domain", "polynomial", "candidates") if field == "step" else ("solutions",)
        for name, part in zip(names, value.split("|", 2), strict=True):
            page.locator("#log-equation-" + name).fill(
                part.replace("vacio", "∅").replace("inf", "∞").replace("^2", "²")
            )
        return
    if item["operation"] != "log_value" and not (item["operation"] == "log_rounded" and field == "step"):
        page.locator("#" + field).fill(value)
        return
    if "|" in value:
        form, parts = log_form, value.split("|")
        if form == "base":
            parts.reverse()
    elif value.startswith("ln("):
        form, parts = "natural", [value[3:-1]]
    elif "/" in value:
        form, parts = "fraction", value.split("/")
    else:
        form, parts = "integer", [value]
    page.locator(f"#{field}-exact-form").select_option(form)
    fields = page.locator(f"#{field}-exact-form").locator("..").get_by_role("textbox")
    for n, part in enumerate(parts):
        fields.nth(n).fill(part)


class CumulativeBrowser(unittest.TestCase):
    def test_balanced_exam_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m9-exam")
                    expect(page.locator("#status")).to_contain_text("Completa las ocho")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    complete(server.course.m9_stores,u)
                    # Test fixture: local access grant; real prerequisite path is
                    # separately verified by test_identity_and_real_prerequisites.
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M9","mm110-local-course-access-r1"))
                    page.reload();expect(page.locator("#start")).to_be_visible();page.locator("#start").click()
                    expect(page.locator("#heading")).to_contain_text("F60")
                    self.assertEqual(403,page.evaluate("async()=> (await fetch('/api/f60/progress')).status"))
                    for n in range(8):
                        a=page.evaluate("async()=> (await(await fetch('/api/m9-exam/active')).json()).current")
                        if a["operation"] in ("exp_graph","log_graph"):
                            self.assertEqual({"kind","base","params"},set(a["exp_log_spec"]))
                            expect(page.locator("#assessment-graph")).to_be_visible()
                            self.assertGreaterEqual(page.locator("#assessment-marks path").count(),1)
                        else:
                            expect(page.locator("#assessment-graph")).to_be_hidden()
                        self.assertFalse({"expected","correct_reason","feedback","stimulus"}&set(a))
                        p,q,k=values(a)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        submit = page.get_by_role("button",name="Registrar y continuar")
                        if a["operation"] == "log_value":
                            expect(page.locator("#step-exact-form")).to_have_value("")
                            expect(page.locator("#prompt")).not_to_contain_text("n|d")
                            submit.click()
                            expect(page.get_by_text("Completa la forma de la respuesta. El intento sigue abierto.", exact=True)).to_be_visible()
                            expect(page.locator("#step-exact-form")).to_be_focused()
                            expect(page.locator("#status")).to_contain_text(str(n)+" de 8")
                        if a["operation"] == "log_eq":
                            expect(page.locator("#step")).to_be_hidden()
                            expect(page.locator("#solution")).to_be_hidden()
                            expect(page.locator("#prompt")).not_to_contain_text("|")
                            page.get_by_role("button", name="Usar entrada textual").click()
                            expect(page.locator("#step")).to_be_focused()
                            expect(page.locator("#solution")).to_be_visible()
                            page.get_by_role("button", name="Volver a las casillas").click()
                            expect(page.locator("#log-equation-domain")).to_be_focused()
                            fill_m9_answer(page, a, "step", p)
                            submit.press("Enter")
                            solutions = page.locator("#log-equation-solutions")
                            structure_status = page.locator("#log-equation-status")
                            expect(solutions).to_be_focused()
                            expect(solutions).to_have_attribute("aria-invalid", "true")
                            expect(structure_status).to_have_text("Completa esta casilla. El intento sigue abierto.")
                            expect(page.locator("#log-equation-domain")).to_have_attribute("aria-describedby", "prompt")
                            solutions.fill(q + "|")
                            submit.press("Enter")
                            expect(solutions).to_be_focused()
                            expect(structure_status).to_have_text("Escribe el contenido de una sola casilla. El intento sigue abierto.")
                            expect(page.locator("#status")).to_contain_text(str(n)+" de 8")
                            expect(page.locator("#review")).to_be_hidden()
                            fill_m9_answer(page, a, "solution", q)
                            expect(solutions).not_to_have_attribute("aria-invalid", "true")
                            expect(structure_status).to_be_empty()
                            expect(page.locator("#status")).to_contain_text(str(n)+" de 8")
                        fill_m9_answer(page, a, "step", p)
                        fill_m9_answer(page, a, "solution", q, log_form="base")
                        submit.click()
                        expect(page.locator("#status")).to_contain_text(str(n+1)+" de 8")
                        expect(page.locator("#review")).to_be_hidden()
                        if n==3:page.reload();expect(page.locator("#status")).to_contain_text("4 de 8")
                    expect(page.locator("#finish-title")).to_be_focused()
                    page.reload()
                    expect(page.locator("#finish-title")).to_be_focused()
                    page.keyboard.press("Tab")
                    expect(page.locator("#finish")).to_be_focused()
                    page.keyboard.press("Enter")
                    expect(page.locator("#review-heading")).to_be_focused()
                    expect(page.locator("#score")).to_have_text("8 de 8 aciertos.")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("M9_EXAM_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    self.assertEqual([],r["violations"])
                    page.reload();expect(page.locator("#last")).to_be_visible()
                    page.locator("#last").click();expect(page.locator("#score")).to_have_text("8 de 8 aciertos.")
                    expect(page.locator("#bar")).to_have_attribute("value","8")
                    expect(page.locator("#review-heading")).to_be_focused()
                    page.locator("#again").click()
                    expect(page.locator("#status")).to_be_focused()
                    print("MM110_EXAM_FOCUS M9",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
