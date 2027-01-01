from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    for name in ["chromium"]:
        browser = getattr(pw, name).launch(channel="chrome")
        for width, height in [(1440, 900), (390, 844)]:
            page = browser.new_page(
                viewport=dict(width=width, height=height), offline=True
            )
            page.on("pageerror", lambda e: print("ERROR", e))
            page.goto(Path("foundation/depth/Board152.html").resolve().as_uri())
            assert page.locator("#board button").count() == 64
            assert page.evaluate("document.body.scrollWidth<=innerWidth")
            assert "H3" not in page.locator("article").inner_text()
            for _ in range(3):
                page.keyboard.press("ArrowRight")
            assert "H3" in page.locator("#title").inner_text()
            assert "+4" in page.locator("#info").inner_text()
            page.keyboard.press("ArrowRight")
            assert page.locator("#board button:enabled").count() > 0
            page.locator("#board button:enabled").first.click()
            page.keyboard.press("ArrowLeft")
            for i in range(16):
                if page.locator("#next").is_disabled():
                    break
                page.keyboard.press("ArrowRight")
            assert (
                page.locator("#next").is_disabled()
                and "+4" in page.locator("#info").inner_text()
            )
            page.locator("#policy").select_option("6")
            assert "C8" in page.locator("#title").inner_text()
            page.locator("#reset").click()
            assert page.locator("#back").is_disabled()
            print(name, width, "ok", flush=True)
        browser.close()
