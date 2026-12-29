"""Run the local handoff through both witness branches and the geometry control."""

import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from functools import partial
from playwright.sync_api import sync_playwright, expect


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


with ThreadingHTTPServer(
    ("127.0.0.1", 0), partial(Handler, directory="work/ii/site")
) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        page = browser.new_page(viewport={"width": 1250, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{server.server_port}/discovery.html")
        expect(page.locator("#result")).to_contain_text("Zero chose 5")
        expect(page.locator("#finding")).to_contain_text("3 of 3")
        assert page.locator("#game option").count() == 8
        page.select_option("#game", "7x4-k7-gravity")
        expect(page.locator("#finding")).to_contain_text("0 of 3")
        page.click("#cells")
        expect(page.locator("#count")).to_contain_text("1 playable cell")
        page.click("#apart")
        expect(page.locator("#count")).to_contain_text("2 playable cells")
        for column in [4, 1, 3]:
            page.get_by_label(f"Defend column {column}").click()
        expect(page.locator("#result")).to_contain_text("You won")
        page.click("#after")
        for c in range(1, 8):
            page.get_by_label(f"Defend column {c}").click()
        expect(page.locator("#result")).to_contain_text("7 of 7")
        page.select_option("#game", "7x6-k4-gravity")
        for width in (1250, 390):
            page.set_viewport_size({"width": width, "height": 860})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.screenshot(path=f"work/ii/demo-{width}.png", full_page=True)
        assert not errors, errors
        browser.close()
    server.shutdown()
