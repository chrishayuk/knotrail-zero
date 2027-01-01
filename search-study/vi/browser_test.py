"""Offline Chromium replay, navigation, responsive layouts and terminal defence."""

from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as api:
    browser = api.chromium.launch(
        channel="chrome" if Path("/Applications/Google Chrome.app").exists() else None,
        args=["--disable-gpu", "--renderer-process-limit=1"],
    )
    for w, h in [(1440, 900), (390, 844), (1920, 1080)]:
        page = browser.new_page(viewport=dict(width=w, height=h), offline=True)
        errors = []
        page.on("pageerror", lambda x: errors.append(str(x)))
        page.goto(Path("search-study/vi/branch.html").resolve().as_uri())
        assert page.locator(".cell").count() == 64
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        for i, (a, b) in enumerate([("F2", "B2"), ("B2", "D3"), ("A7", "H8")]):
            page.keyboard.press(str(i + 1))
            for _ in range(2):
                page.keyboard.press("ArrowRight")
            assert page.locator("#answer").text_content().startswith(a)
            page.screenshot(path=f"work/vi/case-{i}-{w}.png", full_page=True)
            page.keyboard.press("Space")
            assert page.locator("#answer").text_content().startswith(b)
            for branch in ["keep", "cut"]:
                page.locator("#" + branch).click()
                page.locator("summary").first.click()
                assert page.locator("#terms tr").count() > 1
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                page.locator("summary").first.click()
                line = page.evaluate(
                    'data.boards[$("game").selectedIndex].arms[branch][cycle].tree.line'
                )
                for m in line:
                    page.locator("#moves button").filter(
                        has_text=page.evaluate("m=>nameOf(m)", m)
                    ).first.click()
                assert "Game over" in page.locator("#caption").text_content()
                assert page.locator("#moves").text_content() == (
                    "Black wins" if (branch == "keep") != (i == 1) else "White wins"
                )
                page.locator("#back").click()
                page.locator("#root").click()
                assert page.locator("#back").is_disabled()
        page.keyboard.press("r")
        assert page.locator("#game").evaluate("e=>e.selectedIndex") == 0
        page.goto(Path("search-study/vi/pair.html").resolve().as_uri())
        assert page.locator(".tile").count() == 64
        for j, expected in enumerate(["A8", "A8", "H1", "A8", "H1"]):
            if j:
                page.keyboard.press("ArrowRight")
            assert page.locator("#play").text_content() == expected
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            if j == 2:
                assert "0.187366" in page.locator("#ranks").text_content()
                assert page.locator(".tint").count() == 2
                page.screenshot(path=f"work/vi/pair-{w}.png", full_page=True)
        page.keyboard.press("h")
        page.keyboard.press("r")
        assert page.locator("#prev").is_disabled()
        assert not errors, errors
        print("passed", w, h, flush=True)
        page.close()
    browser.close()
