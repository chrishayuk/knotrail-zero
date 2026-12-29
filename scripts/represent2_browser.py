from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    page = b.new_page(viewport={"width": 1120, "height": 930})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(Path("results/represent2/inspect.html").resolve().as_uri())
    assert not errors, errors
    assert page.locator("#board circle").count() == 42
    assert page.locator("#curve circle").count() == 10
    assert page.locator("#models tr").count() == 9
    page.screenshot(path="work/represent2/desktop.png", full_page=True)
    for j in range(4):
        page.select_option("#choice", index=j)
        assert page.locator("#board circle").count() == 42
        a = page.inner_text("#result")
        page.click("#off")
        assert page.inner_text("#result") != a
        assert page.locator("#rs0").get_attribute("class") == "rule active"
        page.click("#on")
        assert page.inner_text("#result") == a
    page.select_option("#choice", index=0)
    assert page.locator("#traceSteps button").count() == 6
    for i in range(6):
        page.locator("#traceSteps button").nth(i).click()
        assert page.inner_text("#decision").lower() == f"decision {i + 1} / 6"
    for w in [1280, 900, 782, 600, 412, 375, 320]:
        page.set_viewport_size({"width": w, "height": 950})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), w
        if w == 375:
            page.screenshot(path="work/represent2/mobile.png", full_page=True)
    assert not errors, errors
    print(
        "Inspector passed 7 widths, 4 counterfactuals, 6 decisions, 10 curve points and 9 player costs"
    )
    b.close()
