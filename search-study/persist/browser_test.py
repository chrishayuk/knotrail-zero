from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as api:
    browser = api.chromium.launch(
        channel="chrome" if Path("/Applications/Google Chrome.app").exists() else None,
        args=[
            "--disable-gpu",
            "--single-process",
            "--no-zygote",
            "--renderer-process-limit=1",
        ],
    )
    for w, h in [(1160, 920), (375, 812)]:
        page = browser.new_page(viewport={"width": w, "height": h})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(Path("search-study/persist/trace.html").resolve().as_uri())
        assert page.locator("#board button").count() == 400
        assert page.locator("#hits").inner_text() == "261"
        assert page.locator(".path").count() == 23
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        page.screenshot(path=f"work/persist/{w}.png", full_page=True)
        page.locator("#back").click()
        assert page.locator("#hits").inner_text() == "260"
        page.locator("#audit").check()
        assert page.locator("button.audit").count() == 34
        page.locator("button.audit").first.click()
        assert "flips" in page.locator("#proof").inner_text()
        page.locator("#end").click()
        page.locator("#play").click()
        assert page.locator("#play").inner_text() == "Pause"
        page.locator("#play").click()
        assert not errors, errors
        print(w, "passed")
        page.close()
    browser.close()
