import json,os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_set_test_support import fill_set
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m4_f28 import answer

class ContextBrowser(unittest.TestCase):
    def test_contextual_tutor(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m4-f28")
                    expect(page.locator("#tutor-a")).to_be_visible()
                    expect(page.locator("#start")).to_be_hidden()
                    page.locator("#tutor-a").click()
                    expect(page.locator("#context-demo")).to_be_visible()
                    expect(page.locator("#model-result")).to_contain_text("0, 1, 2, 3")
                    page.locator("#model-limit").select_option("lt")
                    expect(page.locator("#model-result")).to_contain_text("0, 1, 2.")
                    expect(page.locator("#feasible-build")).to_be_visible()
                    for case,unit,kind,conn,lo,hi,domain,result in (
                        ("0","min","real","AND","x>5/2","x<=9/2","[0,6]","(5/2,9/2]"),
                        ("1","cycles","integer","AND","x>10/4","x<=9/2","[0,6]","3:4"),
                        ("2","cycles","integer","AND","x>2","x<3","[0,7]","vacío"),
                        ("3","s","real","OR","x<5/2","x>=8","[0,10]","[8,10] union [0,5/2)"),
                        ("4","cycles","integer","OR","x<=13/3","x>19/2","[1,12]","10:12;1:4")):
                        page.locator("#feasible-case").select_option(case)
                        page.locator("#feasible-unit").select_option("L")
                        page.locator("#feasible-kind").select_option(kind)
                        page.locator("#feasible-connective").select_option(conn)
                        page.locator("#feasible-low").fill(lo)
                        page.locator("#feasible-high").fill(hi)
                        page.locator("#feasible-model-check").click()
                        expect(page.locator("#feasible-model-status")).to_contain_text("Revisa")
                        expect(page.locator("#feasible-domain-panel")).to_be_hidden()
                        page.locator("#feasible-unit").select_option(unit)
                        page.locator("#feasible-kind").select_option("integer" if kind=="real" else "real")
                        page.locator("#feasible-model-check").click()
                        expect(page.locator("#feasible-model-status")).to_contain_text("Revisa")
                        page.locator("#feasible-kind").select_option(kind)
                        page.locator("#feasible-connective").select_option("OR" if conn=="AND" else "AND")
                        page.locator("#feasible-model-check").click()
                        expect(page.locator("#feasible-model-status")).to_contain_text("Revisa")
                        page.locator("#feasible-connective").select_option(conn)
                        page.locator("#feasible-low").fill("x>999")
                        page.locator("#feasible-model-check").click()
                        expect(page.locator("#feasible-model-status")).to_contain_text("Revisa")
                        page.locator("#feasible-low").fill(lo)
                        page.locator("#feasible-model-check").click()
                        expect(page.locator("#feasible-domain-panel")).to_be_visible()
                        page.locator("#feasible-domain").fill("[0,999]")
                        page.locator("#feasible-domain-check").click()
                        expect(page.locator("#feasible-result-panel")).to_be_hidden()
                        page.locator("#feasible-domain").fill(domain)
                        page.locator("#feasible-domain-check").click()
                        expect(page.locator("#feasible-result-panel")).to_be_visible()
                        page.locator("#feasible-result").fill("999")
                        page.locator("#feasible-result-check").click()
                        expect(page.locator("#feasible-status")).to_contain_text("Revisa")
                        if case=="4":
                            for wrong in ("1:12","1:5;10:12","1:4;9:12","0:4;10:12"):
                                page.locator("#feasible-result").fill(wrong)
                                page.locator("#feasible-result-check").click()
                                expect(page.locator("#feasible-status")).to_contain_text("Revisa")
                        page.locator("#feasible-result").fill(result)
                        page.locator("#feasible-result-check").click()
                        expect(page.locator("#feasible-status")).to_have_text("Correcto.")
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                        page.locator("#feasible-low").fill("")
                        expect(page.locator("#feasible-result-panel")).to_be_hidden()
                        if case=="3":
                            print("MM110_F28_FEASIBLE_DEPTH 4 models, 24 negative checks, no credit",flush=True)
                    expect(page.locator("#progress")).to_have_attribute("value","0")
                    print("MM110_F28_INTEGER_UNION 1 model, 10 negative checks, no credit",flush=True)
                    page.goto(url+"/m4-f27")
                    expect(page).to_have_url(url+"/m4-f28")
                    a=page.evaluate("async()=>await(await fetch('/api/f28/active')).json()")
                    self.assertNotIn("model",a)
                    proof,q,k=answer(a);m=json.loads(proof)
                    for ident in ("constraint1","constraint2"):
                        field=page.locator("#"+ident)
                        keys=page.locator("#"+ident+" + .relation-keys")
                        expect(keys).to_be_visible()
                        field.fill("x")
                        keys.get_by_role("button",name="≥",exact=True).click()
                        expect(field).to_have_value("x>=")
                        expect(field).to_be_focused()
                        field.fill("")
                    page.locator("#constraint1").fill(m["constraints"][0])
                    if len(m["constraints"])>1:
                        page.locator("#constraint2").fill(m["constraints"][1])
                    page.locator("#context-connective").select_option(m["connective"])
                    fill_set(page,"context-domain",m["domain"])
                    page.locator("#context-kind").select_option(m["kind"])
                    page.locator("#context-unit").fill(m["unit"])
                    fill_set(page,"solution",q)
                    page.locator("input[name=reason]").nth(k).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_be_focused()
                    print("MM110_FOCUS_RETURN "+"F28",flush=True)
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F28_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    self.assertEqual([],r["violations"])
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
