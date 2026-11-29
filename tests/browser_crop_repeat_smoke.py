"""Local Chromium test: unchanged-result suppression, explicit resend and failed retries.

Requires Python Playwright; optionally pass --browser PATH to use a system Chrome.
The source is a painted canvas and all model requests terminate in a mock route.
"""
import argparse
import json
import threading
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from browser_capture_region_smoke import mentor


WINDOW = """(() => {
  const c = document.createElement('canvas'); c.width = 320; c.height = 180;
  const ctx = c.getContext('2d');
  const colors = {pane: '#208048', outside: '#303030'};
  const draw = () => {
    ctx.fillStyle = colors.outside; ctx.fillRect(0, 0, c.width, c.height);
    ctx.fillStyle = colors.pane; ctx.fillRect(64, 32, 160, 96);
  };
  window.paintPane = (part, color) => { colors[part] = color; draw(); };
  Object.defineProperty(navigator.mediaDevices, 'getDisplayMedia', {value: async () => {
    draw();
    const stream = c.captureStream(15);
    const timer = setInterval(() => { if (stream.active) draw(); else clearInterval(timer); }, 65);
    return stream;
  }});
})()"""


def check(browser, origin):
    context = browser.new_context(locale='zh-CN', service_workers='block')
    posts, blocked, errors = [], [], []
    fail_next = False
    context.add_init_script(script=WINDOW)

    def handle(route):
        nonlocal fail_next
        r = route.request
        u = urlsplit(r.url)
        if (u.scheme, u.netloc) == ('http', urlsplit(origin).netloc):
            if r.method == 'GET':
                if u.path == '/api/status':
                    return route.fulfill(json={'configured': True, 'model': 'offline-test'})
                return route.continue_()
            if r.method == 'POST' and u.path == '/api/coach':
                posts.append(r.post_data_json)
                if fail_next:
                    fail_next = False
                    return route.fulfill(status=503, json={'error': '模拟暂时失败'})
                return route.fulfill(json={'reply': '这是本轮合成结果。'})
        blocked.append((r.method, u.path))
        route.abort()

    context.route('**/*', handle)
    page = context.new_page()
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('dialog', lambda d: d.accept())
    try:
        page.goto(origin)
        submit = page.locator('#submit')
        again = page.locator('#capture-send-again')
        question = page.locator('#question')
        turns = page.locator('#conversation .turn')
        video = page.locator('#window-preview')
        page.locator('#choose-window').click()
        expect(video).to_have_js_property('videoWidth', 320)
        page.locator('#capture-region-toggle').check()
        for k, v in [('x', 64), ('y', 32), ('width', 160), ('height', 96)]:
            page.locator('#capture-' + k).fill(str(v))
        page.locator('#capture-region-save').click()
        expect(question).to_have_value('')
        expect(submit).to_be_enabled()
        assert posts == []

        def send(control, count, rounds):
            control.click()
            expect(turns).to_have_count(rounds)
            assert len(posts) == count, (len(posts), count)
            assert json.dumps(posts[-1]).count('data:image/') == 1

        def skip(count, rounds):
            submit.click()
            expect(again).to_be_visible()
            expect(page.locator('#capture-repeat-note')).to_contain_text('未变化')
            expect(turns).to_have_count(rounds)
            assert len(posts) == count

        def paint(part, color, xy, expected):
            page.evaluate('args => window.paintPane(...args)', [part, color])
            video.evaluate("""(v, [x,y,rgb]) => new Promise((resolve,reject) => {
                const canvas = document.createElement('canvas'); canvas.width = canvas.height = 1;
                const ctx = canvas.getContext('2d');
                const timer = setTimeout(() => reject(new Error('Synthetic frame did not update')), 4000);
                function observe() {
                    ctx.drawImage(v, x, y, 1, 1, 0, 0, 1, 1);
                    const px = ctx.getImageData(0,0,1,1).data;
                    if (rgb.every((n,i) => Math.abs(n - px[i]) < 6)) { clearTimeout(timer); resolve(); }
                    else v.requestVideoFrameCallback(observe);
                }
                observe();
            })""", [*xy, expected])

        send(submit, 1, 1)
        skip(1, 1)
        paint('outside', '#dd3030', (8, 8), [221, 48, 48])
        skip(1, 1)  # A changed toolbar is not a changed result.
        send(again, 2, 2)
        assert posts[1]['image'] == posts[0]['image']
        question.fill('这次绿色的结果表示什么？')
        send(submit, 3, 3)
        assert posts[2]['question'] and posts[2]['image'] == posts[1]['image']
        expect(question).to_have_value('')
        paint('pane', '#315bb7', (100, 80), [49, 91, 183])
        fail_next = True
        submit.click()
        expect(page.locator('#error')).to_contain_text('模拟暂时失败')
        expect(turns).to_have_count(3)
        assert len(posts) == 4 and posts[-1]['image'] != posts[2]['image']
        send(submit, 5, 4)  # Previously failed new frame must still be eligible.
        assert posts[3]['image'] == posts[4]['image']
        skip(5, 4)
        with TemporaryDirectory() as temp:
            with page.expect_download() as dl:
                page.locator('#export-wp').click()
            dest = Path(temp) / 'wp.zip'
            dl.value.save_as(dest)
            with ZipFile(dest) as zip_file:
                md = zip_file.read('WP.md').decode('utf-8')
                for n in range(1, 5):
                    assert f'第 {n} 轮' in md
                assert '第 5 轮' not in md
        assert not errors and not blocked, (errors, blocked)
        print(f'Chromium {browser.version}: 3 unchanged turns skipped, 5 mock requests '
              '(one failed, four WP rounds); force, question, ROI change and retry passed.')
    finally:
        context.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', metavar='EXECUTABLE')
    args = parser.parse_args()
    with mentor.ThreadingHTTPServer((mentor.HOST, 0), mentor.MentorHandler) as server:
        server.practices, server.practice_assets = (), {}
        server.model_config = ('', '', '')
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                with pw.chromium.launch(executable_path=args.browser) as chromium:
                    check(chromium, f'http://{mentor.HOST}:{server.server_port}')
        finally:
            server.shutdown()
            thread.join()
