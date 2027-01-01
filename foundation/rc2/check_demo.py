from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    for w, h in [(1440, 900), (390, 844)]:
        tab = browser.new_page(viewport=dict(width=w, height=h), offline=True)
        errors = []
        tab.on("pageerror", lambda e: errors.append(str(e)))
        tab.goto(Path("foundation/rc2/OneMove.html").resolve().as_uri())
        assert tab.evaluate("document.body.scrollWidth<=innerWidth")
        for _ in range(4):
            tab.keyboard.press("ArrowRight")
        tab.locator("#old").click()
        for _ in range(15):
            tab.keyboard.press("ArrowRight")
        assert tab.locator("h1").inner_text() == "Red wins."
        tab.locator("#try").click()
        tab.keyboard.press("7")
        assert tab.evaluate("line") == "577"
        tab.keyboard.press("ArrowLeft")
        assert tab.evaluate("line") == "5"
        for _ in range(10):
            if tab.locator("h1").inner_text() == "Yellow wins.":
                break
            tab.locator("#board button:enabled").first.click()
        assert tab.locator("h1").inner_text() == "Yellow wins." and not errors
        tab.keyboard.press("r")
        assert tab.evaluate("line===''")
        print(w, "passed")
        tab.close()
    browser.close()
