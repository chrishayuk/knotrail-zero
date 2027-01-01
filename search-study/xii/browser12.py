import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"), args=["--disable-gpu"]
    )
    for width, height in [(1440, 900), (390, 844)]:
        page = browser.new_page(
            viewport={"width": width, "height": height}, offline=True
        )
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(Path(__file__).with_name("Authority.html").resolve().as_uri())

        def check(expected):
            assert page.locator(".active").all_inner_texts() == expected
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")

        check(["E6", "F2"])
        for value, moves in [
            (0, ["F7", "D2"]),
            (784, ["F7", "D2"]),
            (785, ["F7", "F2"]),
            (9644, ["F7", "F2"]),
            (9645, ["E6", "F2"]),
        ]:
            page.evaluate(f"set({value})")
            check(moves)
        page.click("#split")
        check(["E6", "D2"])
        page.keyboard.press("r")
        check(["E6", "F2"])
        assert page.locator("#tests tr").count() == 20 and not errors
        print(width, height, "offline verified")
        page.close()
    browser.close()
