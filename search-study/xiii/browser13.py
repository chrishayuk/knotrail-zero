"""Optional offline smoke test. No browser downloads."""

import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"), args=["--disable-gpu"]
    )
    for width, height in [(1440, 900), (390, 844)]:
        page = browser.new_page(
            viewport={"width": width, "height": height}, offline=True
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(Path(__file__).with_name("Judgement.html").resolve().as_uri())
        assert page.inner_text("#count") == "126 / 2048"
        assert page.inner_text("#saved").startswith("570 / 581")
        for panel in ["o0", "o1", "c0", "c1", "c2"]:
            page.select_option("#panel", panel)
            for j in [0, 2, 3, 1]:
                page.locator("#modes button").nth(j).click()
                assert page.locator(".cell").count() == (
                    42 if panel.startswith("c") else 64
                )
                assert (
                    page.locator(".pick").count() == page.locator(".alt").count() == 1
                )
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                for tab in page.locator("#filter button").all():
                    if tab.is_enabled():
                        tab.click()
                        page.click("#next")
                        page.click("#prev")
        page.keyboard.press("r")
        assert not errors and page.inner_text("#kept").startswith("40 / 285")
        print(width, height, "offline OK", flush=True)
        page.close()
    browser.close()
