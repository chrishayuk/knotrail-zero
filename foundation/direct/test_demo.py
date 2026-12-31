from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    for width, height in [(1440, 900), (390, 844)]:
        t = browser.new_page(viewport=dict(width=width, height=height), offline=True)
        errors = []
        t.on("pageerror", lambda e: errors.append(str(e)))
        t.goto(Path("foundation/direct/TwoPaths.html").resolve().as_uri())
        assert t.evaluate("document.body.scrollWidth<=innerWidth")
        for n in [60, 37]:
            t.click(f"#b{n}")
            for b in ["original", "learnt"]:
                t.click("#" + b)
                t.evaluate("()=>{for(let i=0;i<42;i++)el('next').click()}")
                assert t.evaluate("path===sel().line")
                t.keyboard.press("r")
                assert t.evaluate("path===''")
            t.click("#test")
            assert t.evaluate(
                """()=>{for(let p in sel().moves){
    path=p+sel().moves[p];paint()
    for(let i=0;i<7;i++){
      if(!el('drop').children[i].disabled){
       let old=path;reply(i)
       if(path.includes('undefined'))return false
       el('prev').click();if(path!==old)return false
      }
    }
   }return true}"""
            )
            t.click("#reset")
        assert not errors, errors
        print(width, "offline controls and legal replies passed")
        t.close()
    browser.close()
