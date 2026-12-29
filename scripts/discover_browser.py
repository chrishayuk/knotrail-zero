"""Offline inspector smoke test with a local browser."""

from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1050, "height": 840})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(Path("results/discover/inspect.html").resolve().as_uri())
    assert page.locator("circle").count() == 42
    page.screenshot(path="work/discover/inspect.png", full_page=True)
    data = Path("results/discover/witness.txt").read_text().splitlines()
    for row in data[4:11]:
        _, x, _, r = row.split()
        page.locator("#defences button").nth(int(x)).click()
        assert f"Zero played {int(r) + 1} and won" in page.inner_text("#result")
        assert page.locator("line").count() == 1
    assert "7 of 7" in page.inner_text("#result")
    page.click("#old")
    for j, m in enumerate(data[1].split()[1]):
        page.locator("#defences button").nth(j).click()
        assert f"played {int(m) + 1}." in page.inner_text("#result")
    page.click("#same")
    page.locator("#defences button").click()
    assert "blocks both" in page.inner_text("#result")
    page.click("#new")
    for w in [320, 390, 780, 812, 1024, 1440]:
        page.set_viewport_size({"width": w, "height": 880})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    browser.close()
    print("All seven defences, six counterexample steps and six widths passed")
