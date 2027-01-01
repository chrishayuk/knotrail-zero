"""Optional offline browser check. Python Playwright and local Chromium."""

import os

from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for w, h in [(1440, 900), (390, 844)]:
        page = browser.new_page(viewport={"width": w, "height": h}, offline=True)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(Path(__file__).with_name("Mind.html").resolve().as_uri())
        for j, flags in enumerate([[0, 1, 1, 0], [0, 1, 1, 0], [1, 0, 1, 0]]):
            page.select_option("#pick", str(j))
            for i, win in enumerate(flags):
                page.click("#reset")
                page.click(["#a", "#b"][i // 2])
                page.click(["#stay", "#switch"][i % 2])
                for _ in range(4):
                    page.keyboard.press("ArrowRight")
                assert (
                    "Guaranteed win." if win else "Guarantee refuted."
                ) in page.inner_text("#explain")
                assert page.locator(".cell").count() == 64
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                page.keyboard.press("ArrowLeft")
                assert page.locator(".hit").count() == 1
        assert not errors, errors
        page.close()
        print(w, "all 12 outcomes verified")
    browser.close()
