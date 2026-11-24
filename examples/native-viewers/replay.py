"""在 Windows 本机逐步查看项目自带的图像、Java 归档与文本差异。"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


FILES = Path(__file__).resolve().parents[2] / "web/practice/files"


def find_file(label, options):
    for value in options:
        if value:
            path = Path(value)
            if path.is_file():
                return path.resolve()
    raise FileNotFoundError(f"找不到{label}，请通过命令行参数指定已安装的文件。")


def suite_file(relative):
    roots = [os.environ.get("CTFTOOLS_ROOT"), "D:/Program Files/CTFtools_all"]
    return [Path(r) / "7z.dist/libdll" / relative for r in roots if r]


def code_desktop_link():
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
            value = winreg.QueryValueEx(key, "Desktop")[0]
        return Path(os.path.expandvars(value)) / "CTF-OS 工具/开发与辅助/Visual Studio Code（便携版）.lnk"
    except OSError:
        return None


def launch(program, operands):
    args = [str(x) for x in operands]
    if program.suffix.lower() == ".lnk":
        os.startfile(str(program), arguments=subprocess.list2cmdline(args))
    else:
        subprocess.Popen([str(program), *args], cwd=program.parent)


def next_step(purpose, action):
    print(f"目的　{purpose}\n操作　{action}")
    input("按 Enter 继续。")


def run(args):
    if args.tool == "winhex":
        local = os.environ.get("LOCALAPPDATA")
        installed = Path(local) / "Programs/CTF-Vision-Mentor/WinHex-21.9/winhex.exe" if local else None
        exe = find_file("WinHex", [args.program, installed])
        sample = (FILES / "mentor.txt").resolve(strict=True)
        next_step("确认当前查看的是练习文件。", "用 WinHex 打开 mentor.txt，在文件信息区读文件大小。")
        os.startfile(str(exe), "open", subprocess.list2cmdline([str(sample)]), str(exe.parent))
        next_step("对照偏移、字节和文本。", "沿 Offset 列找到 00000020，读这一行前九字节，再看 ANSI ASCII 列。")
        print("核对结果　文件长 43 字节，偏移 0x20 处是 MENTOR-OK，后面紧跟 0D 0A。")
    elif args.tool == "honeyview":
        exe = find_file("Honeyview", [args.program, *suite_file("newUP/Honeyview/Honeyview.exe")])
        sample = (FILES / "mentor-checker.png").resolve(strict=True)
        next_step("辨认原图案。", "打开 mentor-checker.png，从左上角数棋盘有几列、几行。")
        launch(exe, [sample])
        next_step("读取文件自身的尺寸与颜色格式。", "文件信息未显示时，在 Honeyview 按 Tab，然后读左上角的 Image Information。")
        print("核对结果　八列四行，左上格蓝色。Image Size 为 477B，Image Information 为 256x128 (PNG,RGB24)。")
    elif args.tool == "jd-gui":
        jar = find_file("JD-GUI 的应用 JAR", [args.program, "D:/Program Files/one_fox/tools/gui_scan/jd-gui-1.6.6.jar"])
        java_home = os.environ.get("JAVA_HOME")
        java = find_file("javaw.exe", [args.java, *suite_file("jdk1.8.0_161/bin/javaw.exe"),
                                      Path(java_home) / "bin/javaw.exe" if java_home else None, shutil.which("javaw.exe")])
        sample = (FILES / "mentor-bytecode.jar").resolve(strict=True)
        next_step("识别包在归档中的位置。", "用 JD-GUI 打开 mentor-bytecode.jar，在左侧树中找到 practice。")
        launch(java, ["-jar", jar, sample])
        next_step("定位待分析的类。", "在左侧点 practice 前的加号，核对展开后的 Marker.class。")
        next_step("找出方法返回的文字。", "双击 Marker.class，阅读右侧代码中的 label() 和 return 行。")
        print('核对结果　package practice；public static String label() 返回 "MENTOR-OK"。')
    else:
        standard = [Path(os.environ[v]) / suffix for v, suffix in (
            ("LOCALAPPDATA", "Programs/Microsoft VS Code/Code.exe"), ("ProgramFiles", "Microsoft VS Code/Code.exe")
        ) if os.environ.get(v)]
        code = find_file("Visual Studio Code", [args.program, shutil.which("Code.exe"), *standard, code_desktop_link()])
        left = (FILES / "mentor.txt").resolve(strict=True)
        right = (FILES / "mentor-revised.txt").resolve(strict=True)
        profile = Path(tempfile.gettempdir()) / "ctf-vision-mentor-code-views"
        scope = ["--user-data-dir", profile, "--disable-extensions"]
        next_step("读取原来的标记。", "打开 mentor.txt 并定位到第 2 行。若首次显示欢迎页，点 mentor.txt 标签。")
        launch(code, [*scope, "--new-window", "--goto", f"{left}:2:1"])
        next_step("打开内置的文本比较编辑器。", "先读出原标记，再回到本终端按 Enter，在同一练习窗口比较两份文本。")
        launch(code, [*scope, "--reuse-window", "--diff", left, right])
        next_step("判断改动位于哪一行。", "在差异编辑器里先对照两侧的第 1 行，再读第 2 行红色和绿色区域。")
        print("核对结果　第 1 行两侧均为 CTF Mentor offline fixture v1，第 2 行左侧为 MENTOR-OK，右侧为 MENTOR-GO。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=("honeyview", "jd-gui", "vscode", "winhex"))
    parser.add_argument("--program", help="程序完整路径；jd-gui 使用应用 JAR，vscode 也可使用便携版快捷方式。")
    parser.add_argument("--java", help="运行 JD-GUI 所用的 javaw.exe 路径。")
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(1, "此入口需要 Windows。\n")
    try:
        run(args)
    except OSError as exc:
        parser.exit(1, f"{exc}\n")
    except (KeyboardInterrupt, EOFError):
        parser.exit(0, "\n练习已结束。\n")
