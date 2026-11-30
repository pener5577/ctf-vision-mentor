"""Check the shipped CyberChef Input/Output templates against the actual PNG sent by the UI."""
import argparse
import base64
from pathlib import Path
import sys
import threading
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import mentor


def check(browser, origin):
    posts, denied, errors = [], [], []
    fixture = ROOT / 'web/practice/evidence/cyberchef-to-hex.png'
    with browser.new_context(locale='zh-CN', service_workers='block') as context:
        def local(route):
            req = route.request
            url = urlsplit(req.url)
            if url.netloc == urlsplit(origin).netloc and url.scheme == 'http':
                if req.method == 'GET':
                    if url.path == '/api/status':
                        return route.fulfill(json={'configured': True, 'model': 'offline-only'})
                    return route.continue_()
                if req.method == 'POST' and url.path == '/api/coach':
                    posts.append(req.post_data_json)
                    return route.fulfill(json={'reply': '已核对两块画面。'})
            denied.append(req.url)
            route.abort()

        context.route('**/*', local)
        page = context.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(origin)
        page.locator('#image-file').set_input_files(fixture)
        expect(page.locator('#file-name')).to_have_text(fixture.name)
        page.locator('#tool').select_option(label='CyberChef')
        page.locator('#capture-region-toggle').check()
        templates = page.locator('#capture-saved')
        def choose(name):
            option = templates.locator('option').filter(has_text=name)
            expect(option).to_have_count(1)
            templates.select_option(value=option.get_attribute('value'))
        choose('Input 开头')
        page.locator('#capture-pair-add').click()
        choose('Output 开头')
        expect(page.locator('#capture-pair-order')).to_contain_text('从左到右')
        submit = page.locator('#submit')
        expect(submit).to_be_disabled()
        assert not posts
        page.locator('#capture-region-save').click()
        submit.click()
        expect(page.locator('#conversation .turn')).to_have_count(1)
        assert len(posts) == 1 and not denied and not errors, (len(posts), denied, errors)
        payload = posts[0]
        annotation = payload['frame_context']
        assert annotation.index('Input 开头') < annotation.index('Output 开头')
        for text in ('示例 · 三栏布局', '632,78', '632,465'):
            assert text in annotation, annotation
        full = 'data:image/png;base64,' + base64.b64encode(fixture.read_bytes()).decode('ascii')
        assert full not in payload.values() and not payload.get('history')
        result = page.evaluate('''async ([original, posted]) => {
          async function read(url) {
            const img = new Image(); img.src = url; await img.decode();
            const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
            const ctx = c.getContext('2d'); ctx.drawImage(img, 0, 0);
            return [img.width, img.height, ctx.getImageData(0, 0, c.width, c.height).data];
          }
          const [[sw, sh, raw], [w, h, pixels]] = await Promise.all([read(original), read(posted)]);
          if (w !== 1256 || h !== 92 || sw !== 1260 || sh !== 800) return {w, h, sw, sh};
          for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
            const isSeparator = x >= 626 && x < 630;
            const srcX = 632 + (x < 626 ? x : x - 630);
            const srcY = (x < 626 ? 78 : 465) + y;
            for (let k = 0; k < 4; k++) {
              const expected = isSeparator ? (k === 3 ? 255 : 64) : raw[(srcY * sw + srcX) * 4 + k];
              if (expected !== pixels[(y * w + x) * 4 + k]) return {x, y, k, expected};
            }
          }
          return 'match';
        }''', [full, payload['image']])
        assert result == 'match', result
        print(f'Chromium {browser.version}: one 1256x92 PNG; real CyberChef Input left, 4px neutral '
              'separator, Output right. All 462208 RGBA bytes match.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', metavar='EXECUTABLE')
    args = parser.parse_args()
    with mentor.ThreadingHTTPServer((mentor.HOST, 0), mentor.MentorHandler) as server:
        server.practices, server.practice_assets = mentor.load_practices(mentor.WEB / 'practice')
        server.model_config = ('', '', '')
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw, pw.chromium.launch(executable_path=args.browser) as chrome:
                check(chrome, f'http://{mentor.HOST}:{server.server_port}')
        finally:
            server.shutdown()
            thread.join()
