"""End-to-end check of the actual two-region image. No desktop capture or real model."""
import argparse
import base64
import json
import threading
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from browser_capture_region_smoke import mentor


WINDOW = """(() => {
  const c = document.createElement('canvas');
  const g = c.getContext('2d');
  let outer = '#cc1070', second = '#2059b4';
  function draw() {
    g.fillStyle = outer; g.fillRect(0,0,c.width,c.height);
    function block(x,y,color,text) {
      g.fillStyle = color; g.fillRect(x,y,320,160);
      g.font = 'bold 28px monospace'; g.fillStyle = 'white';
      g.fillText(text, x+14, y+43);
      g.fillStyle = 'black'; g.fillRect(x+294,y+134,18,18);
    }
    block(100,80,'#368440','INPUT: A7'); block(1400,760,second,'OUTPUT: C3');
  }
  window.sizeFixture = (w,h) => { c.width=w; c.height=h; draw(); };
  window.paintPair = (part,color) => { if (part === 'B') second=color; else outer=color; draw(); };
  window.sizeFixture(1920,1080);
  Object.defineProperty(navigator.mediaDevices, 'getDisplayMedia', {value: async () => {
    draw(); const stream=c.captureStream(15);
    const timer=setInterval(() => { if(stream.active) draw(); else clearInterval(timer); },66);
    return stream;
  }});
})()"""


def check_pixels(page, image):
    """Independent reference: crop both panes from the displayed video, not from app plans."""
    result = page.evaluate("""async src => {
      const image = new Image(); image.src = src; await image.decode();
      function surface(w,h) {
        const c=document.createElement('canvas'); c.width=w; c.height=h;
        return c.getContext('2d', {willReadFrequently:true});
      }
      const w=image.width, h=image.height, out=surface(w,h);
      const horizontal=h===160 && w>640 && w<=656;
      if (!horizontal && !(w===320 && h>320 && h<=336)) return [w,h,'unexpected dimensions'];
      out.drawImage(image,0,0);
      const video=document.querySelector('#window-preview'), ref=surface(320,160);
      for (const [x,y,dx,dy] of [[100,80,0,0],[1400,760,horizontal?w-320:0,horizontal?0:h-160]]) {
        ref.drawImage(video,x,y,320,160,0,0,320,160);
        const a=ref.getImageData(0,0,320,160).data, b=out.getImageData(dx,dy,320,160).data;
        if (!a.every((p,i)=>Math.abs(p-b[i])<=2)) return [w,h,'wrong pane pixels at '+x+','+y];
      }
      const sep = horizontal ? out.getImageData(320,0,w-640,h) : out.getImageData(0,160,w,h-320);
      if (!sep.data.every((p,i)=>p===(i%4===3 ? 255 : 64))) return [w,h,'separator leaks source pixels'];
      return [w,h,'ok'];
    }""", image)
    assert result[2] == 'ok', result
    return result[:2]


