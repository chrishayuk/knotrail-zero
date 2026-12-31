from audit8 import *

e = get("execution")[1]
r = get("tactical")["cases"][1]
w = get("401")
assert e["edge"] == 10025620 and e["withdrawn"][1]["plays"][r["line"]] == 2
z = dict(
    root=r["line"],
    active=e["observed"][1]["plays"],
    old=r["old"],
    refute=w["proof"],
    depth=[v[3:5] for v in w["depth"]],
)
out = home / "Challenge.html"
html = (
    (home / "challenge.in")
    .read_text()
    .replace("ARCHIVE", json.dumps(z, separators=(",", ":")))
)
if "--record" in sys.argv:
    out.write_text(html)
else:
    assert out.read_text() == html
if "--browser" in sys.argv:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for width, height in [(390, 844), (1440, 900)]:
            tab = browser.new_page(
                viewport={"width": width, "height": height}, offline=True
            )
            tab.goto(out.as_uri())
            for u in range(7):
                for v in range(7 if u == 5 else 1):
                    tab.click("#reset")
                    tab.click("#start")
                    tab.locator("#reply button").nth(u).click()
                    if u == 5:
                        tab.locator("#reply button").nth(v).click()
                    assert "wins" in tab.inner_text("#message")
            tab.click("#switch")
            assert "column 3" in tab.inner_text("#message")
            tab.click("#switch")
            tab.click("#other")
            tab.click("#start")
            while tab.locator("#reply button:enabled").count():
                tab.locator("#reply button:enabled").first.click()
            assert "wins" in tab.inner_text("#message")
            assert tab.evaluate("document.body.scrollWidth <= innerWidth")
            print(width, height, "passed")
            tab.close()
        browser.close()
