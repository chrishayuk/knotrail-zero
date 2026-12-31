import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for width, height in [(1440, 900), (390, 844)]:
        p = b.new_page(viewport=dict(width=width, height=height), offline=True)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(Path(__file__).with_name("Ancestry.html").resolve().as_uri())
        assert "Deeper only 16" in p.inner_text("#detail")
        p.select_option("#arm", "ancestral")
        assert "Deeper only 0" in p.inner_text("#detail")
        p.select_option("#arm", "cross")
        assert p.locator("#detail button").count() == 2
        p.locator("#detail button").first.click()
        assert "Label producer" in p.inner_text("#detail")
        for m in ["direct", "ancestral", "cross", "prospective", "reused"]:
            p.select_option("#arm", m)
            for d in ["1", "2", "4", "8"]:
                p.select_option("#depth", d)
                assert p.locator("#path button").count() == int(d)
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p.click("#reset")
        p.keyboard.press("ArrowRight")
        assert "Gate 2" in p.inner_text("#detail")
        assert not errors
        print("verified", width, height)
        p.close()
    b.close()
