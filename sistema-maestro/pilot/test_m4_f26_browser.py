import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_svg_contrast import assert_sign_table_contrast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m4_f26 import answer

class RationalSignBrowser(unittest.TestCase):
    def test_pole_hole_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m4-f26")
                    expect(page.locator("#tutor-b")).to_be_visible()
                    expect(page.locator("#start")).to_be_hidden()
                    page.locator("#tutor-b").click()
                    expect(page.locator("#rational-demo")).to_be_visible()
                    expect(page.locator("#rat-exclusion")).to_have_text("No definido (polo)")
                    assert_sign_table_contrast(self,page,"#rational-demo table",19)
                    page.locator("#rational-case").focus()
                    page.locator("#rational-case").press("ArrowDown")
                    expect(page.locator("#rat-exclusion")).to_have_text("No definido (hueco)")
                    expect(page.locator("#rational-result")).to_contain_text("[-1,3) union (3,inf)")
                    assert_sign_table_contrast(self,page,"#rational-demo table",19)
                    # Negative check: white-on-white must be rejected, then restore.
                    cell=page.locator("#rational-demo td").first
                    cell.evaluate("(e)=>e.style.color='white'")
                    with self.assertRaises(AssertionError):
                        assert_sign_table_contrast(self,page,"#rational-demo table",19)
                    cell.evaluate("(e)=>e.style.removeProperty('color')")
                    assert_sign_table_contrast(self,page,"#rational-demo table",19)
                    page.goto(url+"/m4-f25")
                    expect(page).to_have_url(url+"/m4-f26")
                    a=page.evaluate("async()=>await(await fetch('/api/f26/active')).json()")
                    p,q,k=answer(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill(q)
                    page.locator("input[name=reason]").nth(k).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F26_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    assert_sign_table_contrast(self,page,"#rational-demo table",19)
                    self.assertEqual([],r["violations"])
                    page.locator("#next").click()
                    expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
