"""Browser interaction and family isolation."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from mm110_m3_f14 import ALL_INDEX
from test_mm110_m3_f19_f20 import FIXTURES
class RadicalAbsoluteBrowser(unittest.TestCase):
    def test_radical_and_distance_bridges(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    for f,other in (("f19","f20"),("f20","f19")):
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
                        if f=="f19":
                            expect(page.locator("#radical-panel")).to_be_visible()
                            page.locator("#radical-neg").click();page.locator("#radical-pos").click()
                            expect(page.locator("#radical-neg-result")).to_contain_text("candidato extraño")
                            expect(page.locator("#radical-pos-result")).to_contain_text("solución válida")
                            for case,roots,solutions in (("0",[-2,5],"5"),("1",[-3,-2],"vacío"),("2",[5],"5"),("3",[2,7],"2; 7")):
                                page.locator("#rad-case").select_option(case)
                                page.locator("#rad-check").click()
                                expect(page.locator("#rad-depth-status")).to_contain_text("Elige")
                                for x in roots:
                                    page.locator("#rad-candidate").select_option(str(x))
                                    page.locator("#rad-decision").select_option("no" if x>=0 else "yes")
                                    page.locator("#rad-check").click()
                                    expect(page.locator("#rad-depth-status")).to_contain_text("Revisa tu predicción")
                                    row=page.locator('#rad-depth-rows tr[data-x="'+str(x)+'"]')
                                    expect(row.locator("td").nth(1)).to_have_text(str(x*x))
                                    expect(row.locator("td").nth(2)).to_have_text(str(abs(x)))
                                    expect(row).to_have_attribute("data-valid","true" if x>=0 else "false")
                                expect(page.locator("#rad-depth-result")).to_contain_text("Conjunto solución real: "+solutions+".")
                                expect(page.locator("#rad-depth-rows tr")).to_have_count(len(roots))
                                page.locator("#rad-reset").click()
                                expect(page.locator("#rad-depth-rows tr")).to_have_count(0)
                            print("MM110_F19_DEPTH 4 equations 7 exact candidate checks 7 incorrect predictions",flush=True)
                        else:
                            expect(page.locator("#absolute-panel")).to_be_visible()
                            page.locator("#distance").fill("0")
                            expect(page.locator("#distance-result")).to_contain_text("una solución")
                            expect(page.locator("#distance-left")).to_be_visible()
                            expect(page.locator("#distance-right")).to_be_hidden()
                            expect(page.locator("#distance-left-label")).to_have_text("x=3")
                            expect(page.locator("#distance-right-label")).to_be_hidden()
                            page.locator("#distance").fill("-1")
                            expect(page.locator("#distance-result")).to_contain_text("sin solución")
                            expect(page.locator("#distance-left")).to_be_hidden()
                            expect(page.locator("#distance-right")).to_be_hidden()
                            for distance in range(1,6):
                                page.locator("#distance").fill(str(distance))
                                expect(page.locator("#distance-left")).to_be_visible()
                                expect(page.locator("#distance-right")).to_be_visible()
                                expect(page.locator("#distance-left-label")).to_have_text("x="+str(3-distance))
                                expect(page.locator("#distance-right-label")).to_have_text("x="+str(3+distance))
                                expect(page.locator("#distance-left")).to_have_attribute("cx",str(150-20*distance))
                                expect(page.locator("#distance-right")).to_have_attribute("cx",str(150+20*distance))
                            page.locator("#distance").fill("4")
                            expect(page.locator("#distance-result")).to_contain_text("x=-1 o x=7")
                            # Use real HTML labels against a known opaque
                            # background; keep the existing strict axe gate.
                            for width in (320,390):
                                page.set_viewport_size({"width":width,"height":844})
                                for dist in (0,1,5):
                                    page.locator("#distance").fill(str(dist))
                                    metrics=page.locator(".distance-labels").evaluate("""e => {
                                        const bounds=e.getBoundingClientRect();
                                        const svg=e.parentElement.querySelector('svg');
                                        const matrix=svg.getScreenCTM();
                                        return [...e.querySelectorAll('span:not([hidden])')].map(label=>{
                                            const style=getComputedStyle(label), box=label.getBoundingClientRect();
                                            const mark=document.getElementById(label.id.replace('-label',''));
                                            const p=new DOMPoint(Number(mark.getAttribute('cx')),25).matrixTransform(matrix);
                                            return {text:label.textContent,color:style.color,background:style.backgroundColor,
                                                delta:Math.abs(box.left+box.width/2-p.x),inside:box.left>=bounds.left-1&&box.right<=bounds.right+1};
                                        });
                                    }""")
                                    self.assertEqual(1 if dist==0 else 2,len(metrics))
                                    for mark in metrics:
                                        self.assertEqual("rgb(20, 36, 56)",mark["color"])
                                        self.assertEqual("rgb(255, 255, 255)",mark["background"])
                                        self.assertLessEqual(mark["delta"],1)
                                        self.assertTrue(mark["inside"],mark)
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                            page.locator("#distance").fill("-1")
                            expect(page.locator("#distance-left-label")).to_be_hidden()
                            expect(page.locator("#distance-right-label")).to_be_hidden()
                            page.locator("#distance").fill("4")
                            print("MM110_F20_HTML_LABELS aligned and opaque at 320/390px",flush=True)
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        print(f.upper()+"_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                        self.assertEqual([],r["violations"])
                        if f=="f20":self.assertNotIn("color-contrast",[x["id"] for x in r["incomplete"]])
                        page.locator("#next").click()
                        expect(page.locator("#status")).to_be_focused()
                        expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
