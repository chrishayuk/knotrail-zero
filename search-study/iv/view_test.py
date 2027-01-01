"""Exercise the local research replay using optional Playwright / Chromium."""

from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as api:
    browser = api.chromium.launch(
        channel="chrome" if Path("/Applications/Google Chrome.app").is_dir() else None,
        args=[
            "--disable-gpu",
            "--single-process",
            "--no-zygote",
            "--renderer-process-limit=1",
        ],
    )
    for name, w, h in [("desktop", 1160, 900), ("mobile", 375, 812)]:
        page = browser.new_page(viewport={"width": w, "height": h})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(Path("search-study/iv/heatmap.html").resolve().as_uri())
        assert page.locator("#map button").count() == 64
        assert page.locator("#map button:disabled").count() == 4
        page.screenshot(path=f"work/iv/{name}.png", full_page=True)
        page.locator("#ticks button").first.click()
        assert set(page.locator("#map button:enabled").all_text_contents()) == {"0"}
        page.locator("#next").click()
        page.locator("#map button").first.click()
        assert page.locator("#title").inner_text().startswith("A1")
        page.select_option("#path", "learned")
        assert page.locator("#source").input_value() == "test"
        for i in range(3):
            page.locator("#next").click()
        page.select_option("#source", "671101")
        assert page.locator("#path").input_value() == "default"
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        assert not errors, errors
        print(name, "passed")
        page.close()
    browser.close()
