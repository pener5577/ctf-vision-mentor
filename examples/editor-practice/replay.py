"""Open one bundled length exercise and present its native editor steps."""

import argparse
import os
from pathlib import Path
import subprocess


FILES = Path(__file__).resolve().parents[2] / 'web/practice/files'
PROGRAMS = {
    'emeditor': Path(os.environ.get('CTFTOOLS_ROOT', 'D:/Program Files/CTFtools_all')) / '7z.dist/libdll/Emed64/EmEditor.exe',
    'idle': Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'Python314/pythonw.exe',
    'pythonwin': Path('D:/Program Files/one_fox/python3/Lib/site-packages/pythonwin/Pythonwin.exe'),
    'ise': Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'System32/WindowsPowerShell/v1.0/PowerShell_ISE.exe',
}
ARGUMENTS = {
    'emeditor': ['/sp'],
    'idle': ['-m', 'idlelib', '-e'],
    'pythonwin': ['/new', '/edit'],
    'ise': ['-NoProfile', '-File'],
}
STEPS = {
    'emeditor': [
        '在 mentor-length.py 标签中读第一行。字符串 MENTOR-OK 赋值给 marker。',
        '从第二行的 p 向右拖选到最后一个右括号。检查选区是 print(len(marker))。len 取长度，print 显示结果。',
    ],
    'idle': [
        '在 IDLE 编辑窗口读两行代码。先给 marker 赋值，再打印它的长度。',
        '在编辑窗口按 F5（Run → Run Module），切到 IDLE Shell，在 RESTART 提示后读出 9。',
    ],
    'pythonwin': [
        '在 PythonWin 的 mentor-length.py 子窗口中先看赋值，再看 print(len(marker))。',
        '点击工具栏的 Run。在 Run Script 对话框核对文件名，保持 No debugging，按 OK。',
        '点击后方 Interactive Window 的标题栏。它显示 9，对应字符串的 6 个字母、1 个连字符和 2 个字母。',
    ],
    'ise': [
        '在 mentor-length.ps1 标签中读两行。第一行给 $marker 赋值，第二行用 .Length 取长度。',
        '点击工具栏的“运行脚本 (F5)”三角按钮。看下方控制台中输出的数字 9。',
    ],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('editor', choices=PROGRAMS)
    parser.add_argument('--program', type=Path, help='此编辑器的可执行文件；IDLE 选对应 Python 3.14 的 pythonw.exe')
    options = parser.parse_args()
    name = options.editor
    exe = options.program or PROGRAMS[name]
    if not exe.is_file():
        parser.error('找不到该编辑器，请用 --program 指定安装路径。')
    fixture = FILES / ('mentor-length.ps1' if name == 'ise' else 'mentor-length.py')
    input(f'按 Enter 在 {name} 打开 {fixture.name}。')
    process = subprocess.Popen([str(exe), *ARGUMENTS[name], str(fixture)], cwd=exe.anchor if name == 'ise' else FILES)
    for step in STEPS[name]:
        print(step)
        input('完成屏幕上的这一步，再回到这里按 Enter。')
    if process.poll() is None:
        print('练习结束。可以继续查看，完成后关闭本次练习窗口。')


if __name__ == '__main__':
    main()
