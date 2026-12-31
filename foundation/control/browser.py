from pathlib import Path
from playwright.sync_api import sync_playwright
import os

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for w, h in [(1440, 900), (390, 844)]:
        p = browser.new_page(viewport=dict(width=w, height=h), offline=True)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(Path(__file__).with_name("Trust.html").resolve().as_uri())
        assert p.locator("#cells button").count() == 36
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert p.locator("#value").inner_text() == "+3.17 pp"
        p.click("#other")
        assert p.locator("#value").inner_text() == "-1.69 pp"
        p.keyboard.press("ArrowRight")
        assert p.locator("#value").inner_text() == "+3.91 pp"
        p.click("#other")
        p.click("#own")
        assert p.locator("#value").inner_text() == "+3.91 pp"
        assert "67.37%" in p.locator("#bars").inner_text()
        assert not errors
        print(w, h, "passed")
        p.close()
    browser.close()
