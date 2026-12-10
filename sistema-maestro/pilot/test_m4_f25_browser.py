import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_set_test_support import fill_set
from mm110_svg_contrast import assert_sign_table_contrast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m4_f25 import answer

class SignBrowser(unittest.TestCase):
    def test_sign_table_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    errors=[]
                    page.on("pageerror",lambda error:errors.append(str(error)))
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m4-f25")
                    expect(page.locator("#tutor-b")).to_be_visible()
                    expect(page.locator("#start")).to_be_hidden()
                    page.locator("#tutor-b").click()
                    expect(page.locator("#poly-demo")).to_be_visible()
                    expect(page.locator("#prod-middle")).to_have_text("−")
                    assert_sign_table_contrast(self,page,"#poly-demo table",17)
                    page.locator("#multiplicity").focus()
                    page.locator("#multiplicity").press("ArrowDown")
                    expect(page.locator("#prod-middle")).to_have_text("+")
                    expect(page.locator("#sign-result")).to_contain_text("no cambia")
                    assert_sign_table_contrast(self,page,"#poly-demo table",17)
                    # Negative check: white-on-white must be rejected, then restore.
                    cell=page.locator("#poly-demo td").first
                    cell.evaluate("(e)=>e.style.color='white'")
                    with self.assertRaises(AssertionError):
                        assert_sign_table_contrast(self,page,"#poly-demo table",17)
                    cell.evaluate("(e)=>e.style.removeProperty('color')")
                    assert_sign_table_contrast(self,page,"#poly-demo table",17)

                    expect(page.locator("#sign-builder")).to_be_visible()
                    for case,signs,selected,solution in ((0,["−","0","−","0","+"],[1,3,4],"{-3} ∪ [2, ∞)"),(1,["+","0","−","0","−"],[0],"(−∞, -4)"),(2,["+","0","−","0","+"],[1,2,3],"[-5, 1]")):
                        page.locator("#sign-case").select_option(str(case))
                        expect(page.locator("#sign-assemble")).to_be_hidden()
                        for i,sign in enumerate(signs):
                            page.locator("#sign-pick-"+str(i)).select_option(sign)
                        page.locator("#sign-pick-0").select_option("0" if signs[0]!="0" else "+")
                        page.locator("#sign-verify").click()
                        expect(page.locator("#sign-check-msg")).to_contain_text("Revisa")
                        expect(page.locator("#sign-include-0")).to_be_disabled()
                        page.locator("#sign-pick-0").select_option(signs[0])
                        page.locator("#sign-verify").click()
                        expect(page.locator("#sign-check-msg")).to_contain_text("Correcto")
                        for i in selected:page.locator("#sign-include-"+str(i)).check()
                        page.locator("#sign-include-0").set_checked(0 not in selected)
                        page.locator("#sign-assemble").click()
                        expect(page.locator("#sign-set-msg")).to_contain_text("Revisa")
                        page.locator("#sign-include-0").set_checked(0 in selected)
                        page.locator("#sign-assemble").click()
                        expect(page.locator("#sign-set-msg")).to_contain_text(solution)
                        page.locator("#sign-pick-0").select_option("")
                        expect(page.locator("#sign-assemble")).to_be_hidden()
                    print("MM110_F25_DEPTH 3 exact sign sets 6 negative checks",flush=True)
                    page.goto(url+"/m4-f24")
                    expect(page).to_have_url(url+"/m4-f25")
                    a=page.evaluate("async()=>await(await fetch('/api/f25/active')).json()")
                    p,q,k=answer(a)
                    panel=page.locator("#natural-factors")
                    expect(panel).to_be_visible()
                    alt=panel.locator(".factor-alt")
                    alt.click()
                    expect(alt).to_have_attribute("aria-expanded","true")
                    expect(page.locator("#step-label")).to_be_visible()
                    expect(page.locator("#step")).to_be_focused()
                    alt.click()
                    expect(alt).to_have_attribute("aria-expanded","false")
                    expect(page.locator("#step-label")).to_be_hidden()
                    expect(panel.locator("fieldset input").first).to_be_focused()
                    groups=p.split("|")
                    for i,group in enumerate(groups):
                        fieldset=panel.locator("fieldset").nth(i)
                        values=group.split(";") if group else []
                        for j,value in enumerate(values):
                            if fieldset.locator("input").count()<=j:
                                fieldset.get_by_role("button",name="Añadir",exact=True).click()
                            fieldset.locator("input").nth(j).fill(value)
                    fill_set(page,"solution",q)
                    page.locator("input[name=reason]").nth(k).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_be_focused()
                    print("MM110_FOCUS_RETURN "+"F25",flush=True)
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F25_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    assert_sign_table_contrast(self,page,"#poly-demo table",17)
                    self.assertEqual([],r["violations"])
                    page.locator("#next").click()
                    expect(page.locator("#status")).to_be_focused()
                    expect(page.locator("#status")).to_contain_text("0 de 5")
                    self.assertEqual([],errors)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
