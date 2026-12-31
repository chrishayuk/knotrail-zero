from pathlib import Path
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for w, h in ((1440, 900), (390, 844)):
        page = browser.new_page(viewport=dict(width=w, height=h), offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(Path(__file__).with_name("Observe.html").resolve().as_uri())
        for k, verb in enumerate(["Switch", "Keep", "Switch"]):
            assert page.locator("#board div").count() == 64
            assert page.locator(".hit").count() == int(k != 1)
            assert page.inner_text("#gate").startswith(verb)
            assert not page.inner_text("#record")
            page.keyboard.press("x")
            assert page.inner_text("#gate").startswith("Keep")
            page.click("#toggle")
            assert page.inner_text("#gate").startswith(verb)
            page.click("#show")
            assert ["+0.25", "-0.25", "-0.375"][k] in page.inner_text("#record")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.keyboard.press("ArrowRight")
        page.keyboard.press("r")
        assert "CASE 1" in page.inner_text("#count") and not errors
        page.close()
        print("passed", w, h)
    browser.close()
