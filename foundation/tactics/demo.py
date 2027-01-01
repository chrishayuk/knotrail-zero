from report import *

template = (home.parent / "disagree/challenge.in").read_text()
body = (home / "proof.in").read_text()
cards = []
for x in reversed(bank("edits")[1:]):
    (y,) = [r for r in bank("repairs") if r["i"] == x["i"] and r["k"] == "compose"]
    cards.append(
        dict(
            p=x["p"],
            title=f"Board {x['i']:,}",
            edge=x["rule"][2],
            plays=y["play"]["plays"],
            old=x["off"][0] + 1,
            plan=" → ".join(str(int(m) + 1) for m in str(x["on"][0]) + x["on"][1]),
        )
    )
cards.append(
    dict(p=data()[401][0] + "3", title="Position 401", plays=old("401")["proof"])
)
html = template.split("<main>")[0].replace(
    "Can you stop the fork?", "Two arguments, one win"
) + body.replace("ARCHIVE", json.dumps(cards, separators=(",", ":"))).replace(
    "DRAW_BOARD",
    template[
        template.index("function paint") : template.index("function reset")
    ].replace("failure?data.refute:data.active", "card.plays"),
)
out = home / "Proof.html"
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
                if i < 2:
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
                assert n == [19, 19, 434][i], n
                print(w, i, n)
                tab.click("#other")
            tab.close()
        chrome.close()
