"""Check the loopback workbench against the native Mentor palette; no model is used."""
import argparse
from pathlib import Path
import sys
import threading
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import mentor_tk_theme as theme
import mentor


def rgb(value):
    return "rgb(%d, %d, %d)" % tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def check(browser, origin, output):
    page = browser.new_page(locale="zh-CN", viewport={"width": 1440, "height": 1080})
    def local(route):
        if urlsplit(route.request.url).netloc == urlsplit(origin).netloc and route.request.method == "GET":
            return route.continue_()
        route.abort()

    page.route("**/*", local)
    page.goto(origin)
    page.wait_for_function("document.querySelector('#status span').textContent !== '正在读取'")
    def css(selector, prop):
        return page.locator(selector).first.evaluate("(el, p) => getComputedStyle(el)[p]", prop)

    assert css("body", "backgroundColor") == rgb(theme.CANVAS)
    assert css(".panel", "backgroundColor") == rgb(theme.PANEL)
    assert css("#plan-text", "backgroundColor") == rgb(theme.FIELD)
    assert css("#plan-build", "backgroundColor") == rgb(theme.ACCENT)
    assert css("#plan-build", "color") == rgb(theme.INK)
    assert css("#plan-restore", "color") == rgb(theme.DISABLED)
    page.keyboard.press("Tab")
    assert page.locator(".skip").evaluate("el => el === document.activeElement")
    assert css(".skip", "outlineColor") == rgb(theme.FOCUS)
    page.keyboard.press("Enter")
    for width in (1440, 1024, 768, 390, 320):
        page.set_viewport_size({"width": width, "height": 1080 if width > 768 else 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        form = page.locator(".plan-input").bounding_box()
        records = page.locator(".plan-records").bounding_box()
        if width >= 1000:
            assert records["x"] >= form["x"] + form["width"] - 1, width
        else:
            assert records["y"] >= form["y"] + form["height"] - 1, width
        if output and width in (1440, 390):
            output.mkdir(exist_ok=True, parents=True)
            page.evaluate("window.scrollTo(0, 0)")
            page.screenshot(path=output / f"workbench-{width}.png")
    page.emulate_media(forced_colors="active")
    assert css('#entry-challenge', 'borderBottomWidth') == "3px"
    print(f"Chromium {browser.version}: palette, keyboard focus, active state and five viewport layouts OK")
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    with mentor.ThreadingHTTPServer((mentor.HOST, 0), mentor.MentorHandler) as server:
        server.practices, server.practice_assets = mentor.load_practices(mentor.WEB / "practice")
        server.model_config = ("", "", "")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                with pw.chromium.launch(executable_path=args.browser) as browser:
                    check(browser, f"http://{mentor.HOST}:{server.server_port}", args.screenshots)
        finally:
            server.shutdown()
            thread.join()
