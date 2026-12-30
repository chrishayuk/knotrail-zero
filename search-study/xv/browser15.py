"""Local Chromium verification of the offline inspector."""

import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"), args=["--disable-gpu"]
    )
    for width, height in [(1440, 900), (390, 844)]:
        page = b.new_page(viewport={"width": width, "height": height}, offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(Path(__file__).with_name("Calibration.html").resolve().as_uri())
        assert page.inner_text("#result") == "-32"
        page.click("#after")
        assert page.inner_text("#result") == "+32"
        page.select_option("#stream", "1")
        assert page.inner_text("#result") == "+40"
        page.click("#before")
        assert page.inner_text("#result") == "-43"
        page.click("summary")
        for family in ("add", "restore", "othello"):
            page.select_option("#family", family)
            page.click("#after")
            for name in ("gain", "success", "safe", "xiii", "equal", "offset"):
                page.select_option("#rule", name)
                assert sum(map(int, page.locator(".line b").all_inner_texts())) == (
                    160 if family == "othello" else 192
                )
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.keyboard.press("r")
        page.locator("#dose").focus()
        page.keyboard.press("ArrowLeft")
        assert page.inner_text("#n") == "16" and not errors
        page.close()
        print(width, "offline OK")
    b.close()