def check(browser, origin):
    ctx = browser.new_context(locale='zh-CN', service_workers='block')
    posts, denied, errors = [], [], []
    ctx.add_init_script(script=WINDOW)

    def route(r):
        req = r.request
        u = urlsplit(req.url)
        if (u.scheme, u.netloc) == ('http', urlsplit(origin).netloc):
            if req.method == 'GET':
                if u.path == '/api/status':
                    return r.fulfill(json={'configured': True, 'model': 'synthetic-only'})
                return r.continue_()
            if (req.method, u.path) == ('POST', '/api/coach'):
                posts.append(req.post_data_json)
                return r.fulfill(json={'reply': '已读两处合成的字段。'})
        denied.append((req.method, u.path))
        r.abort()

    ctx.route('**/*', route)
    page = ctx.new_page()
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('dialog', lambda d: d.accept())
    try:
        page.goto(origin)
        submit, lock = page.locator('#submit'), page.locator('#capture-region-save')
        video = page.locator('#window-preview')
        fresh = page.locator('#choose-window')

        def set_rect(name, x, y):
            page.locator('#capture-name').fill(name)
            for key, value in [('x', x), ('y', y), ('width', 320), ('height', 160)]:
                page.locator('#capture-' + key).fill(str(value))

        def setup():
            fresh.click()
            expect(video).to_have_js_property('videoWidth', 1920)
            page.locator('#capture-region-toggle').check()
            set_rect('输入 A', 100, 80)
            page.locator('#capture-pair-add').click()
            expect(submit).to_be_disabled()
            set_rect('重叠区域', 105, 85)
            expect(submit).to_be_disabled()
            expect(lock).to_be_disabled()
            set_rect('输出 B', 1400, 760)
            preview = page.locator('#capture-pair-preview')
            expect(preview).to_be_visible()
            order = page.locator('#capture-pair-order').inner_text()
            assert order.index('输入 A') < order.index('输出 B'), order
            preview.evaluate("""c => {
              const g=c.getContext('2d'), w=c.width, h=c.height, sideBySide=w/h>2;
              const px=(x,y)=>g.getImageData(Math.floor(x*w),Math.floor(y*h),1,1).data;
              const a=px(sideBySide?.31:.61, sideBySide?.64:.33);
              const b=px(sideBySide?.81:.61, sideBySide?.64:.82);
              if (!(a[1]>a[0]+35 && a[1]>a[2]+35 && b[2]>b[0]+35))
                throw new Error('Preview does not show A followed by B');
            }""")
            expect(submit).to_be_disabled()
            lock.click()
            expect(submit).to_be_enabled()

        def send(count):
            submit.click()
            expect(page.locator('#conversation .turn')).to_have_count(count)
            assert len(posts) == count and json.dumps(posts[-1]).count('data:image/') == 1
            assert '输入 A' in posts[-1]['frame_context'] and '输出 B' in posts[-1]['frame_context']
            return check_pixels(page, posts[-1]['image'])

        def paint(part, color, x, y, rgb):
            page.evaluate('args=>window.paintPair(...args)', [part, color])
            video.evaluate("""(v,[x,y,rgb]) => new Promise((resolve,reject) => {
              const c=document.createElement('canvas'); c.width=c.height=1; const g=c.getContext('2d');
              const timer=setTimeout(()=>reject(new Error('Synthetic video did not update')),5000);
              function check() {
                g.drawImage(v,x,y,1,1,0,0,1,1);
                const px=g.getImageData(0,0,1,1).data;
                if(rgb.every((n,i)=>Math.abs(n-px[i])<=6)) { clearTimeout(timer); resolve(); }
                else v.requestVideoFrameCallback(check);
              }
              check();
            })""", [x, y, rgb])

        setup()
        assert not posts, 'Preview and confirmation must stay local'
        size = send(1)
        paint('outside', '#302010', 800, 500, [48, 32, 16])
        submit.click()
        expect(page.locator('#capture-repeat-note')).to_be_visible()
        assert len(posts) == 1
        paint('B', '#187f9c', 1560, 840, [24, 127, 156])
        assert send(2) == size
        assert posts[1]['image'] != posts[0]['image']
        with TemporaryDirectory() as tmp:
            with page.expect_download() as dl:
                page.locator('#export-wp').click()
            archive = Path(tmp) / 'wp.zip'
            dl.value.save_as(archive)
            with ZipFile(archive) as z:
                actual = [z.read(p) for p in z.namelist() if p.startswith('screenshots/') and not p.endswith('/')]
                expected = [base64.b64decode(p['image'].split(',', 1)[1]) for p in posts]
                assert len(actual) == 2 and sorted(actual) == sorted(expected) and z.testzip() is None

        page.evaluate('window.sizeFixture(1880,1060)')
        expect(video).to_have_js_property('videoWidth', 1880)
        expect(submit).to_be_disabled()
        assert len(posts) == 2
        page.locator('#reset').click()
        page.evaluate('window.sizeFixture(1920,1080)')
        setup()
        fresh.click()  # A new stream, deliberately keeping its pixel dimensions unchanged.
        expect(video).to_have_js_property('videoWidth', 1920)
        expect(submit).to_be_disabled()
        assert len(posts) == 2 and not denied and not errors, (denied, errors)
        print(f'Chromium {browser.version}: 1920x1080 → one {size[0]}x{size[1]} image, both panes and '
              'separator verified; outside-only changes skipped; new B frame sent; WP bytes, '
              'resize/same-size replacement locks passed. No external requests.')
    finally:
        ctx.close()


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
