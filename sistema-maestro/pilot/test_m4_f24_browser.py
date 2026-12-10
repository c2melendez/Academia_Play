import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_set_test_support import fill_set,fill_step
from mm110_svg_contrast import assert_svg_label_contrast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m4_f24 import answer

class CompoundBrowser(unittest.TestCase):
    def test_logic_bridge_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m4-f24")
                    expect(page.locator("#tutor-b")).to_be_visible()
                    expect(page.locator("#start")).to_be_hidden()
                    page.locator("#tutor-b").click()
                    expect(page.locator("#compound-demo")).to_be_visible()
                    expect(page.locator("#logic-result")).to_contain_text("[-2,2]")
                    page.locator("#logic-op").focus()
                    page.locator("#logic-op").press("ArrowDown")
                    expect(page.locator("#logic-result")).to_contain_text("R · Todo real")
                    page.goto(url+"/m4-f23")
                    expect(page).to_have_url(url+"/m4-f24")
                    a=page.evaluate("async()=>await(await fetch('/api/f24/active')).json()")
                    p,q,k=answer(a)
                    fill_step(page,"F24",p);fill_set(page,"solution",q)
                    page.locator("input[name=reason]").nth(k).check()
                    submit = page.get_by_role("button", name="Registrar respuesta")
                    submissions = []

                    def track_submission(request):
                        if request.method == "POST" and request.url == url + "/api/f24/submit":
                            submissions.append(request)

                    page.on("request", track_submission)
                    fill_set(page, "branch-one", "(-inf,3/5]")
                    branch = page.locator("#natural-set-branch-one")
                    denominator = branch.locator(".set-den:visible")
                    denominator.fill("-00")
                    expect(denominator).to_have_attribute("aria-invalid", "true")
                    expect(denominator).to_have_accessible_description("El denominador de una fracción no puede ser cero.")
                    submit.press("Enter")
                    expect(denominator).to_be_focused()
                    self.assertEqual(a, page.evaluate("async()=>await(await fetch('/api/f24/active')).json()"))
                    self.assertEqual([], submissions)
                    denominator.fill("5")
                    expect(denominator).not_to_have_attribute("aria-invalid", "true")
                    expect(branch.get_by_role("status")).to_be_empty()
                    expect(page.locator("#branch-one")).to_have_value("(-inf,3/5]")
                    fill_step(page,"F24",p)
                    submit.click()
                    expect(page.locator("#feedback")).to_be_focused()
                    print("MM110_FOCUS_RETURN "+"F24",flush=True)
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    self.assertEqual(1, len(submissions))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F24_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    assert_svg_label_contrast(self,page)
                    self.assertEqual([],r["violations"])
                    page.locator("#next").click()
                    expect(page.locator("#status")).to_be_focused()
                    expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
