import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_set_test_support import fill_set
from mm110_svg_contrast import assert_svg_label_contrast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m4_f22 import answer

class IntervalBrowser(unittest.TestCase):
    def test_explore_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m4-f22")
                    expect(page.locator("#tutor-b")).to_be_visible()
                    expect(page.locator("#start")).to_be_hidden()
                    page.locator("#tutor-b").click()
                    expect(page.locator("#explore")).to_be_visible()
                    expect(page.locator("#set-result")).to_contain_text("Ambos excluyen 0")
                    page.locator("#a-closed").check()
                    expect(page.locator("#set-result")).to_contain_text("[-4,4]")
                    page.locator("#op").select_option("intersection")
                    expect(page.locator("#set-result")).to_contain_text("Vacío")
                    page.locator("#b-closed").check()
                    expect(page.locator("#set-result")).to_contain_text("[0,0]")
                    page.reload()
                    expect(page.locator("#explore")).to_be_visible()
                    a=page.evaluate("async()=>await(await fetch('/api/f22/active')).json()")
                    sol,k=answer(a)
                    fill_set(page,"solution",sol)
                    page.locator("input[name=reason]").nth(k).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_be_focused()
                    print("MM110_FOCUS_RETURN F22",flush=True)
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F22_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    assert_svg_label_contrast(self,page)
                    self.assertEqual([],r["violations"])
                    page.locator("#next").click()
                    expect(page.locator("#status")).to_be_focused()
                    expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
