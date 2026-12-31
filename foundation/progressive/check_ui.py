"""Rehearse the offline threshold explorer in installed Chrome."""

from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as app:
    browser = app.chromium.launch(channel="chrome")
    for w, h in [(1440, 900), (390, 844)]:
        page = browser.new_page(viewport={"width": w, "height": h}, offline=True)
        errors = []
        page.on("pageerror", lambda err: errors.append(err))
        page.goto(Path(__file__).with_name("Boundary.html").resolve().as_uri())
        assert page.locator(".bar").count() == 17
        assert page.locator("#test").is_hidden()
        page.keyboard.press("ArrowRight")
        assert "17" in page.locator("#trial").inner_text()
        page.keyboard.press("Enter")
        assert "Zero chose" in page.locator("#readout").inner_text()
        page.select_option("#test", "edax")
        assert (
            "not tested" in page.locator("#readout").inner_text()
            or "Your choice scored" in page.locator("#readout").inner_text()
        )
        page.locator("#reset").click()
        for i in range(6):
            page.select_option("#history", index=i)
            page.locator(".bar").last.click()
            page.locator("#show").click()
            assert page.locator("#test").is_visible()
            assert page.evaluate("document.body.scrollWidth <= innerWidth")
            assert not errors
        print(w, "passed")
        page.close()
    browser.close()
