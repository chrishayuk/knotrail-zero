from pathlib import Path

d = Path(__file__).parent
text = (
    (d / "inspector.in")
    .read_text()
    .replace("DATA_HERE", (d / "results/trace.json").read_text())
)
dest = d / "Tree.html"
if dest.exists():
    assert text == dest.read_text()
else:
    dest.write_text(text)
if __name__ == "__main__" and "browser" in __import__("sys").argv:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for width, height in [(1440, 900), (390, 844)]:
            page = browser.new_page(
                viewport=dict(width=width, height=height), offline=True
            )
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(dest.resolve().as_uri())
            for state, expected in [
                ("restore", "4"),
                ("withdraw", "5"),
                ("restore", "4"),
            ]:
                page.click("#" + state)
                assert page.inner_text("#decision").endswith(expected)
                for j in range(7):
                    page.locator("#cols button").nth(j).click()
                    assert page.inner_text("#path").endswith(str(j + 1))
                    assert page.locator(".ghost").count() == 1
            assert page.evaluate("document.body.scrollWidth<=innerWidth") and not errors
            print(width, "passed")
            page.close()
        browser.close()
