"""Optional browser check: install playwright and Google Chrome locally."""
import sys
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app


def check(page, url, directory):
    # Exercise the print button without opening an OS dialog in automation.
    page.add_init_script("window.print = () => document.documentElement.dataset.printed = 'yes'")
    page.goto(url)
    for width in [1280, 390]:
        page.set_viewport_size({"width": width, "height": 850})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("#brief :invalid").count() == 1
    page.locator("#appearance").click()
    expect(page.locator("html")).to_have_class("dark")
    page.locator("#appearance").click()
    page.get_by_label("Presentation topic").fill("Garden proposal")
    page.get_by_role("button", name="Generate presentation").click()
    frame = page.frame_locator("#frame")
    for theme, css in [("Corporate Blue","blue"), ("Modern Editorial","editorial"),
                       ("Swiss Modern","swiss"), ("Minimal Professional","minimal")]:
        page.locator("#editor select").first.select_option(theme)
        expect(frame.locator("main")).to_have_class(css)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    frame.get_by_role("button", name="Full screen").click()
    assert page.evaluate("Boolean(document.fullscreenElement)")
    page.evaluate("document.exitFullscreen()")
    frame.locator("section:visible").press("ArrowRight")
    expect(frame.locator("#progress")).to_have_text("2 / 5")
    expect(page.get_by_label("Slide title", exact=True)).to_have_value("Choose the site")
    page.locator("#navigation").get_by_text("Previous").click()
    page.get_by_role("button", name="Add slide").click()
    expect(page.get_by_label("Slide title", exact=True)).to_have_value("New slide")
    page.get_by_role("button", name="Delete slide").click()
    page.locator("#navigation").get_by_text("Previous").click()
    page.get_by_label("Main content").fill("Ideas with <b>literal markup</b>")
    page.get_by_label("Speaker notes").fill("Private rehearsal note")
    page.get_by_label("Bullets ·", exact=False).fill("First idea\nSecond idea")
    page.get_by_label("Slide title", exact=True).fill("Student garden")
    page.get_by_role("button", name="Duplicate", exact=True).click()
    page.get_by_role("button", name="Move later").click()
    page.get_by_role("button", name="Save to library").click()
    expect(page.get_by_role("status")).to_have_text("Saved in this browser.")
    page.reload()
    page.get_by_role("button", name="Open", exact=True).click()
    expect(page.get_by_label("Slide title", exact=True)).to_have_value("Student garden")
    for extension in ["JSON", "HTML"]:
        with page.expect_download() as item:
            page.get_by_role("button", name="Download " + extension).click()
        item.value.save_as(directory / ("deck." + extension.lower()))
    exported = json.loads((directory / "deck.json").read_text())
    assert exported["slides"][0] == exported["slides"][2]
    assert exported["slides"][0]["notes"] == "Private rehearsal note"
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b"{}"})
    expect(page.get_by_role("status")).to_contain_text("Invalid presentation")
    page.locator("#file").set_input_files(directory / "deck.json")
    expect(page.get_by_role("status")).to_contain_text("Imported")
    page.once("dialog", lambda d: d.accept("Renamed deck"))
    page.get_by_role("button", name="Rename").click()
    expect(page.locator("#history strong")).to_have_text("Renamed deck")
    page.once("dialog", lambda d: d.accept())
    page.locator("#history").get_by_text("Delete").click()
    expect(page.locator("#history strong")).to_have_count(0)
    page.get_by_role("button", name="Print / PDF").click()
    expect(frame.locator("html")).to_have_attribute("data-printed", "yes")
    page.goto((directory / "deck.html").as_uri())
    page.context.set_offline(True)
    page.reload()
    expect(page.locator("section:visible p")).to_have_text("Ideas with <b>literal markup</b>")
    expect(page.locator("#progress")).to_have_text("1 / 6")
    page.keyboard.press("ArrowRight")
    expect(page.locator("#progress")).to_have_text("2 / 6")
    page.emulate_media(media="print")
    assert page.locator("section:visible").count() == 6
    expect(page.locator("nav")).to_be_hidden()
    pdf = page.pdf(prefer_css_page_size=True, print_background=True)
    assert len(re.findall(rb"/Type /Page\b", pdf)) == 6


if __name__ == "__main__":
    server = make_server("127.0.0.1", 0, app)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as api, TemporaryDirectory() as directory:
            browser = api.chromium.launch(channel="chrome")
            check(browser.new_page(), f"http://127.0.0.1:{server.server_port}", Path(directory))
            browser.close()
        print("Browser smoke check passed.")
    finally:
        server.shutdown()
