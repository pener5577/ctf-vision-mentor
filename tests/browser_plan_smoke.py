"""Optional Chromium check of the shipped practice material, real UI and Markdown/JSON downloads.

Requires Python Playwright and Chromium; use --browser for a system executable.
--screenshot writes an optional image of the WP card, not the desktop or browser chrome.
"""

import argparse
import json
import sys
import threading
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import mentor


def check(browser, origin, screenshot):
    page = browser.new_page(viewport={"width": 1260, "height": 1050}, locale="zh-CN")
    denied, posts, errors = [], [], []
    netloc = urlsplit(origin).netloc

    def limit_requests(route):
        request = route.request
        target = urlsplit(request.url)
        if target.scheme != "http" or target.netloc != netloc or (
                request.method != "GET" and (request.method, target.path) != ("POST", "/api/plan")):
            denied.append((request.method, request.url))
            return route.abort()
        if request.method == "POST":
            posts.append(request.post_data_json["mode"])
        route.continue_()

    page.route("**/*", limit_requests)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(origin)
    examples = ROOT / "examples" / "guided-plans"
    page.locator("#plan-file").set_input_files(examples / "challenge.txt")
    expect(page.locator("#plan-text")).not_to_have_value("")
    assert not posts
    page.locator("#plan-build").click()
    expect(page.locator("#plan-result")).to_be_visible()
    page.locator("#entry-wp").click()
    expect(page.locator("#plan-text")).to_have_value("")
    source = examples / "reference.md"
    page.locator("#plan-file").set_input_files(source)
    expect(page.locator("#plan-text")).not_to_have_value("")
    assert posts == ["challenge"]
    page.locator("#plan-build").click()
    expect(page.locator("#plan-counter")).to_contain_text("1 / 2")
    expect(page.locator("#plan-note")).to_have_value("")
    page.locator("#plan-card summary").first.click()
    expect(page.locator("#plan-quote")).to_contain_text("mentor.png")
    demo = page.locator("#plan-demo")
    demo.locator("input").set_input_files(ROOT / "web" / "practice" / "files" / "mentor.png")
    demo.get_by_role("button", name="演示这一步").click()
    expect(demo.get_by_role("status")).to_contain_text("宽 32 px，高 16 px")
    expect(page.locator("#plan-note")).to_have_value("")
    demo.get_by_role("button", name="记入本步").click()
    assert "宽 32 px，高 16 px" in page.locator("#plan-note").input_value()
    assert "原作者" not in page.locator("#plan-note").input_value()
    if screenshot:
        page.locator("#plan-card").screenshot(path=screenshot, animations="disabled")
    for width in (320, 390):
        page.set_viewport_size({"width": width, "height": 820})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    page.locator("#plan-next").click()
    expect(page.locator("#plan-counter")).to_contain_text("2 / 2")
    expect(page.locator("#plan-note")).to_have_value("")
    demo.locator("textarea").fill("TUVOVE9SLU9L")
    demo.get_by_role("button", name="演示这一步").click()
    expect(demo.get_by_role("status")).to_contain_text('"MENTOR-OK"')
    demo.get_by_role("button", name="记入本步").click()
    page.locator("#plan-next").click()
    expect(page.locator("#plan-state")).to_contain_text("已记录")
    with page.expect_download() as report_download:
        page.locator("#plan-report").click()
    assert report_download.value.suggested_filename == "WP核对记录.md"
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "report.md"
        report_download.value.save_as(output)
        report = output.read_text(encoding="utf-8")
    expect(page.locator("#plan-saved")).to_be_hidden()
    with page.expect_download() as download:
        page.locator("#plan-export").click()
    assert download.value.suggested_filename == "WP复现笔记.json"
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "notes.json"
        download.value.save_as(output)
        notes = json.loads(output.read_text(encoding="utf-8"))
    assert notes["version"] == 1 and notes["mode"] == "wp_reproduction"
    assert notes["draft"] == notes["sourceText"] == source.read_bytes().decode("utf-8")
    steps = notes["plan"]["steps"]
    assert [s["demo"] for s in steps] == ["png_dimensions", "base64_text"]
    obs = notes["observations"]
    assert [o["step"] for o in obs] == [s["id"] for s in steps]
    assert all(o["confirmed"] is True for o in obs)
    assert "宽 32 px，高 16 px" in obs[0]["text"] and '"MENTOR-OK"' in obs[1]["text"]
    assert all(o["text"].startswith("本页实测") for o in obs)
    assert report.count("核对状态：已确认个人读数") == len(obs)
    for step, observation in zip(steps, obs):
        assert f'原文引文（参考 WP，第 {step["source"]["line"]} 行）' in report
        assert "    " + step["source"]["quote"] in report
        assert "    " + observation["text"] in report
    page.locator("#plan-saved").click()
    assert posts == ["challenge", "wp_reproduction"] and not denied and not errors, (posts, denied, errors)
    print(f"Chromium {browser.version}: two loopback POSTs; PNG 32 x 16; Base64 MENTOR-OK; "
          "both checked observations in downloaded Markdown and JSON; 320/390 px fit.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", metavar="EXECUTABLE")
    parser.add_argument("--screenshot", type=Path, metavar="PNG")
    args = parser.parse_args()
    with mentor.ThreadingHTTPServer((mentor.HOST, 0), mentor.MentorHandler) as server:
        server.practices, server.practice_assets = mentor.load_practices(mentor.WEB / "practice")
        server.model_config = ("", "", "")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=args.browser)
                try:
                    check(browser, f"http://{mentor.HOST}:{server.server_port}", args.screenshot)
                finally:
                    browser.close()
        finally:
            server.shutdown()
            thread.join()
