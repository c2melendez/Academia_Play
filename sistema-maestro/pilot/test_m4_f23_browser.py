import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_set_test_support import fill_set
from mm110_svg_contrast import assert_svg_label_contrast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from mm110_m4_f22 import ALL_INDEX
from test_mm110_m4_f23 import FIXTURES

class AffineBrowser(unittest.TestCase):
    def test_order_bridge_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m4-f23")
                    expect(page.locator("#tutor-b")).to_be_visible()
                    expect(page.locator("#start")).to_be_hidden()
                    page.locator("#tutor-b").click()
                    expect(page.locator("#order-demo")).to_be_visible()
                    expect(page.locator("#order-result")).to_contain_text("4 < 10")
                    page.locator("#scale").select_option("-2")
                    expect(page.locator("#order-result")).to_contain_text("-4 > -10")
                    page.goto(url+"/m4-f22")
                    expect(page).to_have_url(url+"/m4-f23")
                    expect(page.locator("#order-demo")).to_be_visible()
                    a=page.evaluate("async()=>await(await fetch('/api/f23/active')).json()")
                    p,q=FIXTURES[a["id"].removeprefix("m4-f23-")]
                    i=ALL_INDEX[a["id"]]
                    field=page.locator("#step")
                    keys=page.locator("#step + .relation-keys")
                    expect(keys).to_be_visible()
                    field.fill("2x3")
                    field.evaluate("(e)=>e.setSelectionRange(2,2)")
                    keys.get_by_role("button",name="≤",exact=True).click()
                    expect(field).to_have_value("2x<=3")
                    expect(field).to_be_focused()
                    field.fill(p);fill_set(page,"solution",q)
                    page.get_by_label(i["choices"][i["correct_reason"]],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_be_focused()
                    print("MM110_FOCUS_RETURN "+"F23",flush=True)
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F23_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    assert_svg_label_contrast(self,page)
                    self.assertEqual([],r["violations"])
                    page.locator("#next").click()
                    expect(page.locator("#status")).to_be_focused()
                    expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
