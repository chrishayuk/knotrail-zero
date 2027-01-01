"""Smoke-test the offline file, static module demo and local research replays."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


http = ThreadingHTTPServer(
    ("127.0.0.1", 0), partial(Handler, directory=str(here / "v1"))
)
threading.Thread(target=http.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{http.server_port}/"
with sync_playwright() as pw:
    for name in ["chromium", "webkit"]:
        args = {}
        if name == "chromium":
            args = {"args": ["--disable-gpu", "--renderer-process-limit=1"]}
            if Path("/Applications/Google Chrome.app").exists():
                args["channel"] = "chrome"
        b = getattr(pw, name).launch(**args)
        page = b.new_page()
        page.set_default_timeout(6000)
        errors = []

        def error(e):
            errors.append(str(e))
            print("Page error", page.url, e, flush=True)

        page.on("pageerror", error)
        page.on(
            "console",
            lambda m: print(m.text[:180], flush=True) if m.type == "error" else None,
        )
        for width, url in [(1280, base), (375, (here / "standalone.html").as_uri())]:
            page.set_viewport_size({"width": width, "height": 900})
            page.goto(url)
            page.wait_for_selector("#next:enabled")
            page.click("#next")
            page.wait_for_selector("#next:enabled")
            assert page.inner_text("#status") == "White to move"
            page.click("#back")
            assert page.inner_text("#status") == "Black to move"
            page.select_option("#player", "champion")
            page.check("#drop")
            page.wait_for_selector("#next:enabled")
            page.click("#check")
            page.wait_for_function(
                'document.querySelector("#result").textContent.includes("checks passed")'
            )
            page.click("#try")
            for choice, m in [
                (False, "A7 · Winning"),
                (True, "B5 · Losing"),
                (False, "A7 · Winning"),
            ]:
                page.set_checked("#mute", choice)
                page.wait_for_function(
                    'm=>document.getElementById("outcome").textContent===m', arg=m
                )
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            print(name, width, page.inner_text("#result"), flush=True)
            for h in sorted((here / "v1/exhibits").glob("*.html")):
                page.goto(base + "exhibits/" + h.name)
                page.evaluate(
                    """()=>{for(const el of document.querySelectorAll("button"))if(el.isConnected&&!el.disabled&&!el.hidden)el.click()}"""
                )
                excess = page.evaluate(
                    "document.documentElement.scrollWidth-innerWidth"
                )
                assert not excess, (name, width, h.name, excess)
            assert not errors, errors
        b.close()
http.shutdown()
