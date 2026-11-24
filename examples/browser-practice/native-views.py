"""Walk through a browser's own controls on the bundled two-marker page."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading


FIXTURE = Path(__file__).resolve().parents[2] / 'web/practice/files/mentor-browser-controls.html'
PROGRAMS = {
    'edge': [Path(os.environ.get('ProgramFiles(x86)', 'C:/Program Files (x86)')) / 'Microsoft/Edge/Application/msedge.exe'],
    'firefox': [
        Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'Mozilla Firefox/firefox.exe',
        Path(os.environ.get('CTFTOOLS_ROOT', 'D:/Program Files/CTFtools_all')) / '7z.dist/libdll/up2/Firefox/firefox/firefox.exe',
    ],
    'chrome': [Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'Google/Chrome/Application/chrome.exe'],
}


class PracticePage(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/' + FIXTURE.name:
            self.send_error(404)
            return
        content = FIXTURE.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, *args):
        pass


def browser_arguments(browser, profile, url):
    if browser == 'firefox':
        preferences = {
            'browser.aboutwelcome.enabled': False,
            'browser.shell.checkDefaultBrowser': False,
            'browser.startup.homepage_override.mstone': 'ignore',
            'datareporting.policy.dataSubmissionEnabled': False,
            'network.proxy.type': 1,
            'network.proxy.http': '127.0.0.1', 'network.proxy.http_port': 9,
            'network.proxy.ssl': '127.0.0.1', 'network.proxy.ssl_port': 9,
            'network.proxy.no_proxies_on': 'localhost, 127.0.0.1',
        }
        lines = [f'user_pref({json.dumps(key)}, {json.dumps(value)});' for key, value in preferences.items()]
        (Path(profile) / 'user.js').write_text('\n'.join(lines), encoding='utf-8')
        return ['-no-remote', '-new-instance', '-profile', profile, '-new-window', url]
    return [f'--user-data-dir={profile}', '--no-first-run', '--no-default-browser-check', '--disable-sync',
            '--disable-background-networking', '--disable-component-update', '--disable-extensions',
            '--disable-features=msEdgeFirstRunExperience,msEdgeDefaultBrowserPrompt,Translate,TranslateUI',
            '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1', '--new-window', url]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exercise', choices=['edge-find', 'firefox-find', 'chrome-elements', 'edge-elements'])
    parser.add_argument('--browser', type=Path, help='对应浏览器的可执行文件路径')
    args = parser.parse_args()
    browser, exercise = args.exercise.split('-')
    executable = next((file for file in ([args.browser] if args.browser else PROGRAMS[browser]) if file.is_file()), None)
    if not executable:
        parser.error('未找到对应浏览器，请通过 --browser 指定安装位置。')
    with ThreadingHTTPServer(('127.0.0.1', 0), PracticePage) as server:
        url = f'http://127.0.0.1:{server.server_port}/{FIXTURE.name}'
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with tempfile.TemporaryDirectory(prefix='mentor-native-', ignore_cleanup_errors=True) as profile:
            input('按 Enter 打开本地练习页。')
            process = subprocess.Popen([str(executable), *browser_arguments(browser, profile, url)])
            try:
                print('页面有两处 MENTOR-OK。第一处是深蓝色粗体，第二处是普通文字。')
                if exercise == 'find':
                    input('按 Enter 看查找操作。')
                    print('切到浏览器，按 Ctrl+F，输入 MENTOR-OK。观察当前高亮与查找栏的匹配计数。')
                    input('核对第一处后，回到这里按 Enter。')
                    print('切到浏览器的查找栏，点击“下一处”箭头。观察高亮移到第二段，并核对新的匹配序号。')
                else:
                    input('按 Enter 看元素检查操作。')
                    print('切到浏览器，按 Ctrl+Shift+I 打开开发者工具。选择 Elements（元素）面板。')
                    input('看到 DOM 树后，回到这里按 Enter。')
                    print('切回浏览器，按 Ctrl+Shift+C，点击页面第一处粗体 MENTOR-OK。')
                    print('在元素树读取所选 strong 标签的 id，再到 Styles（样式）读取该选择器设置的 color。')
                print('核对完成后，关闭本次练习浏览器窗口。')
                process.wait()
            finally:
                server.shutdown()


if __name__ == '__main__':
    main()
