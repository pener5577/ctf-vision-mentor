"""Check local exercises, real downloads and restoring new and v0.5.1 backups in Chromium.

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
    with TemporaryDirectory() as tmp:
        check_roundtrip(browser, origin, screenshot, Path(tmp))


def check_roundtrip(browser, origin, screenshot, downloads):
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
            posts.append(request.post_data_json)
        route.continue_()

    def new_session():
        # A fresh browser context has neither the old tab's JS state nor its storage.
        tab = browser.new_page(viewport={"width": 1260, "height": 1050}, locale="zh-CN",
                               service_workers="block")
        tab.context.route("**/*", limit_requests)
        tab.on("pageerror", lambda exc: errors.append(str(exc)))
        tab.goto(origin)
        return tab

    def open_wp_backup(tab, backup):
        tab.locator("#entry-wp").click()
        expect(tab.locator("#plan-text")).to_have_value("")
        expect(tab.locator("#plan-result")).to_be_hidden()
        before = len(posts)
        tab.locator("#plan-restore-file").set_input_files(backup)
        assert len(posts) == before, "Selecting a backup must not parse it remotely"
        tab.locator("#plan-restore").click()
        expect(tab.locator("#plan-status")).to_contain_text("已从备份恢复")
        expect(tab.locator("#plan-result")).to_be_visible()
        assert len(posts) == before + 1

    page = new_session()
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
    assert posts == [{"mode": "challenge", "text": (examples / "challenge.txt").read_bytes().decode("utf-8")}]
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
    report_file = downloads / report_download.value.suggested_filename
    report_download.value.save_as(report_file)
    report = report_file.read_text(encoding="utf-8")
    expect(page.locator("#plan-saved")).to_be_hidden()
    # A reviewed first step is a useful bookmark even when everything is confirmed.
    # A legacy fallback would select the last card, so the test distinguishes real cursor restoration.
    page.locator("#plan-back").click()
    expect(page.locator("#plan-counter")).to_contain_text("1 / 2")
    with page.expect_download() as download:
        page.locator("#plan-export").click()
    assert download.value.suggested_filename == "WP复现笔记.json"
    backup = downloads / download.value.suggested_filename
    download.value.save_as(backup)
    notes = json.loads(backup.read_text(encoding="utf-8"))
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
    assert notes["currentStep"] == steps[0]["id"]
    assert posts[-1] == {"mode": "wp_reproduction", "text": notes["sourceText"]} and len(posts) == 2
    page.close()
    latest = new_session()
    open_wp_backup(latest, backup)
    assert posts[-1] == {"mode": "wp_reproduction", "text": notes["sourceText"]}
    expect(latest.locator("#plan-text")).to_have_value(notes["draft"].replace("\r\n", "\n"))
    expect(latest.locator("#plan-counter")).to_contain_text("1 / 2")
    expect(latest.locator("#plan-note")).to_have_value(obs[0]["text"])
    expect(latest.locator("#plan-state")).to_contain_text("已记录")
    latest.locator("#plan-next").click()
    expect(latest.locator("#plan-counter")).to_contain_text("2 / 2")
    expect(latest.locator("#plan-note")).to_have_value(obs[1]["text"])
    expect(latest.locator("#plan-next")).to_be_disabled()

    # A broken local file must not erase a newly edited, unconfirmed observation.
    updated = obs[1]["text"] + "\n复核时再次看到了这个读数。"
    latest.locator("#plan-note").fill(updated)
    before = list(posts)
    bad = downloads / "truncated.json"
    bad.write_bytes(backup.read_bytes()[:40])
    latest.on("dialog", lambda dialog: dialog.accept())  # Reject even if overwrite was authorized.
    latest.locator("#plan-restore-file").set_input_files(bad)
    latest.locator("#plan-restore").click()
    expect(latest.locator("#plan-error")).to_be_visible()
    expect(latest.locator("#plan-counter")).to_contain_text("2 / 2")
    expect(latest.locator("#plan-note")).to_have_value(updated)
    expect(latest.locator("#plan-state")).to_contain_text("待现场确认")
    assert posts == before
    latest.locator("#plan-next").click()
    expect(latest.locator("#plan-state")).to_contain_text("已记录")
    latest.close()

    old_path = ROOT / "tests" / "fixtures" / "v0.5.1-wp-notes.json"
    old_notes = json.loads(old_path.read_text(encoding="utf-8"))
    old_obs = old_notes["observations"]
    assert old_notes["version"] == 1 and "currentStep" not in old_notes
    assert [row["confirmed"] for row in old_obs] == [True, False]
    assert "32" in old_obs[0]["text"] and "16" in old_obs[0]["text"]
    legacy = new_session()
    open_wp_backup(legacy, old_path)
    assert posts[-1] == {"mode": "wp_reproduction", "text": old_notes["sourceText"]}
    expect(legacy.locator("#plan-counter")).to_contain_text("2 / 2")
    expect(legacy.locator("#plan-note")).to_have_value(old_obs[1]["text"])
    expect(legacy.locator("#plan-state")).to_contain_text("待现场确认")
    legacy.locator("#plan-back").click()
    expect(legacy.locator("#plan-counter")).to_contain_text("1 / 2")
    expect(legacy.locator("#plan-note")).to_have_value(old_obs[0]["text"])
    expect(legacy.locator("#plan-state")).to_contain_text("已记录")
    legacy.close()
    assert len(posts) == 4 and not denied and not errors, (posts, denied, errors)
    print(f"Chromium {browser.version}: local PNG 32 x 16 and Base64 MENTOR-OK; Markdown and JSON OK; "
          "new backup restored both readings and exact bookmark; v0.5.1 backup resumed first unchecked step; "
          "broken file preserved unsaved edit; four loopback parser requests, no external/model requests; 320/390 px fit.")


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
