"""Check what leaves the browser and ends up in the WP, using synthetic and shipped fixtures.

Requires Python Playwright and Chromium. Pass --browser for a system executable.
No model credentials, real network provider, screen-sharing prompt or desktop capture.
"""
import argparse
import base64
import json
import sys
import threading
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import mentor


# Red represents the toolbar/window chrome, the colored rectangle is the result pane.
# Distinct markers let us detect selecting the wrong origin or mirroring the pane.
FIXTURE = """(() => {
  const canvas = document.createElement('canvas');
  function paint(c, width, height, color) {
    if (c.width !== width || c.height !== height) { c.width = width; c.height = height; }
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#ec2020'; ctx.fillRect(0, 0, width, height);
    ctx.fillStyle = color; ctx.fillRect(400, 300, 640, 360);
    ctx.fillStyle = '#181818'; ctx.fillRect(400, 300, 48, 48);
    ctx.fillStyle = '#f0f0f0'; ctx.fillRect(1000, 620, 40, 40);
  }
  window.fixtureFile = (width, height, color) => {
    const c = document.createElement('canvas'); paint(c, width, height, color);
    return c.toDataURL('image/png').split(',')[1];
  };
  let streamColor = '#208048';
  window.changeFrame = (next) => { streamColor = next; paint(canvas, 1920, 1080, next); };
  Object.defineProperty(navigator.mediaDevices, 'getDisplayMedia', {value: async () => {
    window.changeFrame(streamColor);
    const stream = canvas.captureStream(12);
    const ticks = setInterval(() => {
      if (stream.active) window.changeFrame(streamColor); else clearInterval(ticks);
    }, 80);
    return stream;
  }});
})()"""


def verify_image(page, url, color):
    result = page.evaluate("""async src => {
      const img = new Image(); img.src = src; await img.decode();
      const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
      const ctx = c.getContext('2d'); ctx.drawImage(img, 0, 0);
      const pixel = (x, y) => Array.from(ctx.getImageData(x, y, 1, 1).data).slice(0, 3);
      return [img.width, img.height, pixel(24, 24), pixel(320, 180), pixel(620, 340)];
    }""", url)
    assert result[:2] == [640, 360], result[:2]
    for actual, expected in zip(result[2:], [[24]*3, color, [240]*3]):
        # Browser captureStream can convert RGB to YUV and back for live frames.
        assert all(abs(a - b) <= 8 for a, b in zip(actual, expected)), (actual, expected)


def check_shipped_output(page, posts):
    """Discover an actual built-in template in a fresh exercise; compare every RGBA byte."""
    before = len(posts)
    source = ROOT / 'web/practice/evidence/cyberchef-to-hex.png'
    page.locator('#reset').click()
    page.locator('#image-file').set_input_files(source)
    expect(page.locator('#file-name')).to_have_text(source.name)
    tool = page.locator('#tool')
    tool.select_option(label='CyberChef')
    page.locator('#capture-region-toggle').check()
    layout = page.locator('#capture-layout')
    expect(layout).to_have_value('')  # No version name memorization or hand-entered coordinates.
    saved = page.locator('#capture-saved')
    output = saved.locator('option').filter(has_text='Output')
    expect(output).to_have_count(1)
    saved.select_option(value=output.get_attribute('value'))
    expect(layout).not_to_have_value('')
    for field, value in [('x', '632'), ('y', '465'), ('width', '626'), ('height', '92')]:
        expect(page.locator('#capture-' + field)).to_have_value(value)
    expect(page.locator('#submit')).to_be_disabled()
    assert len(posts) == before
    page.locator('#capture-region-save').click()
    page.locator('#submit').click()
    expect(page.locator('#conversation .turn')).to_have_count(1)
    assert len(posts) == before + 1
    endpoint, payload = posts[-1]
    assert endpoint == '/api/coach' and json.dumps(payload).count('data:image/') == 1
    full = 'data:image/png;base64,' + base64.b64encode(source.read_bytes()).decode('ascii')
    result = page.evaluate('''async ([full, sent]) => {
      const load = async src => {
        const img = new Image(); img.src = src; await img.decode();
        const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
        const ctx = c.getContext('2d'); ctx.drawImage(img, 0, 0);
        return {w: c.width, h: c.height, ctx};
      };
      const [a, b] = await Promise.all([load(full), load(sent)]);
      const expected = a.ctx.getImageData(632, 465, 626, 92).data;
      const actual = b.ctx.getImageData(0, 0, b.w, b.h).data;
      return [a.w, a.h, b.w, b.h, expected.length === actual.length && expected.every((x, i) => x === actual[i])];
    }''', [full, payload['image']])
    assert result == [1260, 800, 626, 92, True], result


