"""Optional offline replay smoke check."""

import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"),
        headless=True,
        args=["--disable-gpu"],
    )
    for w, h in [(1440, 900), (390, 844)]:
        p = browser.new_page(viewport={"width": w, "height": h}, offline=True)
        errors = []
        p.on("pageerror", lambda x: errors.append(str(x)))
        p.goto(Path(__file__).with_name("Judgement.html").resolve().as_uri())
        assert not p.locator("#detail").is_visible()
        p.keyboard.press("ArrowRight")
        assert (
            p.locator("#map .added").count() == 7
            and p.locator("#map .lost").count() == 7
            and p.locator("#map .held").count() == 182
        )
        p.keyboard.press("ArrowRight")
        for i in range(14):
            p.select_option("#case", str(i))
            p.locator("#next").focus()
            for j in range(14):
                if "board" in p.locator("#next").inner_text():
                    break
                p.keyboard.press("ArrowRight")
            labels = p.locator(".note").all_inner_texts()
            assert (
                len(labels) == 2
                and ("Win" in labels[0]) == (i < 7)
                and ("Win" in labels[1]) == (i >= 7)
            )
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p.keyboard.press("r")
        assert p.locator("#counts").is_visible() and not errors
        print(w, h, "passed")
        p.close()
    browser.close()
