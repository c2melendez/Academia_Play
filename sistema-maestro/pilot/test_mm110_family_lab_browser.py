"""Per-family browser observations of the integrated guided laboratory.

One identity per registered scenario (67 core, 95 supplementary).
Existing independent contract fixtures cover the same 162 scenarios. This suite checks actual browser phases, alternative text, exact
submission and withdrawal, not academic or empirical acceptance.
"""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from mm110_guided_bridges import GROUPS,ALL_GROUPS,WITHDRAWAL_REVISIONS,build_review_hint
from test_mm110_guided_bridges import FIXTURES,REVISED_WITHDRAWAL_ANSWERS,SUPPLEMENT_FIXTURES
from mm110_acceptance_receipts import lab_test_method

class FamilyLabBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.server=Server(("127.0.0.1",0),Path(cls.tmp.name)/"course.sqlite")
        cls.addClassCleanup(cls.server.server_close)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.addClassCleanup(cls.thread.join,5)
        cls.addClassCleanup(cls.server.shutdown)
        cls.pw=sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.browser=cls.pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)
        cls.url="http://127.0.0.1:"+str(cls.server.server_port)
        cls.axe=Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8")
        # One representative in each M0–M9, complementary to structural
        # and keyboard observations on all 162 scenarios.
        cls.axe_families={"F01","F04","F12","F19","F26","F32","F39","F48","F54","F66"}

    def observe_accessibility(self,page,family,phase):
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(family,phase))
        # Every visible editor has an explicit label; all describedby tokens resolve.
        issues=page.evaluate("""() => [...document.querySelectorAll('#fields input')].filter(e=>!e.closest('[hidden]')).filter(e=>!e.labels?.length || (e.getAttribute('aria-describedby')||'').split(/\\s+/).filter(Boolean).some(id=>!document.getElementById(id))).map(e=>e.id||e.name)""")
        self.assertEqual([],issues,(family,phase))
        if family in self.axe_families and phase in ("BUILD","WITHDRAW"):
            page.evaluate(self.axe)
            result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
            print("MM110_LAB_AXE "+family+" "+phase+" passes="+str(len(result["passes"]))+" incomplete="+str([x["id"] for x in result["incomplete"]])+" violations="+str([x["id"] for x in result["violations"]]),flush=True)
            self.assertEqual([],result["violations"],(family,phase))

    def exercise(self,family):
        g=ALL_GROUPS[family];fixture=(FIXTURES if family in GROUPS else SUPPLEMENT_FIXTURES)[family]
        revision=WITHDRAWAL_REVISIONS.get(family,g["withdrawal"])
        exercise=revision.get("successor",revision)
        correct=REVISED_WITHDRAWAL_ANSWERS.get(family,fixture["withdrawal"])
        page=self.browser.new_page(viewport={"width":320,"height":844})
        self.addCleanup(page.close)
        errors=[]
        page.on("pageerror",lambda exc:errors.append(str(exc)))
        page.goto(self.url+"/puentes#"+family)
        expect(page.locator("#family")).to_have_value(family)
        expect(page.locator("#start")).to_be_enabled()
        page.locator("#start").click()
        expect(page.locator("#phase")).to_contain_text("Predicción")
        expect(page.locator("#title")).to_contain_text(family)
        def submit():
            with page.expect_response(lambda r:r.url.endswith("/bridges/submit") and r.request.method=="POST") as observed:
                page.locator("#submit").click()
            reply=observed.value
            self.assertEqual(200,reply.status,family)
            data=reply.json()
            self.assertIs(data["training_only"],True)
            self.assertIs(data["eligible_evidence"],False)
            return data
        expect(page.locator("label[for=answer]")).to_have_text(g["prediction"]["prompt"])
        expect(page.locator("#answer")).to_have_attribute("aria-describedby","answer-format")
        expect(page.locator("#answer-format")).to_contain_text("Formato:")
        if family=="F01":
            prediction=page.locator("#fields .diagram")
            expect(prediction.locator("svg")).to_be_visible()
            expect(prediction.locator("[data-group-frame]")).to_have_count(3)
            expect(prediction.locator('circle[data-token="blue"]')).to_have_count(6)
            expect(prediction.locator('rect[data-token="red"]')).to_have_count(15)
            expect(prediction.locator("svg")).to_have_attribute("aria-label","Tres grupos; cada uno contiene dos círculos azules y cinco cuadrados rojos. Representación de los datos del enunciado, sin calcular el total.")
            expect(prediction).not_to_contain_text("Total:")
            expect(page.locator("#answer")).to_have_value("")
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            page.locator("#text-only").check()
            expect(prediction).to_be_hidden()
            expect(page.locator("#answer")).to_be_visible()
            page.locator("#text-only").uncheck()
            expect(prediction.locator("svg")).to_be_visible()
        self.observe_accessibility(page,family,"PREDICT")
        page.locator("#title").focus()
        page.keyboard.press("Tab")
        expect(page.locator("#answer")).to_be_focused()
        page.locator("#answer").fill(fixture["prediction"])
        self.assertEqual("BUILD",submit()["phase"])
        expect(page.locator("#phase")).to_contain_text("Construcción")
        for i,(row,value) in enumerate(zip(g["rows"],fixture["rows"])):
            expect(page.locator("label[for=cell-"+str(i)+"]")).to_have_text(row["label"])
            page.locator("#cell-"+str(i)).fill(value)
        diagram=page.locator("#fields .diagram")
        has_diagram=bool(g.get("visual")) or family in ("F01","F04","F05","F08","F09","F11")
        expect(diagram).to_have_count(int(has_diagram))
        if has_diagram:
            expect(diagram.locator("svg")).to_be_visible()
            expect(diagram.locator("svg")).to_have_attribute("role","img")
            self.assertTrue(diagram.locator("svg").get_attribute("aria-label"))
        if family=="F01":
            expect(diagram.locator('circle[data-token="blue"]')).to_have_count(6)
            expect(diagram.locator('rect[data-token="red"]')).to_have_count(15)
            expect(diagram.locator("svg")).to_have_attribute("aria-label","Tres grupos de fichas: los círculos representan las azules y los cuadrados las rojas. Los campos de texto contienen la alternativa equivalente.")
        self.observe_accessibility(page,family,"BUILD")
        page.locator("#title").focus()
        page.keyboard.press("Tab")
        expect(page.locator("#cell-0")).to_be_focused()
        page.locator("#text-only").check()
        if has_diagram:expect(diagram).to_be_hidden()
        for i,value in enumerate(fixture["rows"]):
            expect(page.locator("#cell-"+str(i))).to_have_value(value)
        page.locator("#text-only").uncheck()
        if family in ("F01","F19","F26","F40","F54","F66","F51-costo-medio"):
            cell=page.locator("#cell-0")
            target=fixture["rows"][0]
            wrong="[999,999]" if page.locator("#row-format-0").count() else "999"
            cell.fill(wrong)
            rejected=submit()
            self.assertEqual("BUILD",rejected["phase"])
            self.assertEqual("REVISE",rejected["row_status"][0])
            self.assertNotIn("values",rejected)
            expect(page.locator("#feedback")).to_contain_text(build_review_hint(family))
            expect(cell).to_have_attribute("aria-invalid","true")
            expect(page.locator("#recovery-offer")).to_be_hidden()
            cell.fill("[998,998]" if wrong.startswith("[") else "998")
            repeated=submit()
            self.assertEqual([0],repeated["recovery"]["cells"])
            self.assertEqual(family[:3],repeated["recovery"]["probe_group"])
            expect(page.locator("#recovery-offer")).to_be_visible()
            expect(page.locator("#recovery-link")).to_have_attribute("href","/diagnostico#"+family[:3])
            if family=="F26":
                with page.expect_popup() as popup:
                    page.locator("#recovery-link").click()
                diagnostic=popup.value
                try:
                    expect(diagnostic.locator("#group")).to_have_value("F26")
                    expect(diagnostic.locator("#controls")).to_be_visible()
                    diagnostic.locator("#start").click()
                    expect(diagnostic.locator("#prompt")).to_contain_text("(x−5)/(x+2)")
                    diagnostic.locator("#answer").fill("-1")
                    diagnostic.get_by_label("El signo del cociente depende de los signos de numerador y denominador, que no puede ser cero.",exact=True).check()
                    diagnostic.locator("button[type=submit]").click()
                    expect(diagnostic.locator("#feedback")).to_contain_text("Respuesta aceptada")
                    expect(page.locator("#phase")).to_contain_text("Construcción")
                    expect(cell).to_have_value("[998,998]" if wrong.startswith("[") else "998")
                finally:
                    diagnostic.close()
            cell.fill(target)
            expect(page.locator("#recovery-offer")).to_be_hidden()
            expect(cell).not_to_have_attribute("aria-invalid","true")
        self.assertEqual("EXPLAIN",submit()["phase"])
        expect(page.locator("#feedback")).not_to_contain_text(build_review_hint(family))
        expect(page.locator("#phase")).to_contain_text("Justificación")
        expect(page.locator("#reason-group")).to_be_visible()
        self.observe_accessibility(page,family,"EXPLAIN")
        page.get_by_label(g["choices"][0],exact=True).check()
        self.assertEqual("REFLECT",submit()["phase"])
        expect(page.locator("#phase")).to_contain_text("Contraste")
        if family in WITHDRAWAL_REVISIONS:
            expect(page.locator("#fields")).to_contain_text(revision["reflection"])
        self.observe_accessibility(page,family,"REFLECT")
        withdrawn=submit()
        self.assertEqual("WITHDRAW",withdrawn["phase"])
        self.assertNotIn("withdrawal_feedback",withdrawn)
        expect(page.locator("#phase")).to_contain_text("Retiro")
        expect(page.locator("#fields .diagram")).to_have_count(0)
        expect(page.locator("#fields .cells")).to_have_count(0)
        expect(page.locator("#recovery-result")).to_be_hidden()
        expect(page.locator("label[for=answer]")).to_have_text(exercise["prompt"])
        if family in WITHDRAWAL_REVISIONS:
            expect(page.locator("#fields")).not_to_contain_text(revision["reflection"])
        expect(page.locator("#answer")).to_have_attribute("aria-describedby","answer-format")
        expect(page.locator("#answer-format")).to_contain_text("Formato:")
        if withdrawn["answer_kind"]=="rational":
            expect(page.locator("#answer-format")).to_contain_text("denominador debe ser distinto de cero")
        else:
            expect(page.locator("#answer-format")).to_contain_text("punto [a,a]")
        self.observe_accessibility(page,family,"WITHDRAW")
        page.locator("#title").focus()
        page.keyboard.press("Tab")
        expect(page.locator("#answer")).to_be_focused()
        if family in WITHDRAWAL_REVISIONS:
            invalid="[0,1/0]" if withdrawn["answer_kind"]=="interval" else "1/0"
            page.locator("#answer").fill(invalid)
            rejected=submit()
            self.assertEqual("WITHDRAW",rejected["phase"])
            self.assertEqual("FORMAT",rejected["answer_status"])
            self.assertNotIn("withdrawal_feedback",rejected)
            expect(page.locator("#answer")).to_have_value(invalid)
            expect(page.locator("#answer")).to_be_focused()
            expect(page.locator("#fields .diagram")).to_have_count(0)
        page.locator("#answer").fill(correct)
        done=submit()
        self.assertEqual("DONE",done["phase"])
        self.assertIs(done["withdrawal_accepted"],True)
        expect(page.locator("#route")).to_have_attribute("href",g["route"])
        expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
        self.assertEqual(exercise["feedback"],done["withdrawal_feedback"])
        expect(page.locator("#feedback")).to_contain_text(exercise["feedback"])
        if family=="F26":
            self.assertEqual("NEW_ACCEPTED_PROBE",done["recovery_observation"]["probe"])
            self.assertEqual("ACCEPTED",done["recovery_observation"]["transfer"])
            expect(page.locator("#recovery-result")).to_contain_text("El caso independiente fue aceptado")
        elif family in ("F01","F19","F40","F54","F66","F51-costo-medio"):
            self.assertEqual("NO_NEW_ACCEPTED_PROBE",done["recovery_observation"]["probe"])
        else:
            self.assertNotIn("recovery_observation",done)
            expect(page.locator("#recovery-result")).to_be_hidden()
        self.observe_accessibility(page,family,"DONE")
        self.assertEqual([],errors,family)
        print("MM110_LAB_FAMILY_BROWSER "+family+(" core" if family in GROUPS else " supplement")+" phases, alternative, withdrawal; no gate credit",flush=True)

def family_test(family):
    def run(self):
        self.exercise(family)
    run.__name__=lab_test_method(family)
    return run

# Preserve core identities; supplement IDs are normalized without collisions.
_names=[lab_test_method(f) for f in ALL_GROUPS]
if len(set(_names))!=len(ALL_GROUPS):
    raise ValueError("duplicate scenario test identity")
for _family in sorted(ALL_GROUPS):
    setattr(FamilyLabBrowser,lab_test_method(_family),family_test(_family))
