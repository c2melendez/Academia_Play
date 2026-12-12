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
                            expect(page.locator("#bisector-build")).to_be_visible()
                            for case,mx,my,kind,coeff,dist in (
                                    ("0","-1/2","1","line",("10","8","3"),("13","10","no")),
                                    ("1","-1","2","line",("1","0","-1"),("20","20","yes")),
                                    ("2","1","-1/2","line",("0","1","-1/2"),("13","8","no")),
                                    ("3","2","1","plane",None,("20","20","yes"))):
                                page.locator("#bisector-case").select_option(case)
                                page.locator("#bisector-mx").fill("99")
                                page.locator("#bisector-my").fill(my)
                                page.locator("#bisector-kind").select_option(kind)
                                page.locator("#bisector-mid-check").click()
                                expect(page.locator("#bisector-mid-status")).to_contain_text("Revisa")
                                expect(page.locator("#bisector-query")).to_be_hidden()
                                page.locator("#bisector-mx").fill(mx)
                                page.locator("#bisector-kind").select_option("plane" if kind=="line" else "line")
                                page.locator("#bisector-mid-check").click()
                                expect(page.locator("#bisector-mid-status")).to_contain_text("Revisa")
                                page.locator("#bisector-kind").select_option(kind)
                                page.locator("#bisector-mid-check").click()
                                expect(page.locator("#bisector-mid-status")).to_contain_text("Correcto")
                                if coeff:
                                    expect(page.locator("#bisector-line")).to_be_visible()
                                    a,b,c=coeff
                                    for field,value in (("a","0"),("b","0"),("c",c)):
                                        page.locator("#bisector-"+field).fill(value)
                                    page.locator("#bisector-line-check").click()
                                    expect(page.locator("#bisector-line-status")).to_contain_text("no ambos cero")
                                    page.locator("#bisector-a").fill(b)
                                    page.locator("#bisector-b").fill(str(-int(a)))
                                    page.locator("#bisector-line-check").click()
                                    expect(page.locator("#bisector-line-status")).to_contain_text("orientación")
                                    page.locator("#bisector-a").fill(a)
                                    page.locator("#bisector-b").fill(b)
                                    page.locator("#bisector-c").fill("999")
                                    page.locator("#bisector-line-check").click()
                                    expect(page.locator("#bisector-line-status")).to_contain_text("constante")
                                    page.locator("#bisector-c").fill(c)
                                    page.locator("#bisector-line-check").click()
                                    expect(page.locator("#bisector-line-status")).to_contain_text("Correcto")
                                else:
                                    expect(page.locator("#bisector-line")).to_be_hidden()
                                expect(page.locator("#bisector-query")).to_be_visible()
                                da,db,membership=dist
                                page.locator("#bisector-da").fill("999")
                                page.locator("#bisector-db").fill(db)
                                page.locator("#bisector-membership").select_option(membership)
                                page.locator("#bisector-query-check").click()
                                expect(page.locator("#bisector-result")).to_contain_text("Revisa")
                                page.locator("#bisector-da").fill(da)
                                page.locator("#bisector-query-check").click()
                                expect(page.locator("#bisector-result")).to_contain_text("Correcto")
                                page.locator("#bisector-mx").fill("")
                                expect(page.locator("#bisector-query")).to_be_hidden()
                            print("MM110_F34_BISECTOR_DEPTH 4 segment cases, exact construction and equidistance",flush=True)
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
                            expect(page.locator("#feedback")).to_be_focused()
                            page.keyboard.press("Tab")
                            expect(page.locator("#next")).to_be_focused()
                            page.keyboard.press("Enter")
                            expect(page.locator("#status")).to_be_focused()
                            print("MM110_FOCUS_RETURN F33",flush=True)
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
                        expect(page.locator("#feedback")).to_be_focused()
                        page.keyboard.press("Tab")
                        expect(page.locator("#next")).to_be_focused()
                        page.keyboard.press("Enter")
                        expect(page.locator("#status")).to_be_focused()
                        print("MM110_FOCUS_RETURN F"+str(n),flush=True);expect(page.locator("#tutor-a")).to_be_visible()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f32_contextual_transfer_mobile(self):
        from test_mm110_m5_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M5","mm110-local-course-access-r1"))
                    predecessor=server.course.m5_stores["F31"]
                    for _ in range(5):self.assertTrue(answer(predecessor,u,predecessor.start(u))["accepted"])
                    store=server.course.m5_stores["F32"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m5-f32");page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    expect(page.locator("#expression")).to_contain_text("10 minutos")
                    expect(page.locator("#lab")).to_be_hidden()
                    expect(page.locator("#learner-graph")).to_be_hidden()
                    a=page.evaluate("async()=>await(await fetch('/api/f32/active')).json()")
                    self.assertEqual("m5-f32-t-3",a["id"]);self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                    page.locator("#step").fill("-7,13");page.locator("#solution").fill("-13/7")
                    page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    expect(page.locator("#feedback")).to_be_focused()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    print("MM110_F32_CONTEXTUAL_TRANSFER",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_m5_contextual_transfer_block_mobile(self):
        from test_mm110_m5_route import answer
        expected={"F29":("m5-f29-t-3","sensor"),"F30":("m5-f30-t-3","dron"),"F31":("m5-f31-t-3","barra"),"F33":("m5-f33-t-4","postes"),"F34":("m5-f34-t-3","sube 4 km"),"F35":("m5-f35-t-3","depósito")}
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M5","mm110-local-course-access-r1"))
                    for n in range(29,36):
                        family="F"+str(n);store=server.course.m5_stores[family]
                        for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                        if family not in expected:
                            self.assertTrue(answer(store,u,store.start(u))["accepted"]);continue
                        page.goto(base+"/m5-f"+str(n));page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("route · T")
                        ident,word=expected[family]
                        expect(page.locator("#expression")).to_contain_text(word)
                        expect(page.locator("#lab")).to_be_hidden()
                        expect(page.locator("#learner-graph")).to_be_hidden()
                        expect(page.locator("#line-builder")).to_be_hidden()
                        a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",family.lower())
                        self.assertEqual(ident,a["id"]);self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                        p,z,k=values(a)
                        if family=="F29":
                            page.locator("#step").fill(p);page.locator("#solution").fill("si")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Revisa")
                            page.locator("#next").click();page.locator("#start").click()
                            a=page.evaluate("async()=>await(await fetch('/api/f29/active')).json()")
                            self.assertEqual("m5-f29-t-4",a["id"])
                            expect(page.locator("#expression")).to_contain_text("9,5 metros al sur")
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#line-builder")).to_be_hidden()
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                            p,z,k=values(a)
                            self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                        if family=="F33":
                            page.locator("#step").fill(p);page.locator("#solution").fill("3,8,37")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Revisa")
                            page.locator("#next").click();page.locator("#start").click()
                            a=page.evaluate("async()=>await(await fetch('/api/f33/active')).json()")
                            self.assertEqual("m5-f33-t-5",a["id"])
                            expect(page.locator("#expression")).to_contain_text("2y=−11")
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#line-builder")).to_be_hidden()
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                            p,z,k=values(a)
                            self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                        if family in ("F31","F33"):
                            prior = store.progress(u)
                            bad_step = "0,0" if family=="F31" else "0,1,1"
                            malformed = "1,@@@" if family=="F31" else "ninguno;@@@"
                            page.locator("#step").fill(bad_step)
                            page.locator("#solution").fill(malformed)
                            page.get_by_label(a["choices"][k],exact=True).check()
                            with page.expect_response("**/api/"+family.lower()+"/submit") as invalid:
                                page.get_by_role("button",name="Registrar respuesta").click()
                            self.assertEqual({"status":"INVALID_INPUT"},invalid.value.json())
                            self.assertEqual(prior,store.progress(u))
                            self.assertEqual(a["attempt_id"],store.start(u)["attempt_id"])
                            expect(page.locator("#lab")).to_be_hidden()
                        if family=="F34":
                            for ident,wrong in (("m5-f34-t-3","1,-1"),("m5-f34-t-1","0,1,5")):
                                self.assertEqual(ident,a["id"])
                                page.locator("#step").fill(p);page.locator("#solution").fill(wrong)
                                page.get_by_label(a["choices"][k],exact=True).check()
                                page.get_by_role("button",name="Registrar respuesta").click()
                                expect(page.locator("#feedback")).to_contain_text("Revisa")
                                page.locator("#next").click();page.locator("#start").click()
                                a=page.evaluate("async()=>await(await fetch('/api/f34/active')).json()")
                                p,z,k=values(a)
                            self.assertEqual("m5-f34-t-4",a["id"])
                            expect(page.locator("#expression")).to_contain_text("7x−5y=13")
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#line-builder")).to_be_hidden()
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                            self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                        page.locator("#step").fill(p);page.locator("#solution").fill(z)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        expect(page.locator("#feedback")).to_be_focused()
                        self.assertEqual("MASTERED",store.progress(u)["mastery"])
                        if family=="F29":print("MM110_F29_LOCATION_TRANSFER exact mobile recovery, no guided builder",flush=True)
                        elif family=="F33":print("MM110_F33_CUTS_TRANSFER exact mobile recovery, no guided builder",flush=True)
                        elif family=="F34":print("MM110_F34_RELATION_TRANSFER exact mobile recovery, no guided builder",flush=True)
                        else:print("MM110_M5_CONTEXTUAL_TRANSFER "+family,flush=True)
                        page.locator("#next").click()
                        expect(page.locator("#status")).to_be_focused()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
