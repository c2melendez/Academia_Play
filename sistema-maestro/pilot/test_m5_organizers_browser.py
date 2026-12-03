import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_svg_contrast import assert_svg_label_contrast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m5_oracle import values
class M5Organizers(unittest.TestCase):
    def test_seven_organizers_and_tutor(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    for n in range(29,36):
                        page.goto(base+"/m5-f"+str(n));expect(page.locator("#tutor-a")).to_be_visible()
                        expect(page.locator("#start")).to_be_hidden()
                        expect(page.locator("#prediction-stimulus")).to_contain_text("Datos del ejemplo:")
                        if n==34:
                            expect(page.locator("#prediction-stimulus")).to_contain_text("L1: y=x; L2:")
                            expect(page.locator("#prediction-stimulus")).not_to_contain_text("Coincidentes")
                        page.locator("#prediction").fill("Mi predicción")
                        page.locator("#predict").click();expect(page.locator("#manipulation")).to_be_visible()
                        before=page.locator("#lab-result").inner_text()
                        page.locator("#u").focus();page.keyboard.press("ArrowLeft")
                        if n==34:page.locator("#case").select_option("3")
                        expect(page.locator("#lab-result")).not_to_have_text(before)
                        if n<35:
                            expect(page.locator("#representation-table")).to_be_visible()
                            self.assertGreaterEqual(page.locator("#representation-values tr").count(),3)
                        else:expect(page.locator("#representation-table")).to_be_hidden()
                        if n==29:
                            page.locator("#case").select_option("2");expect(page.locator("#lab-result")).to_contain_text("reflejo P′")
                            page.locator("#case").select_option("4");expect(page.locator("#lab-result")).to_contain_text("pertenece")
                        if n==31:
                            expect(page.locator("#mid-build")).to_be_visible()
                            for case,x,y in (("0",3,-3),("1",-2,1),("2",-1,2)):
                                page.locator("#mid-case").select_option(case)
                                page.locator("#mid-x").fill(str(x+1))
                                page.locator("#mid-y").fill(str(y))
                                page.locator("#mid-check").click()
                                expect(page.locator("#mid-status")).to_contain_text("Revisa")
                                expect(page.locator("#mid-proof")).to_be_hidden()
                                page.locator("#mid-x").fill(str(x))
                                page.locator("#mid-check").click()
                                expect(page.locator("#mid-status")).to_contain_text("Correcto")
                                expect(page.locator("#mid-proof")).to_contain_text("B=2M−A=("+str(x)+","+str(y)+")")
                            expect(page.locator("#mid-proof")).to_contain_text("longitud cero")
                            print("MM110_F31_DEPTH 3 reconstructed endpoints 3 negative cases",flush=True)
                        if n==34:
                            # Both coincident and perpendicular corner-to-corner
                            # diagonals must have nonzero extent in equal units.
                            page.locator("#case").select_option("0")
                            native=page.locator("#marks [data-native-line=true]")
                            expect(native).to_have_count(2)
                            def endpoints():
                                return native.evaluate_all("els=>els.map(e=>['x1','y1','x2','y2'].map(k=>Number(e.getAttribute(k))))")
                            self.assertEqual([[60,230,260,30]]*2,endpoints())
                            page.locator("#case").select_option("2")
                            page.locator("#v").focus()
                            page.keyboard.press("Home")
                            for _ in range(4):page.keyboard.press("ArrowRight")
                            expect(page.locator("#lab-result")).to_contain_text("perpendiculares")
                            self.assertEqual([[60,230,260,30],[60,30,260,230]],endpoints())
                            page.locator("#case").select_option("4");expect(page.locator("#lab-result")).to_contain_text("perpendiculares; intersección")
                            expect(page.locator("#perpendicular-build")).to_be_visible()
                            for direction,u,v in (("2,1",-1,2),("1,2",-2,1),("2,-1",1,2),("3,0",0,2),("0,3",2,0)):
                                page.locator("#direction-case").select_option(direction)
                                for x,y in ((0,0),(1,1),(u,v)):
                                    page.locator("#perp-u").fill(str(x))
                                    page.locator("#perp-v").fill(str(y))
                                    page.locator("#perp-check").click()
                                    p,q=map(int,direction.split(","))
                                    if not x and not y:expect(page.locator("#perp-result")).to_contain_text("no ambos cero")
                                    else:
                                        dot=p*x+q*y
                                        expect(page.locator("#perp-result")).to_contain_text("producto escalar="+str(dot)+".")
                                        expect(page.locator("#perp-result")).to_contain_text("Correcto" if dot==0 else "Revisa")
                            print("MM110_F34_PERPENDICULAR_BUILD 5 directions 15 checks",flush=True)
                        if n==35:
                            expect(page.locator('[data-axis-title="x"]')).to_have_text("t (min)")
                            expect(page.locator('[data-axis-title="y"]')).to_have_text("V (L)")
                            expect(page.locator('[data-axis="x"][data-tick="2"]')).to_have_text("4")
                            expect(page.locator('[data-axis="y"][data-tick="4"]')).to_have_text("16")
                            expect(page.locator('[data-axis="x"][data-tick="-1"]')).to_have_count(0)
                            page.locator("#query-time").focus();page.keyboard.press("End");expect(page.locator("#lab-result")).to_contain_text("fuera del dominio")
                            expect(page.locator("#model-table tbody tr")).to_have_count(3)
                            expect(page.locator("#query-time")).to_have_attribute("aria-valuetext","6 minutos")
                            page.locator("#query-time").focus();page.keyboard.press("Home")
                            page.locator("#query-time").focus();page.keyboard.press("ArrowRight")
                            page.locator("#u").focus();page.keyboard.press("Home")
                            expect(page.locator("#u")).to_have_attribute("aria-valuetext","-1 litros por minuto")
                            expect(page.locator("#lab-result")).to_contain_text("disminuye")
                            expect(page.locator("#model-table tbody tr").nth(0).locator("td").nth(1)).to_have_text("11")
                            expect(page.locator("#model-table tbody tr").nth(2).locator("td").nth(1)).to_have_text("7")
                            for _ in range(4):page.keyboard.press("ArrowRight")
                            expect(page.locator("#lab-result")).to_contain_text("permanece constante")
                            expect(page.locator("#model-table tbody tr").nth(2).locator("td").nth(1)).to_have_text("11")
                            page.keyboard.press("End")
                            expect(page.locator("#lab-result")).to_contain_text("aumenta")
                            expect(page.locator("#model-table tbody tr").nth(2).locator("td").nth(1)).to_have_text("15")
                            expect(page.locator("#rate-build")).to_be_visible()
                            for case,m,b,v,out in (("0","3/2","4","10","Interpolación"),("1","-3/2","31/2","5","Extrapolación"),("2","0","9","fuera","fuera del dominio"),("3","3/2","1/2","5","Coincide")):
                                page.locator("#rate-case").select_option(case)
                                page.locator("#rate-m").fill("999")
                                page.locator("#rate-b").fill(b)
                                page.locator("#rate-check").click()
                                expect(page.locator("#rate-status")).to_contain_text("Revisa la tasa")
                                expect(page.locator("#rate-query")).to_be_hidden()
                                page.locator("#rate-m").fill(m)
                                page.locator("#rate-b").fill("999")
                                page.locator("#rate-check").click()
                                expect(page.locator("#rate-status")).to_contain_text("Revisa el intercepto")
                                page.locator("#rate-b").fill(b)
                                page.locator("#rate-check").click()
                                expect(page.locator("#rate-status")).to_contain_text("Correcto")
                                expect(page.locator("#rate-query")).to_be_visible()
                                page.locator("#rate-value").fill("999")
                                page.locator("#rate-predict").click()
                                expect(page.locator("#rate-result")).to_contain_text("Revisa")
                                page.locator("#rate-value").fill(v)
                                page.locator("#rate-predict").click()
                                expect(page.locator("#rate-result")).to_contain_text(out)
                                page.locator("#rate-m").fill("")
                                expect(page.locator("#rate-query")).to_be_hidden()
                            print("MM110_F35_DEPTH 4 exact models and queries 12 negative checks",flush=True)
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        print("M5_F"+str(n)+"_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                        assert_svg_label_contrast(self,page)
                        self.assertEqual([],result["violations"])
                        for check in result["incomplete"]:
                            print("M5_INCOMPLETE",n,check["id"],[(node["target"],node.get("failureSummary")) for node in check["nodes"]],flush=True)
                        if n in (30,31,32):
                            xy=-2 if n==31 else 0
                            for control in ("u","v"):
                                page.locator("#"+control).focus();page.keyboard.press("Home")
                                for _ in range(xy+4):page.keyboard.press("ArrowRight")
                            coincident=page.locator('#marks text[data-point="'+str(xy)+','+str(xy)+'"]')
                            expect(coincident).to_have_count(1)
                            expect(coincident).to_have_text("A / B / M" if n==31 else "A / B")
                            if n==30:expect(page.locator("#lab-result")).to_contain_text("d²=0")
                            if n==32:expect(page.locator("#lab-result")).to_contain_text("puntos coincidentes")
                        page.locator("#tutor-a").click();expect(page.locator("#stage")).to_contain_text("tutor")
                        a=page.evaluate("async()=>await(await fetch('/api/f"+str(n)+"/active')).json()")
                        if n==33:
                            expect(page.locator("#line-builder")).to_be_visible()
                            for field,val in (("x1","1"),("y1","2"),("x2","1"),("y2","2")):
                                page.locator("#build-"+field).fill(val)
                            expect(page.locator("#build-status")).to_contain_text("Puntos coincidentes")
                            page.locator("#build-use").click()
                            expect(page.locator("#solution")).to_have_value("")
                            page.locator("#build-x2").fill("3")
                            page.locator("#build-y2").fill("5")
                            page.locator("#build-use").click()
                            expect(page.locator("#solution")).to_have_value("3,-2,-1")
                            expect(page.locator("[data-constructed-line]")).to_have_count(1)
                            # Submit the student's incorrect line to the exact server oracle.
                            page.locator("#step").fill("2,4")
                            page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Revisa tu respuesta.")
                            page.locator("#next").click()
                            page.locator("#tutor-a").click()
                            expect(page.locator("#build-x1")).to_have_value("")
                            a=page.evaluate("async()=>await(await fetch('/api/f33/active')).json()")
                            for field,val in (("x1","1"),("y1","2"),("x2","3"),("y2","6")):
                                page.locator("#build-"+field).fill(val)
                            page.locator("#build-use").click()
                            expect(page.locator("#solution")).to_have_value("4,-2,0")
                            page.locator("#step").fill("2,4")
                            page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Correcto.")
                            page.locator("#next").click()
                            expect(page.locator("#tutor-a")).to_be_visible()
                            continue
                        p,q,k=values(a)
                        if n==29:
                            expect(page.locator("#learner-graph")).to_be_visible()
                            page.locator("#learner-graph-x").fill("-2")
                            page.locator("#learner-graph-y").fill("3")
                            expect(page.locator('[data-learner-mark="point"]')).to_have_count(1)
                            page.locator("#learner-graph-apply").click()
                            expect(page.locator("#step")).to_have_value("-2,3")
                            self.assertEqual(p,"-2,3")
                        else:
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            page.locator("#step").fill(p)
                        page.locator("#solution").fill(q)
                        page.get_by_label(a["choices"][k],exact=True).check();page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        page.locator("#next").click();expect(page.locator("#tutor-a")).to_be_visible()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
