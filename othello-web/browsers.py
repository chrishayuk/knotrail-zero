"""Use loopback static assets only. Run after parity.py."""

import json
import threading
import sys
from functools import partial
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
v = here / "v1"


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(v)))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}"
rows = json.loads((here / "local/parity.json").read_text())
results = {}
with sync_playwright() as pw:
    for browser in sys.argv[1:] or ["chromium", "firefox", "webkit"]:
        flags = {}
        if browser == "chromium":
            flags = dict(args=["--disable-gpu", "--renderer-process-limit=1"])
            if Path("/Applications/Google Chrome.app").exists():
                flags["channel"] = "chrome"
        engine = getattr(pw, browser).launch(timeout=16000, **flags)
        page = engine.new_page()
        print(browser, "launched", flush=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url + "/exhibits/heatmap.html")
        print(browser, "opened", flush=True)
        page.evaluate("""async ()=>{const {createEngine,players}=await import('/othello.js')
    const v=await import('/verify.js');window.verify=v.verify;window.players=players
    const start=performance.now();window.zero=await createEngine()
    window.startTime=performance.now()-start
    v.edges(window.zero)}""")
        count = 0
        for n in range(0, len(rows), 128):
            count += page.evaluate("t=>verify(window.zero,t)", rows[n : n + 128])
        assert count == 33792 and not errors, errors
        latency = page.evaluate(
            """samples=>{
    const middle=samples.filter(t=>t.pos.ply>=15&&t.pos.ply<=40)
    const result={}
    const clock=performance.now.bind(performance)
    for(const {id,search} of players){
      const times=[]
      const reps=search?1:8
      for(let b=0;b<11;b++){
        let s=clock()
        for(let i=0;i<reps*64;i++)window.zero.analyze(middle[(i+b*29)%middle.length].pos,{player:id,simulations:100,seed:i})
        times.push(1000*(clock()-s)/(reps*64))
      }
      result[id]=Number(times.sort((a,b)=>a-b)[5].toFixed(2))
    }
    return {moduleLoadMs:window.startTime,medianBatchUs:result}
  }""",
            rows[:256],
        )
        results[browser] = dict(version=engine.version, decisions=count, **latency)
        print(browser, results[browser], flush=True)
        (here / "local" / (browser + ".json")).write_text(
            json.dumps(results[browser], indent=2) + "\n"
        )
        engine.close()
server.shutdown()
(here / "local/browsers.json").write_text(json.dumps(results, indent=2) + "\n")
