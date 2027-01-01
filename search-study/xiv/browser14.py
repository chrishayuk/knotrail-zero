"""Optional Chromium replay test. No network access."""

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
        page.goto(Path(__file__).with_name("Unseen.html").resolve().as_uri())
        assert page.locator(".choice").count() == 2
        assert "Zero XIII" not in page.inner_text("#note")
        page.keyboard.press("a")
        assert "Zero XIII" in page.inner_text("#note")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.keyboard.press("ArrowRight")
        assert "Zero XIII" not in page.inner_text("#note")
        page.click("#b")
        assert page.inner_text("#number").startswith("2 /")
        page.keyboard.press("r")
        assert page.inner_text("#number").startswith("1 /") and not errors
        page.click("summary")
        assert page.inner_text("#total").startswith("-26 ")
        page.select_option("#divide", label="XIII")
        assert page.inner_text("#total").startswith("+63 ")
        page.select_option("#study", label="B")
        assert page.inner_text("#total").startswith("+41 ")
        page.select_option("#pick", label="XIII")
        assert page.inner_text("#total").startswith("+73.5 ") and not errors
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print(width, "passed")
        page.close()
    browser.close()
