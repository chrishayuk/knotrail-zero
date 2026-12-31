import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for w, h in ((1440, 900), (390, 844)):
        p = b.new_page(viewport=dict(width=w, height=h), offline=True)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(Path(__file__).with_name("Judgement.html").resolve().as_uri())
        assert p.locator("#board div").count() == 64
        for j in range(4):
            assert "reveal" in p.inner_text("#message")
            p.keyboard.press("b")
            assert "Rank" in p.inner_text("#message")
            p.keyboard.press("ArrowRight")
        for sample in ("report", "new_histories", "new_openings", "replica"):
            p.select_option("#sample", sample)
            if sample == "report":
                p.select_option("#rate", "50")
            for v in ("once", "full"):
                p.select_option("#suffix", v)
                for k in ("oracle", "random", "cross/rank"):
                    p.select_option("#method", k)
                    assert "first grants" in p.inner_text("#counts")
                    assert p.evaluate(
                        "document.documentElement.scrollWidth<=innerWidth"
                    )
        for history, counts in [
            ("None", "Black 32 · White 32"),
            ("6", "Black 13 · White 51"),
            ("23", "Black 34 · White 30"),
        ]:
            p.select_option("#history", history)
            p.click("#first")
            p.click("#step")
            assert "Ply 21" in p.inner_text("#live")
            p.click("#last")
            assert counts in p.inner_text("#live")
            assert p.locator("#replay div").count() == 64
        p.click("#reset")
        assert not errors
        print(w, h, "passed")
        p.close()
    b.close()
