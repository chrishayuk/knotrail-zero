"""Test the three archived paths with the browser offline."""

import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for w, h in [(1440, 900), (390, 844)]:
        page = browser.new_page(viewport=dict(width=w, height=h), offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(Path(__file__).with_name("Twice.html").resolve().as_uri())
        assert page.locator("i").count() == 64
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert "G4" in page.locator("#move").inner_text()
        page.keyboard.press("1")
        assert "E6" in page.locator("#move").inner_text()
        page.click("#fork")
        assert "G4" in page.locator("#move").inner_text()
        board = page.locator("#grid").get_attribute("aria-label")
        page.keyboard.press("2")
        assert "B6" in page.locator("#move").inner_text() and board == page.locator(
            "#grid"
        ).get_attribute("aria-label")
        page.click("#end")
        for j, score in enumerate(["19 · White 45", "37 · White 27", "26 · White 38"]):
            page.keyboard.press(str(j))
            assert score in page.locator("#count").inner_text()
        page.click("#reset")
        page.keyboard.press("ArrowRight")
        assert "Ply 28" in page.locator("#move").inner_text() and not errors
        page.close()
        print(w, h, "passed")
    browser.close()
