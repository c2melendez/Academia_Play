"""Real Chromium F08 pilot: recovery, exact exclusions, accessibility."""
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_m2_f08 import Store,INDEX
from mm110_m2_f08_http import Server

class BrowserF08(unittest.TestCase):
    def test_route(self):
        with tempfile.TemporaryDirectory() as tmp, Server(("127.0.0.1",0),Store(Path(tmp)/"f08.sqlite")) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url)
                    page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("Fundamento")
                    active=page.evaluate("async()=>await(await fetch('/api/f08/active')).json()")
                    self.assertNotIn("expected",active)
                    page.reload()
                    expect(page.locator("#answer")).to_be_visible()
                    self.assertEqual(active,page.evaluate("async()=>await(await fetch('/api/f08/active')).json()"))
                    for n,(answer,item) in enumerate([("7","m2-f08-a"),("5","m2-f08-b"),("3; -1/2","m2-f08-c1-1"),("9","m2-f08-c2-1"),("4","m2-f08-t-1")],1):
                        current=page.evaluate("async()=>await(await fetch('/api/f08/active')).json()")
                        self.assertEqual(current["id"],item)
                        page.locator("#excluded").fill(answer)
                        page.get_by_label(INDEX[item]["choices"][0],exact=True).check()
                        page.locator("#answer button").click()
                        expect(page.locator("#feedback")).to_be_focused()
                        print("MM110_FOCUS_RETURN F08",flush=True)
                        expect(page.locator("#status")).to_contain_text(str(n)+" de 5")
                        if n==2:
                            expect(page.locator("#worked")).to_be_visible()
                        if n<5:
                            page.locator("#next").click()
                            expect(page.locator("#answer")).to_be_visible()
                    expect(page.locator("#status")).to_contain_text("dominio local estimado: alcanzado",ignore_case=True)
                    expect(page.locator("#next")).to_be_hidden()
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F08_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    self.assertEqual([],r["violations"])
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)
