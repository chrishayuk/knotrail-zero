"""Optional offline Chromium smoke test."""

import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"),
        headless=True,
        args=["--disable-gpu"],
    )
    for w, h in [(1440, 900), (390, 844)]:
        page = browser.new_page(viewport={"width": w, "height": h}, offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(Path(__file__).with_name("Forks.html").resolve().as_uri())
        for i in range(7):
            assert (
                page.locator("#decision")
                .inner_text()
                .startswith("D2" if i in (0, 5, 6) else "A4")
            )
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.keyboard.press("ArrowRight")
        assert page.locator("#experiment").is_visible()
        for i in range(10):
            page.keyboard.press("ArrowRight")
        assert page.locator("#effect").inner_text() == "+21.17 points"
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.keyboard.press("r")
        assert page.locator("#case").is_visible() and not errors
        page.close()
        print(w, h, "passed")
    browser.close()
