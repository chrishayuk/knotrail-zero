"""Exercise the self-contained demonstration without contacting the network."""

from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as api:
    browser = api.chromium.launch(
        channel="chrome" if Path("/Applications/Google Chrome.app").exists() else None,
        args=[
            "--disable-gpu",
            "--single-process",
            "--no-zygote",
            "--renderer-process-limit=1",
        ],
    )
    for w, h in [(1160, 920), (375, 812)]:
        page = browser.new_page(viewport={"width": w, "height": h}, offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(Path("search-study/consume/node305.html").resolve().as_uri())
        assert page.locator("#board div").count() == 64
        assert page.locator("#case option").count() == 16
        page.screenshot(path=f"work/consume/{w}.png", full_page=True)
        for i in range(16):
            page.select_option("#case", str(i))
            assert page.evaluate(
                "document.documentElement.scrollWidth<=window.innerWidth"
            )
            first = page.locator("#board").inner_html()
            assert page.locator(".target").inner_text() == "✓"
            page.locator("#steps button").nth(4).click()
            assert not page.locator(".target").inner_text()
            page.locator("#steps button").nth(5).click()
            assert page.locator(".target").inner_text() == "✓"
            page.click("#replace")
            assert not page.locator(".target").inner_text()
            if i < 10:
                page.locator("#line button").last.click()
                assert "changed colour" in page.locator("#outcome").inner_text()
            else:
                assert not page.locator("#line button").count()
            page.click("#undo")
            assert first == page.locator("#board").inner_html()
        page.goto(Path("search-study/consume/decision.html").resolve().as_uri())
        page.screenshot(path=f"work/consume/consumer-{w}.png", full_page=True)
        for index, pair in enumerate([["A7", "C3"], ["H2", "D1"]]):
            page.locator("#cases button").nth(index).click()
            for mode in (0, 1, 2):
                page.locator("#versions button").nth(mode).click()
                assert page.evaluate(
                    "document.documentElement.scrollWidth<=window.innerWidth"
                )
                assert page.locator("#result").inner_text().startswith(pair[mode == 1])
                assert page.locator("#board div").count() == 64
                for _ in range(16):
                    if page.locator("#next").inner_text() in (
                        "Zero wins",
                        "You win",
                        "Draw",
                    ):
                        break
                    page.locator("#playback button").first.click()
                assert page.locator("#next").inner_text() in (
                    "Zero wins",
                    "You win",
                    "Draw",
                )
                if (mode == 1) == bool(index):
                    assert page.locator("#next").inner_text() == "Zero wins"
                page.get_by_role("button", name="Reset").click()
        assert not errors, errors
        page.goto(Path("search-study/consume/inference.html").resolve().as_uri())
        assert page.locator("#case option").count() == 12
        assert page.locator("#count").inner_text() == "40 / 40"
        assert page.locator("#board div").count() == 1024
        page.screenshot(path=f"work/consume/scale-{w}.png", full_page=True)
        for i in range(12):
            page.select_option("#case", str(i))
            assert page.evaluate(
                "document.documentElement.scrollWidth<=window.innerWidth"
            )
            end = page.locator("#total").inner_text()
            page.click("#first")
            assert page.locator("#total").inner_text() == "0"
            page.click("#next")
            assert page.locator("#board .here").count() == 1
            page.check("#truth")
            page.click("#last")
            assert page.locator("#total").inner_text() == end
            assert page.locator("#board .wrong").count() == 0
            page.uncheck("#truth")
        assert not errors, errors
        page.goto(Path("search-study/consume/interaction.html").resolve().as_uri())
        assert page.locator("#case option").count() == 5
        assert page.locator("#term").inner_text() == "28,488"
        page.screenshot(path=f"work/consume/three-{w}.png", full_page=True)
        page.locator("#moves button").nth(1).click()
        assert page.locator("#term").inner_text() == "0"
        for i in range(5):
            page.select_option("#case", str(i))
            assert page.locator("#scores .sum td").last.inner_text() != "0"
            assert page.locator("#board div").count() == 64
            assert page.evaluate(
                "document.documentElement.scrollWidth<=window.innerWidth"
            )
            for q in range(8):
                page.locator("#scores button").nth(q).click()
                assert page.locator("#scores tr").nth(q).get_attribute("class") == "on"
                assert page.locator("#moves button.selected").count() == 3
        assert not errors, errors
        print(w, "passed", flush=True)
        page.close()
    browser.close()
