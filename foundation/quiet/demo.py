from check import *

template = (home.parent / "disagree/challenge.in").read_text()
body = (home / "quiet.in").read_text()
cards = []
for i in [23041, 60646, 19071]:
    x = next(x for x in load("response") if x["i"] == i)
    h, k = x["h"], x["k"]
    plays, leaves = replay(load(f"compiled{h}"), k, x["mirror"], x["p"])
    cards.append(
        dict(
            p=x["p"],
            title=f"Board {i:,}",
            plays=plays,
            bad=int(x["q"][-2]) + 1,
            edge=load(f"graph{h}")["edges"][k],
        )
    )
html = template.split("<main>")[0].replace(
    "Can you stop the fork?", "Seven replies. One trap."
) + body.replace("ARCHIVE", json.dumps(cards, separators=(",", ":"))).replace(
    "DRAW_BOARD",
    template[
        template.index("function paint") : template.index("function reset")
    ].replace("failure?data.refute:data.active", "card.plays"),
)
out = home / "Quiet.html"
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
                if i != 1:
                    tab.click("#switch")
                    assert f"column {card['bad']}" in tab.inner_text("#message")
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
                assert n == [67, 67, 36][i], n
                print(w, i, n)
                tab.click("#other")
            tab.close()
        chrome.close()
