"""Literal contextual keyboard, unchanged native answer and exam boundary."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"tests")]
from mm110_course_http import Server
from test_mm110_m4_f22 import answer
from test_mm110_m4_cumulative import complete

class MathInputBrowser(unittest.TestCase):
    def test_literal_interval_practice_and_protected_exam(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite",review_only=True) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base+"/m4-f22")
                    page.locator("#tutor-a").click()
                    expect(page.locator("#math-solution summary")).to_be_visible()
                    page.locator("#math-solution summary").click()
                    field=page.locator("#solution");field.fill("(-inf,3/2)")
                    expect(page.locator("#math-solution mfrac")).to_have_count(1)
                    self.assertEqual("(-inf,3/2)",field.input_value())
                    page.locator('#math-solution button[data-literal="union"]').click()
                    self.assertEqual("(-inf,3/2)union",field.input_value())
                    field.fill("[3/0,5]")
                    expect(page.locator("#math-solution mfrac")).to_have_count(1)
                    self.assertEqual("[3/0,5]",field.input_value())
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    learner=server.course.m2.learner_for_token(token)
                    active=server.course.m4_stores["F22"].active(learner)
                    q,k=answer(active);field.fill(q)
                    page.locator('input[name="reason"][value="'+str(k)+'"]').check()
                    page.locator("#answer button[type=submit]").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    self.assertEqual(0,server.course.m4_stores["F22"].progress(learner)["completed"])
                    page.goto(base+"/m4-f28");page.locator("#tutor-a").click()
                    expect(page.locator("#math-solution summary")).to_be_visible()
                    page.locator("#math-solution summary").click()
                    expect(page.locator('#math-solution button[data-literal=":"]')).to_be_visible()
                    expect(page.locator('#math-solution button[data-literal="union"]')).to_have_count(0)
                    page.locator("#context-kind").select_option("real")
                    expect(page.locator('#math-solution button[data-literal="union"]')).to_be_visible()
                    expect(page.locator('#math-solution button[data-literal=":"]')).to_have_count(0)
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    # Complete practice with the existing independent fixtures, then enter an exam.
                    from test_mm110_m4_f28 import answer as context_answer
                    active=server.course.m4_stores["F28"].active(learner);p,q,k=context_answer(active)
                    server.course.m4_stores["F28"].submit(learner,active["attempt_id"],q,k,p)
                    complete(server.course.m4_stores,learner)
                    page.goto(base+"/m4-exam");page.locator("#start").click()
                    expect(page.locator("#math-solution summary")).to_be_visible()
                    page.locator("#math-solution summary").click()
                    page.locator("#solution").fill("3/0")
                    self.assertEqual("3/0",page.locator("#solution").input_value())
                    self.assertEqual(403,page.request.get(base+"/api/mm110/bridges").status)
                    expect(page.locator("#review")).to_be_hidden()
                    self.assertEqual("M4",server.course.active_module(learner))
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_m2_radicals_literal_and_context_switch(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite",review_only=True) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base+"/m2-f12")
                    page.locator("#tutor-a").click()
                    panel=page.locator("#math-numerator");field=page.locator("#numerator")
                    expect(panel.locator("summary")).to_be_visible();panel.locator("summary").click()
                    expect(page.locator("#math-denominator")).to_be_hidden()
                    expect(page.locator("#math-excluded")).to_be_hidden()
                    field.fill("-8");field.select_text()
                    panel.locator('button[data-literal="cbrt("]').click()
                    self.assertEqual("cbrt(-8)",field.input_value())
                    expect(panel.locator("mroot")).to_have_count(1)
                    expect(panel.locator("msup")).to_have_count(0)
                    field.fill("(-8)^(1/3)")
                    expect(panel.locator("msup")).to_have_count(1)
                    expect(panel.locator("mroot")).to_have_count(0)
                    self.assertEqual("(-8)^(1/3)",field.input_value())
                    field.fill("-8^2")
                    expect(panel.locator("msup")).to_have_count(0)
                    self.assertEqual("-8^2",field.input_value())
                    field.fill("sqrt(x^2)")
                    expect(panel.locator("msqrt msup")).to_have_count(1)
                    field.fill("abs(x)")
                    expect(panel.locator("mo")).to_have_count(2)
                    field.fill("3/0")
                    expect(panel.locator("mfrac")).to_have_count(1)
                    self.assertEqual("3/0",field.input_value())
                    field.fill("1/2x")
                    expect(panel.locator("mfrac")).to_have_count(0)
                    self.assertEqual("1/2x",field.input_value())
                    field.fill("");panel.locator('button[data-literal="sqrt("]').click()
                    self.assertEqual("sqrt()",field.input_value())
                    self.assertEqual(5,field.evaluate("(e)=>e.selectionStart"))
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    learner=server.course.m2.learner_for_token(token)
                    from test_mm110_m2_f12_f13 import FIXTURES,solve
                    from mm110_m2_f08 import ALL_INDEX
                    active=server.course.m2.active(learner)
                    p,q,k=FIXTURES[active["id"]];field.fill(p)
                    page.get_by_label(ALL_INDEX[active["id"]]["choices"][k],exact=True).check()
                    page.locator("#answer button[type=submit]").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    self.assertEqual(0,server.course.m2.progress(learner,"F12")["completed"])
                    page.goto(base+"/m2-f13");page.locator("#tutor-a").click()
                    expect(page.locator("#math-numerator summary")).to_be_visible()
                    page.locator("#math-numerator summary").click()
                    expect(page.locator('#math-numerator button[data-literal="sqrt("]')).to_be_visible()
                    expect(page.locator('#math-numerator button[data-literal="cbrt("]')).to_have_count(0)
                    expect(page.locator("#math-denominator summary")).to_be_visible()
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    solve(server.course.m2,learner,server.course.m2.active(learner))
                    page.goto(base+"/m2-exam");page.locator("#start").click()
                    for n in range(6):
                        expect(page.locator("#progress")).to_have_attribute("value",str(n))
                        exam=server.course.m2.cumulative_status(learner)
                        family=exam["question"]["family"]
                        target="#math-exclusions" if family=="F08" else "#math-numerator"
                        expect(page.locator(target+" summary")).to_be_visible()
                        if family=="F12":
                            page.locator(target+" summary").click()
                            expect(page.locator(target+' button[data-literal="cbrt("]')).to_be_visible()
                        self.assertEqual(403,page.request.get(base+"/api/mm110/bridges").status)
                        expect(page.locator("#review")).to_be_hidden()
                        page.locator("#skip").click()
                        expect(page.locator("#progress")).to_have_attribute("value",str(n+1))
                    expect(page.locator("#finish-panel")).to_be_visible()
                    expect(page.locator("#review")).to_be_hidden()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
