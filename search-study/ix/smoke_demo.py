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
        page.goto(Path(__file__).with_name("Experience.html").resolve().as_uri())
        for j in range(12):
            page.select_option("#hist", str(j))
            assert page.locator(".here").count() == 2
            page.locator("#next").focus()
            for i in range(10):
                page.keyboard.press("ArrowRight")
            assert (
                page.locator(".here").count() == 0
                and page.locator("#next").is_disabled()
            )
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.click("#tab")
        for i in range(10):
            page.keyboard.press("ArrowRight")
        assert (
            page.locator("#total").inner_text() == "2,023 guarantees · -25 since entry"
        )
        for m in [
            "challenge",
            "self",
            "novelty",
            "mix",
            "replay",
            "random",
            "uniform",
            "dispute",
            "learned",
        ]:
            page.select_option("#arm", m)
            assert page.locator("circle").count() == 11
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.click("#reset")
        assert (
            page.locator("#pair").is_visible()
            and page.locator(".here").count() == 2
            and not errors
        )
        print(w, h, "passed")
        page.close()
    browser.close()
