from base import *
cards=[get('witness'+str(i)) for i in (3289,4871)]
out=here/'Challenge.html'
page=(here/'Challenge.in').read_text().replace('CARDS',json.dumps(cards,separators=(',',':')))
if out.exists():assert out.read_text()==page
else:out.write_text(page)
if '--browser' in sys.argv:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        for w,h in [(390,844),(1440,900)]:
            t=browser.new_page(viewport={'width':w,'height':h},offline=True)
            t.goto(out.as_uri())
            for j,card in enumerate(cards):
                t.select_option('#pick',index=j)
                counts=t.evaluate("""()=>{
                    function walk(moves){
                        reset();for(let j of moves)el('columns').children[j].click()
                        if(el('msg').textContent.includes('Zero wins'))return 1
                        const actions=[...el('columns').children].flatMap((x,j)=>x.disabled?[]:[j])
                        return actions.reduce((s,m)=>s+walk([...moves,m]),0)
                    }
                    return walk([])
                }""")
                assert counts==len(card['live'][2])
                t.select_option('#cuts','old')
                t.evaluate('()=>{while(!el("next").disabled)el("next").click()}')
                assert ('Draw' if j==0 else 'loses') in t.inner_text('#msg')
                assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
                t.select_option('#cuts','0')
                assert t.evaluate('old')==(j==0)
                print(w,j,counts)
            t.close()
        browser.close()