def check(browser, origin):
    posts, denied, errors = [], [], []
    context = browser.new_context(locale='zh-CN', service_workers='block')
    context.add_init_script(script=FIXTURE)

    def route_request(route):
        req = route.request
        target = urlsplit(req.url)
        if (target.scheme, target.netloc) == ('http', urlsplit(origin).netloc):
            if req.method == 'GET':
                if target.path == '/api/status':
                    return route.fulfill(json={'configured': True, 'model': 'synthetic-only'})
                return route.continue_()
            if req.method == 'POST' and target.path in ('/api/coach', '/api/inspect'):
                posts.append((target.path, req.post_data_json))
                return route.fulfill(json={'reply': '已读合成色块。', 'action': 'reset'})
        denied.append((req.method, req.url))
        route.abort()

    context.route('**/*', route_request)
    page = context.new_page()
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('dialog', lambda dialog: dialog.accept())
    page.goto(origin)
    submit = page.locator('#submit')
    lock = page.locator('#capture-region-save')
    saved = page.locator('#capture-saved')
    tool = page.locator('#tool')

    def upload(name, width=1920, height=1080, color='#208048'):
        raw = page.evaluate('args => window.fixtureFile(...args)', [width, height, color])
        page.locator('#image-file').set_input_files({'name': name, 'mimeType': 'image/png',
                                                    'buffer': base64.b64decode(raw)})
        expect(page.locator('#file-name')).to_have_text(name)
        return raw

    def set_rect():
        for key, value in [('x', 400), ('y', 300), ('width', 640), ('height', 360)]:
            page.locator('#capture-' + key).fill(str(value))

    def send(color):
        before = len(posts)
        expect(submit).to_be_enabled()
        submit.click()
        expect(page.locator('#conversation .turn')).to_have_count(before + 1)
        assert len(posts) == before + 1
        endpoint, payload = posts[-1]
        image = payload['image']
        assert endpoint == '/api/coach' and json.dumps(payload).count('data:image/') == 1
        assert '(400,300)' in payload['frame_context']
        history = json.dumps(payload['history'], ensure_ascii=False)
        assert len(payload['history']) == before * 2
        assert all(token not in history for token in ['(400,300)', '1920×1080', '640×360'])
        verify_image(page, image, color)
        return image

    try:
        original = upload('first.png')
        tool.select_option('010 Editor')
        page.locator('#capture-region-toggle').check()
        page.locator('#capture-layout').fill('v1 / docked')
        page.locator('#capture-name').fill('output pane')
        set_rect()
        expect(submit).to_be_disabled()
        lock.click()
        page.locator('#capture-region-remember').click()
        assert not posts, 'Selection, preview and saving a template must stay local'
        stored = page.evaluate('JSON.stringify(localStorage)')
        assert 'data:image/' not in stored and original not in stored
        images = [send([32, 128, 72])]
        assert original not in json.dumps(posts)

        # Same-sized replacement is a new source, not a trusted new frame of the old window.
        upload('replacement.png', color='#345ab4')
        expect(submit).to_be_disabled()
        page.locator('#capture-layout').fill('v2 / different docking')
        expect(saved.locator('option')).to_have_count(1)
        page.locator('#capture-layout').fill('v1 / docked')
        saved.select_option(index=1)
        expect(submit).to_be_disabled()
        lock.click()
        images.append(send([52, 90, 180]))

        tool.select_option('StegSolve')
        expect(submit).to_be_disabled()
        expect(saved.locator('option')).to_have_count(1)
        tool.select_option('010 Editor')
        page.locator('#capture-layout').fill('v1 / docked')
        upload('resized.png', 1600, 900)
        expect(submit).to_be_disabled()
        expect(saved.locator('option')).to_have_count(1)
        assert len(posts) == 2

        # Replace the upload with a canvas-backed stream; no OS picker or real desktop.
        page.locator('#choose-window').click()
        video = page.locator('#window-preview')
        expect(video).to_be_visible()
        expect(video).to_have_js_property('videoWidth', 1920)
        expect(submit).to_be_disabled()
        saved.select_option(index=1)
        lock.click()
        images.append(send([32, 128, 72]))
        page.evaluate("window.changeFrame('#345ab4')")
        video.evaluate("""v => new Promise((resolve, reject) => {
          const c = document.createElement('canvas'); c.width = c.height = 1;
          const ctx = c.getContext('2d');
          const timeout = setTimeout(() => reject(new Error('Synthetic frame did not change')), 5000);
          function checkFrame() {
            ctx.drawImage(v, 720, 480, 1, 1, 0, 0, 1, 1);
            if (ctx.getImageData(0, 0, 1, 1).data[2] > 160) { clearTimeout(timeout); resolve(); }
            else v.requestVideoFrameCallback(checkFrame);
          }
          checkFrame();
        })""")
        images.append(send([52, 90, 180]))  # No new confirmation on an unchanged stream/layout.
        assert images[-1] != images[-2], 'The request reused the old crop preview'
        page.locator('#stop-window').click()
        expect(submit).to_be_disabled()

        with TemporaryDirectory() as tmp:
            with page.expect_download() as download:
                page.locator('#export-wp').click()
            archive = Path(tmp) / 'wp.zip'
            download.value.save_as(archive)
            with ZipFile(archive) as zip_file:
                transmitted = {base64.b64decode(img.split(',', 1)[1]) for img in images}
                archived = {zip_file.read(p) for p in zip_file.namelist() if p.startswith('screenshots/')}
                assert archived == transmitted and zip_file.testzip() is None
        assert len(posts) == 4 and not denied and not errors, (len(posts), denied, errors)
        check_shipped_output(page, posts)
        assert len(posts) == 5 and not denied and not errors, (len(posts), denied, errors)
        print(f'Chromium {browser.version}: 2 upload + 2 live requests, one 640x360 result pane each; '
              'fresh live pixels, source/tool/size locks, matching WP ZIP; shipped CyberChef Output '
              '626x92 matches every RGBA byte; no external requests.')
    finally:
        context.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', metavar='EXECUTABLE')
    args = parser.parse_args()
    # Construct the handler directly, deliberately bypassing model/env config discovery.
    with mentor.ThreadingHTTPServer((mentor.HOST, 0), mentor.MentorHandler) as server:
        server.practices, server.practice_assets = mentor.load_practices(mentor.WEB / 'practice')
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
