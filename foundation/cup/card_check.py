"""Optional local Chromium smoke test. No production routes or site assets."""

from pathlib import Path
from playwright.sync_api import sync_playwright

page_file = Path(__file__).with_name("Scorecard.html").resolve()
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    errors = []
    try:
        for width, height in [(1440, 900), (375, 812)]:
            page = browser.new_page(
                viewport=dict(width=width, height=height), offline=True
            )
            page.on("pageerror", lambda e: errors.append(e))
            page.goto(page_file.as_uri())
            checked = 0
            for game, expected in [("c", "43.75%"), ("o", "83.79%")]:
                page.locator("#" + game).click()
                assert expected in page.locator("#cards").inner_text()
                for key in page.locator("option").all_text_contents():
                    page.select_option("#event", key)
                    assert key in page.locator("#label").inner_text()
                    assert not page.evaluate(
                        "document.body.scrollWidth > innerWidth"
                    ), (width, key)
                    checked += page.locator("article").count()
                page.locator("summary").click()
                assert "optimal" in page.locator("#exact").inner_text()
                page.locator("summary").click()
            assert checked == 68, checked
            assert not errors, errors
            page.close()
            print(width, height, checked, "rows")
    finally:
        browser.close()
