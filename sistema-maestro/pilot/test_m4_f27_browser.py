import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_set_test_support import fill_set,fill_step
from mm110_svg_contrast import assert_svg_label_contrast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m4_f27 import answer

class AbsoluteBrowser(unittest.TestCase):
    def test_distance_threshold_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m4-f27")
                    expect(page.locator("#tutor-b")).to_be_visible()
                    expect(page.locator("#start")).to_be_hidden()
                    page.locator("#tutor-b").click()
                    expect(page.locator("#absolute-demo")).to_be_visible()
                    expect(page.locator("#abs-result")).to_contain_text("[-1,3]")
                    page.locator("#abs-radius").focus()
                    page.locator("#abs-radius").press("ArrowDown")
                    expect(page.locator("#abs-result")).to_contain_text("[0,2]")
                    page.locator("#abs-radius").select_option("0")
                    expect(page.locator("#abs-result")).to_contain_text("[1,1]")
                    page.locator("#abs-rel").select_option("gt")
                    expect(page.locator("#abs-result")).to_contain_text("(-inf,1) union (1,inf)")
                    page.locator("#abs-radius").select_option("-1")
                    expect(page.locator("#abs-result")).to_contain_text("R ·")
                    page.locator("#abs-rel").select_option("lt")
                    expect(page.locator("#abs-result")).to_contain_text("Vacío")
                    # Every supported threshold and comparison: exact result
                    # and graphical distinction between points, empty set,
                    # bounded intervals and unbounded rays.
                    cases={
                        -1:[("le","Vacío",0,0,0),("lt","Vacío",0,0,0),("ge","R",2,0,0),("gt","R",2,0,0)],
                        0:[("le","[1,1]",0,1,0),("lt","Vacío",0,0,0),("ge","R",2,0,0),("gt","(-inf,1) union (1,inf)",2,0,1)],
                        1:[("le","[0,2]",0,2,0),("lt","(0,2)",0,0,2),("ge","(-inf,0] union [2,inf)",2,2,0),("gt","(-inf,0) union (2,inf)",2,0,2)],
                        2:[("le","[-1,3]",0,2,0),("lt","(-1,3)",0,0,2),("ge","(-inf,-1] union [3,inf)",2,2,0),("gt","(-inf,-1) union (3,inf)",2,0,2)]
                    }
                    for radius,options in cases.items():
                        page.locator("#abs-radius").select_option(str(radius))
                        for relation,solution,rays,closed,opened in options:
                            page.locator("#abs-rel").select_option(relation)
                            expect(page.locator("#abs-result")).to_contain_text(solution+" ·")
                            expect(page.locator("[data-abs-ray]")).to_have_count(rays)
                            expect(page.locator("[data-abs-end=closed]")).to_have_count(closed)
                            expect(page.locator("[data-abs-end=open]")).to_have_count(opened)
                    print("MM110_F27_NATIVE_16 threshold/comparison representations",flush=True)
                    page.goto(url+"/m4-f26")
                    expect(page).to_have_url(url+"/m4-f27")
                    a=page.evaluate("async()=>await(await fetch('/api/f27/active')).json()")
                    p,q,k=answer(a)
                    fill_step(page,"F27",p);fill_set(page,"solution",q)
                    page.locator("input[name=reason]").nth(k).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_be_focused()
                    print("MM110_FOCUS_RETURN "+"F27",flush=True)
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F27_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    assert_svg_label_contrast(self,page)
                    self.assertEqual([],r["violations"])
                    page.locator("#next").click()
                    expect(page.locator("#status")).to_be_focused()
                    expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
