"""Exercise the generated teacher review via a plain static HTTP server."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

def main():
    base = os.environ["MM110_PAGES_TEST_URL"].rstrip("/") + "/"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 375, "height": 812})
        errors, external, failed = [], [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda r: external.append(r.url) if not r.url.startswith(base) else None)
        page.on("response", lambda r: failed.append(r.url) if r.status >= 400 else None)
        page.goto(base)
        expect(page.get_by_role("heading", name="Academia Play · UNI · MM-110")).to_be_visible()
        assert page.locator("main section").count() == 10
        assert page.locator("a[href^='puentes.html#']").count() == 67
        page.locator("a[href='puentes.html#F01']").click()
        expect(page.locator("#selector")).to_be_visible()
        expect(page.locator("#family")).to_have_value("F01")
        assert page.locator("#family option").count() >= 67
        page.locator("#start").click()
        expect(page.locator("#phase")).to_contain_text("Predicción")
        page.locator("#answer").fill("21")
        page.locator("#submit").click()
        expect(page.locator("#phase")).to_contain_text("Construcción")
        for i,v in enumerate(["5","15","21"]):page.locator(f"#cell-{i}").fill(v)
        page.locator("#submit").click()
        expect(page.locator("#row-status-0")).to_contain_text("Revisar")
        page.locator("#cell-0").fill("6")
        page.locator("#submit").click()
        expect(page.locator("#phase")).to_contain_text("Justificación")
        page.get_by_label("El factor exterior multiplica cada sumando.").check()
        page.locator("#submit").click()
        expect(page.locator("#phase")).to_contain_text("Contraste")
        page.locator("#submit").click()
        expect(page.locator("#phase")).to_contain_text("Retiro")
        assert page.locator("#cell-0").count() == 0
        page.locator("#answer").fill("20")
        page.locator("#submit").click()
        expect(page.locator("#feedback")).to_contain_text("Caso nuevo aceptado")
        page.locator("#route").click()
        expect(page.get_by_role("heading", name="Academia Play · UNI · MM-110")).to_be_visible()
        page.locator("a[href='puentes.html#F67']").click()
        expect(page.locator("#family")).to_have_value("F67")
        page.locator("#start").click()
        expect(page.locator("#phase")).to_contain_text("Predicción")
        page.locator("#teacher-reset").click()
        expect(page.locator("#selector")).to_be_visible()
        # Inspect a graphic without completing the learner sequence.
        page.locator("#family").select_option("F39")
        page.locator("#teacher-preview").click()
        expect(page.locator("#fields .diagram svg")).to_be_visible()
        page.locator("#text-only").check()
        expect(page.locator("#fields .diagram")).to_be_hidden()
        page.locator("#text-only").uncheck()
        expect(page.locator("#fields .diagram svg")).to_be_visible()
        page.goto(base+"vista-visual.html")
        expect(page.get_by_role("heading",name="Vista previa visual · UNI MM-110")).to_be_visible()
        links=page.locator("main section a").evaluate_all("(els)=>els.map(a=>a.href)")
        assert len(links)==39 and len(set(links))==39
        for url in links:
            page.goto(url)
            expect(page.locator("#lab")).to_be_visible()
            expect(page.locator("#manipulation")).to_be_visible()
            expect(page.locator("#visual-review-open")).to_be_visible()
            assert page.locator("#lab svg").count()>0, url
            expect(page.locator("#controls")).to_be_hidden()
            expect(page.locator("#question")).to_be_hidden()
        page.goto(base+"m7-f44.html")
        sliders=page.locator("#controls-demo input[type=range]")
        assert sliders.count()>0
        before=page.locator("#lab svg").first.inner_html()
        sliders.first.evaluate("(e)=>{e.value=e.value===e.max?e.min:e.max;e.dispatchEvent(new Event('input',{bubbles:true}))}")
        assert page.locator("#lab svg").first.inner_html()!=before
        assert not errors and not external and not failed, (errors,external,failed)
        browser.close()
    print("MM110_PAGES_BROWSER_OK: 10 modules, 67 family links, formative cycle, correction, withdrawal, reset, no external requests")

if __name__ == "__main__":
    main()
