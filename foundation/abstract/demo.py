from archive import *

template = (here.parent / "disagree/challenge.in").read_text()
body = (here / "show.in").read_text()
from cases import execute

cards = read("cards")
p = read("roots")[117]
x = read("cut117")
plays, c = execute(p, x["on"][0][1])
assert sum(c.values()) == 13 and not read("newCeiling")["117"][3]
assert x["on"] == x["back"] and read("joint117")[1][-1] == [[6, None]]
cards.append(
    dict(i=117, p=p, title="Fresh board 117", old=7, move=4, n=13, plays=plays, h=1)
)
for j, card in enumerate(cards[1:]):
    alt = (x if j == 2 else read("cuts"))["experiments"][0]["off"][j % 2][1]
    card["other"] = execute(card["p"], alt)[0]

html = template.split("<main>")[0].replace(
    "Can you stop the fork?", "One strategy, new columns"
) + body.replace("ARCHIVE", json.dumps(cards, separators=(",", ":"))).replace(
    "DRAW_BOARD",
    template[
        template.index("function paint") : template.index("function reset")
    ].replace("failure?data.refute:data.active", "policy()"),
)
out = here / "Abstract.html"
if "--record" in sys.argv:
    out.write_text(html)
else:
    assert out.read_text() == html
if "--browser" in sys.argv:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        chrome = pw.chromium.launch(channel="chrome")
        for w, h in [(390, 844), (1440, 900)]:
            tab = chrome.new_page(viewport={"width": w, "height": h}, offline=True)
            tab.goto(out.as_uri())
            for i, card in enumerate(cards):
                if i:
                    tab.click("#switch")
                tab.click("#switch")
                assert f"column {card['old']}" in tab.inner_text("#message")
                tab.click("#switch")
                assert tab.evaluate("document.body.scrollWidth<=innerWidth")
                n = tab.evaluate(
                    """() => {
                   function walk(moves) {
                     reset();$('#start').click();
                     for (const n of moves) $('#reply').children[n].click()
                     if($('#message').innerText.includes('wins')) return 1
                     const legal=[...$('#reply').children].map((b,i)=>b.disabled?-1:i).filter(i=>i>=0)
                     return legal.reduce((t,v)=>t+walk([...moves,v]),0)
                   }
                   return walk([])
                }"""
                )
                assert n == [48, 13, 13, 13][i], n
                print(w, i, n)
                if i:
                    tab.click("#switch")
                    assert "46" in tab.inner_text("#message")
                    tab.click("#start")
                    tab.locator("#reply button").nth(4 if i == 3 else 6).click()
                    tab.locator("#reply button").nth(0).click()
                    assert "wins" in tab.inner_text("#message")
                tab.click("#other")
            tab.close()
        chrome.close()
