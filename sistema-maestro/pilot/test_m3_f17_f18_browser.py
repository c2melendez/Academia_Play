"""Browser interaction, prerequisite and family isolation."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from mm110_m3_f14 import ALL_INDEX
from test_mm110_m3_f17_f18 import FIXTURES
class RationalHigherBrowser(unittest.TestCase):
    def test_domain_and_substitution_bridges(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    for f,other in (("f17","f18"),("f18","f17")):
                        page.goto(url+"/m3-"+f)
                        expect(page.locator("#status")).to_contain_text("Completa M0–M2")
                        expect(page.locator("#start")).to_be_hidden()
                        page.locator("#tutor-b").click()
                        a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",f)
                        self.assertEqual(403,page.evaluate("async f=>(await fetch('/api/'+f+'/progress')).status",other))
                        page.goto(url+"/m3-"+other)
                        expect(page).to_have_url(url+"/m3-"+f)
                        p,q,k=FIXTURES[a["id"]]
                        page.locator("#step").fill(p);page.locator("#solution").fill(q)
                        page.get_by_label(ALL_INDEX[a["id"]]["choices"][k],exact=True).check()
                        page.get_by_role("button",name="Registrar respuesta").click()
                        if f=="f17":
                            expect(page.locator("#domain-panel")).to_be_visible()
                            page.locator("#domain-test").click()
                            expect(page.locator("#domain-decision")).to_have_text("Excluido")
                        else:
                            expect(page.locator("#substitution-panel")).to_be_visible()
                            page.locator("#u-one").click();page.locator("#u-four").click()
                            expect(page.locator("#u-four-roots")).to_have_text("x=−2 o x=2")
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        print(f.upper()+"_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                        self.assertEqual([],r["violations"])
                        page.locator("#next").click()
                        expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
