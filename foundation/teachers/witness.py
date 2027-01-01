from paths import *

cases = []
examples = []
for i, ((p, y, b, a, t, d, v), rows) in enumerate(
    zip(timeline(), zip(*get("routes")), strict=True)
):
    if b == 1 and y[a] != b == y[d]:
        if all(y[x] != b == y[z] and y[m] != b for x, z, g, m in rows):
            cases.append(i)
        if i in (401, 578):
            examples.append(dict(i=i, p=p, y=y, old=a, teacher=d, rows=rows))
assert len(cases) == 23 and 401 in cases
assert examples[0]["y"] == [-1, -1, -1, -1, 1, -1, -1]
assert all(row == [3, 4, 3, 3] for row in examples[0]["rows"])
assert all(row == [5, 4, 5, 5] for row in examples[1]["rows"])
dest = home / "Runner.html"
html = (home / "runner.in").read_text().replace("WITNESSES", json.dumps(examples))
if dest.exists():
    assert dest.read_text() == html
else:
    dest.write_text(html)
if "browser" in sys.argv:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for w, h in [(390, 844), (1440, 900)]:
            tab = browser.new_page(viewport={"width": w, "height": h}, offline=True)
            tab.goto(dest.resolve().as_uri())
            for i, c in [(0, 4), (1, 6)]:
                tab.locator("#example button").nth(i).click()
                tab.locator("#move button").nth(1).click()
                assert (
                    tab.locator("#answer").inner_text().startswith("Column " + str(c))
                )
                assert tab.locator(".placed").count() == 1
                tab.locator("#move button").nth(3).click()
                assert (
                    tab.locator("#answer")
                    .inner_text()
                    .startswith("Column " + str(5 + i))
                )
                assert tab.evaluate("document.body.scrollWidth<=innerWidth")
            tab.close()
            print(w, h, "passed")
        browser.close()
