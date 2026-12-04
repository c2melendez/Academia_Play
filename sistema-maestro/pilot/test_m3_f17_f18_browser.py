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
                        expect(page.locator("#feedback")).to_be_focused()
                        print("MM110_FOCUS_RETURN "+f.upper(),flush=True)
                        if f=="f17":
                            expect(page.locator("#domain-panel")).to_be_visible()
                            page.locator("#domain-test").click()
                            expect(page.locator("#domain-decision")).to_have_text("Excluido")
                            expect(page.locator("#rational-build")).to_be_visible()
                            for case,excluded,lcd,poly,roots,final in (
                                ("0","1;-2",("1","1","-2"),("0","3","-6"),"2","2"),
                                ("1","2",("1","-4","4"),("-1","4","-3"),"3;1","1;3"),
                                ("2","2;-2",("1","0","-4"),("0","0","0"),"R","dominio"),
                                ("3","-2;1",("1","1","-2"),("0","3","-3"),"1","vacío")):
                                page.locator("#rational-case").select_option(case)
                                page.locator("#rational-excluded").fill("999")
                                for i,val in zip((2,1,0),lcd):page.locator("#rational-l"+str(i)).fill(val)
                                page.locator("#rational-domain-check").click()
                                expect(page.locator("#rational-domain-status")).to_contain_text("Revisa")
                                expect(page.locator("#rational-polynomial")).to_be_hidden()
                                page.locator("#rational-excluded").fill(excluded)
                                page.locator("#rational-l2").fill("0")
                                page.locator("#rational-domain-check").click()
                                expect(page.locator("#rational-domain-status")).to_contain_text("multiplicidad")
                                page.locator("#rational-l2").fill(lcd[0])
                                page.locator("#rational-domain-check").click()
                                expect(page.locator("#rational-polynomial")).to_be_visible()
                                for i,val in zip((2,1,0),poly):page.locator("#rational-p"+str(i)).fill(val)
                                page.locator("#rational-p0").fill("999")
                                page.locator("#rational-poly-check").click()
                                expect(page.locator("#rational-candidates")).to_be_hidden()
                                page.locator("#rational-p0").fill(poly[2])
                                page.locator("#rational-poly-check").click()
                                expect(page.locator("#rational-candidates")).to_be_visible()
                                page.locator("#rational-roots").fill("999")
                                page.locator("#rational-root-check").click()
                                expect(page.locator("#rational-filter")).to_be_hidden()
                                page.locator("#rational-roots").fill(roots)
                                page.locator("#rational-root-check").click()
                                expect(page.locator("#rational-filter")).to_be_visible()
                                page.locator("#rational-final").fill("R" if case=="2" else "999")
                                page.locator("#rational-final-check").click()
                                expect(page.locator("#rational-result")).to_contain_text("Revisa")
                                page.locator("#rational-final").fill(final)
                                page.locator("#rational-final-check").click()
                                expect(page.locator("#rational-result")).to_contain_text("Correcto")
                                page.locator("#rational-excluded").fill("")
                                expect(page.locator("#rational-polynomial")).to_be_hidden()
                                expect(page.locator("#rational-filter")).to_be_hidden()
                            self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                            print("MM110_F17_DEPTH 4 exact domain/LCD/polynomial/candidate/filter constructions; 20 negative checks",flush=True)
                        else:
                            expect(page.locator("#substitution-panel")).to_be_visible()
                            page.locator("#u-one").click();page.locator("#u-four").click()
                            expect(page.locator("#u-four-roots")).to_have_text("x=−2 o x=2")
                            for case,u,x,rows in (("0","0;36","-6;0;6",2),("1","-4;9","-3;3",2),("2","-9;-4","vacio",2),("3","4","-2;2",1)):
                                page.locator("#bq-case").select_option(case)
                                page.locator("#bq-u").fill("999")
                                page.locator("#bq-check-u").click()
                                expect(page.locator("#bq-u-msg")).to_contain_text("Revisa")
                                expect(page.locator("#bq-back")).to_be_hidden()
                                page.locator("#bq-u").fill(u)
                                page.locator("#bq-check-u").click()
                                expect(page.locator("#bq-rows tr")).to_have_count(rows)
                                page.locator("#bq-x").fill("999")
                                page.locator("#bq-check-x").click()
                                expect(page.locator("#bq-x-msg")).to_contain_text("Revisa")
                                page.locator("#bq-x").fill(x)
                                page.locator("#bq-check-x").click()
                                expect(page.locator("#bq-x-msg")).to_contain_text("Correcto")
                                page.locator("#bq-u").fill("999")
                                expect(page.locator("#bq-back")).to_be_hidden()
                            print("MM110_F18_DEPTH 4 complete bicuadratic sets 8 negative checks",flush=True)
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        print(f.upper()+"_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                        self.assertEqual([],r["violations"])
                        page.locator("#next").click()
                        expect(page.locator("#status")).to_be_focused()
                        expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
