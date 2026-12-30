"""All cases offline in Chromium at phone and desktop widths."""

from pathlib import Path
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"), args=["--disable-gpu"]
    )
    for w, h in ((1440, 900), (390, 844)):
        page = browser.new_page(viewport={"width": w, "height": h}, offline=True)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(Path(__file__).with_name("Interference.html").resolve().as_uri())
        assert page.locator("#bars b").all_inner_texts() == ["5", "66", "80", "7"]
        for _ in range(3):
            page.keyboard.press("ArrowRight")
        assert page.locator("#rows tr").count() == 2
        page.keyboard.press("r")
        page.locator("#slots button").first.click()
        assert "254 /" in page.locator("#mask").inner_text()
        page.select_option("#mode", index=1)
        assert page.locator("#bars b").all_inner_texts() == ["5", "52", "71", "5"]
        assert page.evaluate(
            """()=>{for(let i=0;i<120;i++){
            $('case').value=i;go(3);
            if(document.documentElement.scrollWidth>innerWidth || !$('chart').querySelector('circle') || $('rows').innerText.includes('NaN'))return false;
        }return true}"""
        )
        assert "F7" in page.locator("#turn").inner_text()
        page.click("#switch")
        assert "E6" in page.locator("#turn").inner_text()
        page.select_option("#example", label="Root 6805 · loss")
        assert "a win" in page.locator("#result").inner_text()
        page.click("#switch")
        assert "a loss" in page.locator("#result").inner_text()
        page.click("#others")
        assert "60.79%" in page.locator("#doses").inner_text()
        page.click("#locate")
        assert page.locator("#case").input_value() == "117"
        assert not errors
        page.close()
        print("offline verified", w, h)
    browser.close()
