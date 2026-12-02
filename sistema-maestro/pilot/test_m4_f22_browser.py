import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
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
                    page.locator("#solution").fill(sol)
                    page.locator("input[name=reason]").nth(k).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F22_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    labels=page.evaluate(r"""() => [...document.querySelectorAll('svg text')].filter(t=>t.getBoundingClientRect().width>0&&t.getBoundingClientRect().height>0).map(t=>{
                        const s=getComputedStyle(t),f=s.fill.match(/^rgb\((\d+),\s*(\d+),\s*(\d+)\)$/);
                        const lum=f?f.slice(1).map(Number).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((a,x,i)=>a+x*[.2126,.7152,.0722][i],0):null;
                        return {text:t.textContent,ratio:lum===null?null:1.05/(lum+.05),halo:s.stroke==='rgb(255, 255, 255)'&&parseFloat(s.strokeWidth)>=3&&s.paintOrder.startsWith('stroke')};
                    })""")
                    self.assertTrue(labels)
                    for label in labels:
                        self.assertTrue(label["halo"],label)
                        self.assertIsNotNone(label["ratio"],label)
                        self.assertGreaterEqual(label["ratio"],4.5,label)
                    print("F22_SVG_LABEL_CONTRAST",len(labels),min(t["ratio"] for t in labels),flush=True)
                    self.assertEqual([],r["violations"])
                    page.locator("#next").click()
                    expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
