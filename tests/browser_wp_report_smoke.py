"""Optional Chromium smoke: export a real ZIP, then open WP.html offline and print it.

Requires Python Playwright and Chromium. No model, real screenshot or application server.
"""
import argparse
import base64
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]


def check(browser):
    sample = (ROOT / "web/practice/files/mentor.png").read_bytes()
    img = "data:image/png;base64," + base64.b64encode(sample).decode("ascii")
    context = '核对 PNG 头：<img src="https://invalid.example/extra.png"> & 数据'
    reply = '请记录读数 <b>32 × 16</b>，不要把预期当作实测。'
    rounds = [{"image": img, "context": context, "reply": reply}] * 2
    fixtures = browser.new_context(offline=True, locale="zh-CN", viewport={"width": 360, "height": 720})
    page = fixtures.new_page()
    urls, errors = [], []
    page.on("request", lambda request: urls.append(request.url))
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    try:
        page.add_script_tag(content=(ROOT / "web/wp.js").read_text(encoding="utf-8"))
        with TemporaryDirectory(prefix="mentor-export-") as tmp:
            temp = Path(tmp)
            with page.expect_download() as pending:
                page.evaluate("value => downloadWriteUp(value)", rounds)
            assert pending.value.suggested_filename == "CTF-WP.zip"
            archive = temp / "archive.zip"
            pending.value.save_as(archive)
            with ZipFile(archive) as z:
                assert set(z.namelist()) == {"WP.html", "WP.md", "screenshots/001.png"}
                assert z.testzip() is None and z.read("screenshots/001.png") == sample
                # The visual redesign does not change Markdown or repeat the same image in the ZIP.
                md = z.read("WP.md").decode("utf-8")
                assert md.startswith("# CTF 解题 WP\n\n以下记录按操作顺序整理。")
                assert md.count("](screenshots/001.png)") == 2
                assert "&lt;b&gt;32 × 16&lt;/b&gt;" in md and "<img src=" not in md
                z.extractall(temp)
            page.goto((temp / "WP.html").as_uri(), wait_until="load")
            assert page.title() == "CTF 解题 WP"
            assert page.locator("main article").count() == 2
            assert page.locator("script,iframe,link,a,style[src],article b").count() == 0
            assert page.locator("article p").nth(0).text_content() == context
            assert page.locator("article p").nth(1).text_content() == reply
            images = page.locator("figure img")
            assert images.count() == 2
            assert images.evaluate_all("(imgs) => imgs.every(i => i.naturalWidth === 32 && i.naturalHeight === 16)")
            color = "() => getComputedStyle(document.body).backgroundColor"
            assert page.evaluate(color) == "rgb(16, 25, 31)"
            assert page.locator("article").first.evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(24, 38, 45)"
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.emulate_media(media="print")
            assert page.evaluate(color) == "rgb(255, 255, 255)"
            assert page.locator("article").first.evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(255, 255, 255)"
            assert page.pdf(format="A4").startswith(b"%PDF-")
            assert not errors and not [url for url in urls if url.startswith(("http:", "https:"))]
            print(f"Chromium {browser.version}: offline HTML + Markdown + one screenshot, "
                  "text-only imported content, narrow dark layout, white print and A4 PDF verified.")
    finally:
        fixtures.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", metavar="EXECUTABLE")
    args = parser.parse_args()
    with sync_playwright() as pw:
        with pw.chromium.launch(executable_path=args.browser) as chrome:
            check(chrome)
