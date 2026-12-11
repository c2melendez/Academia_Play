"""Keyboard recovery for malformed input in the M1 guided route."""
import tempfile
import threading
import unittest
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from test_m1_browser import Server, Store


class FormatRetryBrowser(unittest.TestCase):
    def test_guided_degree_and_polynomial_format(self):
        with tempfile.TemporaryDirectory() as tmp, Server(
            ("127.0.0.1", 0), Store(Path(tmp) / "m1.sqlite")
        ) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch()
                    page = browser.new_page(viewport={"width": 390, "height": 844})
                    page.goto("http://127.0.0.1:" + str(server.server_port))
                    page.locator("#practice-mode").select_option("guided")
                    expect(page.locator("#guided-status")).to_contain_text("Etapa A")
                    page.locator("#activity").select_option("m1-f02-a-1")
                    field = page.locator("#ans0")
                    field.fill("17")
                    page.locator('input[name="reason"]').first.check()
                    field.press("Enter")
                    expect(page.locator("#result")).to_contain_text("entre 0 y 16")
                    expect(field).to_be_focused()
                    expect(field).to_have_value("17")
                    expect(field).to_have_attribute("aria-describedby", "result")
                    expect(page.locator("#guided-status")).to_contain_text("0 de 5")
                    field.fill("3")
                    expect(field).not_to_have_attribute("aria-invalid", "true")
                    expect(page.locator("#result")).to_be_hidden()

                    page.locator('button[data-family="F03"]').click()
                    expect(page.locator("#review-title")).to_contain_text("F03")
                    page.locator("#activity").select_option("m1-f03-a-1")
                    field.fill("1/0")
                    page.locator('input[name="reason"]').first.check()
                    field.press("Enter")
                    expect(page.locator("#result")).to_contain_text("denominador distinto de cero")
                    expect(field).to_be_focused()
                    expect(field).to_have_value("1/0")
                    expect(page.locator("#guided-status")).to_contain_text("0 de 5")
                    field.fill("5x^2")
                    field.press("Enter")
                    expect(page.locator("#guided-status")).to_contain_text("Etapa B")
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)
