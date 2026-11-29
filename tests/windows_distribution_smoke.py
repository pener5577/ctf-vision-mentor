"""Exercise trusted Windows release artifacts, not the developer checkout.

py -3 tests/windows_distribution_smoke.py --portable PORTABLE.zip --installer SETUP.exe
Either option can be supplied independently. The installer check refuses to touch
an existing installation. Run in a standard-user desktop session to verify that
no administrator token is needed (use --require-standard-user in that session).
"""

import argparse
import ctypes
from ctypes import wintypes
import http.client
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import uuid
import zipfile


APP = "CTFVisionMentor.exe"
DESKTOP_TITLE = "CTF 视觉导师 · 桌面工作台"
REGKEY = (r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
          r"\{28DBA33C-FA08-4449-ACFD-117D15EB5A50}_is1")
SILENT = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def wait_for(get, reason, timeout=20):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = get()
        if value:
            return value
        time.sleep(.12)
    raise TimeoutError(reason)


def listeners(pid):
    """Only return listening IPv4 endpoints owned by *our* launcher PID."""
    size = wintypes.DWORD()
    table = None
    for _ in range(5):
        rc = ctypes.windll.iphlpapi.GetExtendedTcpTable(
            table, ctypes.byref(size), False, socket.AF_INET, 3, 0)  # OWNER_PID_LISTENER
        if rc == 0:
            rows = table.raw
            count, = struct.unpack_from("<I", rows)
            return [(socket.inet_ntoa(addr), socket.ntohs(port))
                    for _, addr, port, _, _, owner in
                    struct.iter_unpack("<I4s4I", rows[4:4 + count * 24])
                    if owner == pid]
        if rc != 122:  # ERROR_INSUFFICIENT_BUFFER
            raise ctypes.WinError(rc)
        table = ctypes.create_string_buffer(size.value)
    raise RuntimeError("TCP listener table changed repeatedly")


def tk_window(pid, any_title=False):
    """Find only our PID's Tk top-level window; never send input to another app."""
    ui = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        handle = wintypes.HWND(hwnd)
        owner = wintypes.DWORD()
        ui.GetWindowThreadProcessId(handle, ctypes.byref(owner))
        if owner.value == pid and ui.IsWindowVisible(handle):
            name = ctypes.create_unicode_buffer(64)
            ui.GetClassNameW(handle, name, len(name))
            title = ctypes.create_unicode_buffer(128)
            ui.GetWindowTextW(handle, title, len(title))
            if name.value == "TkTopLevel" and (any_title or title.value == "CTF 视觉导师 · 启动器"):
                found.append(handle)
        return True

    ui.EnumWindows(visit, 0)
    return found[0] if found else None


def window_process(hwnd):
    pid = wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def process_image(pid):
    """Query only a candidate window's owner; never match just a PID or title."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD,
                                                  wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        buf = ctypes.create_unicode_buffer(32768)
        n = wintypes.DWORD(len(buf))
        if kernel.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(n)):
            return Path(buf.value).resolve()
    finally:
        kernel.CloseHandle(handle)
    return None


def desktop_window(host):
    """Only accept a visible, ready WinForms window from this unique test bundle.

    The desktop host switches from the loading title to DESKTOP_TITLE after
    successful NavigationCompleted; a process/window alone is not readiness.
    """
    ui = ctypes.WinDLL("user32", use_last_error=True)
    find = ui.FindWindowExW
    find.argtypes = (wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR)
    find.restype = wintypes.HWND
    hwnd = None
    while True:
        value = find(None, hwnd, None, DESKTOP_TITLE)
        if not value:
            return None
        hwnd = wintypes.HWND(value)
        name = ctypes.create_unicode_buffer(256)
        ui.GetClassNameW(hwnd, name, len(name))
        if (ui.IsWindowVisible(hwnd) and name.value.startswith("WindowsForms")
                and process_image(window_process(hwnd)) == host):
            return hwnd


def request(port, route, payload=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        data = None if payload is None else json.dumps(payload).encode()
        conn.request("GET" if data is None else "POST", route, data,
                     {} if data is None else {"Content-Type": "application/json"})
        response = conn.getresponse()
        check(response.status == 200, f"{route}: HTTP {response.status}")
        return response.read()
    finally:
        conn.close()


def save_client_png(pid, hwnd, dest, desktop_host=None):
    # Optional maintainer-only dependencies. PrintWindow asks the owned window
    # to render to a memory DC; never copy pixels from the desktop or its region.
    from PIL import Image
    ui = ctypes.WinDLL("user32", use_last_error=True)
    gdi = ctypes.WinDLL("gdi32", use_last_error=True)
    handle = wintypes.HANDLE
    def api(dll, name, result, *args):
        f = getattr(dll, name)
        f.argtypes, f.restype = args, result
        return f
    owner = wintypes.DWORD()
    ui.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
    expected = desktop_window(desktop_host) if desktop_host else tk_window(pid)
    check(owner.value == pid and expected and expected.value == hwnd.value, "Not this test's window")
    rect = wintypes.RECT()
    check(ui.GetClientRect(hwnd, ctypes.byref(rect)), "Cannot read window client area")
    width, height = rect.right, rect.bottom
    check(150 <= width <= 3000 and 80 <= height <= 2000, "Unexpected launcher dimensions")
    dc = api(ui, "GetDC", handle, handle)(hwnd)
    check(dc, "Cannot acquire client DC")
    mem = bmp = None
    try:
        mem = api(gdi, "CreateCompatibleDC", handle, handle)(dc)
        bmp = api(gdi, "CreateCompatibleBitmap", handle, handle, ctypes.c_int, ctypes.c_int)(dc, width, height)
        check(mem and bmp, "Cannot allocate image buffer")
        select = api(gdi, "SelectObject", handle, handle, handle)
        previous = select(mem, bmp)
        check(previous, "Cannot select bitmap")
        try:
            check(api(ui, "PrintWindow", wintypes.BOOL, handle, handle, wintypes.UINT)(hwnd, mem, 3),
                  "PrintWindow did not render the client area")
        finally:
            select(mem, previous)
        # Top-down 32-bit BI_RGB DIB; copy only pixels PrintWindow rendered.
        header = ctypes.create_string_buffer(struct.pack("<IiiHH6I", 40, width, -height, 1, 32, 0, 0, 0, 0, 0, 0))
        pixels = ctypes.create_string_buffer(width * height * 4)
        read = api(gdi, "GetDIBits", ctypes.c_int, handle, handle, wintypes.UINT, wintypes.UINT,
                   ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT)
        check(read(dc, bmp, 0, height, pixels, header, 0) == height, "Incomplete client bitmap")
        frame = Image.frombytes("RGB", (width, height), pixels.raw, "raw", "BGRX", 0, 1)
        # A painted menu above a blank accelerated renderer is not a desktop screenshot.
        contents = frame.crop((0, height // 5, width, height)) if desktop_host else frame
        if not any(hi - lo > 96 for lo, hi in contents.getextrema()):
            if desktop_host:
                return False  # Asynchronous WebView2 first paint; allow bounded retries.
            raise RuntimeError("Blank client area")
        frame.save(dest, format="PNG")
        print(f"Own client area: {width} x {height} -> {dest}")
        return True
    finally:
        if bmp:
            api(gdi, "DeleteObject", wintypes.BOOL, handle)(bmp)
        if mem:
            api(gdi, "DeleteDC", wintypes.BOOL, handle)(mem)
        api(ui, "ReleaseDC", ctypes.c_int, handle, handle)(hwnd, dc)


def launch(exe, cwd, screenshot=None, *, desktop=False):
    # The actual app gets neither dev-tool PATH/PYTHONPATH nor any real model keys.
    system = Path(os.environ["SystemRoot"])
    env = {k: os.environ[k] for k in ("SystemRoot", "SystemDrive", "WINDIR", "TEMP", "TMP", "USERPROFILE",
           "LOCALAPPDATA", "APPDATA", "USERDOMAIN", "USERNAME", "COMSPEC") if k in os.environ}
    env["PATH"] = str(system / "System32")
    host = (exe.parent / "_internal" / "desktop" / "MentorWindow.exe").resolve(strict=True) if desktop else None
    proc = subprocess.Popen([str(exe), *([] if desktop else ["--no-browser"]), "--port", "0"], cwd=cwd, env=env)
    hwnd = None
    try:
        def endpoint():
            check(proc.poll() is None, f"Launcher exited early: {proc.returncode}")
            endpoints = listeners(proc.pid)
            if endpoints:
                check(len(endpoints) == 1 and endpoints[0][0] == "127.0.0.1",
                      "Expected a single localhost IPv4 listener")
                return endpoints[0][1]

        port = wait_for(endpoint, "Launcher did not bind an ephemeral port")
        def window():
            check(proc.poll() is None, f"Launcher exited early: {proc.returncode}")
            if desktop:
                check(not tk_window(proc.pid, any_title=True), "Default mode displayed a Tk launcher")
                return desktop_window(host)
            return tk_window(proc.pid)

        hwnd = wait_for(window, "Expected application window did not become ready", timeout=50)
        check(b'plan-build' in request(port, "/"), "Workbench HTML missing")
        check(json.loads(request(port, "/api/status"))["configured"] is False,
              "Unexpected preconfigured API credentials")
        check(json.loads(request(port, "/practice/verified.json")), "Practice index empty")
        png = request(port, "/practice/files/mentor.png")
        check(png.startswith(b"\x89PNG\r\n\x1a\n") and
              struct.unpack(">II", png[16:24]) == (32, 16), "Practice PNG missing/different")
        plan = json.loads(request(port, "/api/plan", {"mode": "challenge", "text": "读取 PNG 宽度"}))
        check(plan["steps"][0]["demo"] == "png_dimensions", "Local planner not working")
        if screenshot:
            wait_for(lambda: save_client_png(window_process(hwnd), hwnd, screenshot, host),
                     "Blank client area after waiting for completed paint", timeout=8)
        current = window()
        check(current and current.value == hwnd.value, "Application window changed during test")
        check(ctypes.windll.user32.PostMessageW(hwnd, 0x10, 0, 0), "Cannot send WM_CLOSE")
        check(proc.wait(timeout=10) == 0, "Window close failed")
        with socket.socket() as probe:
            probe.settimeout(2)
            check(probe.connect_ex(("127.0.0.1", port)) != 0, "Listener still reachable")
        mode = "WinForms desktop (default)" if desktop else "Tk service panel (--no-browser)"
        if desktop:
            check(not desktop_window(host), "The desktop window survived the launcher")
        print(f"{exe.name}: {mode}, localhost:{port}, HTTP/UI/assets/planner OK, WM_CLOSE released port.")
    finally:
        if proc.poll() is None:
            # A failed check may leave the separate native host alive. Only tell
            # this run's verified window to close; never match a generic title.
            if desktop:
                owned = desktop_window(host)
                if owned:
                    ctypes.windll.user32.PostMessageW(owned, 0x10, 0, 0)
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        pass
        if proc.poll() is None:
            proc.kill()  # Only this test's launcher, and only after a failed check.
            proc.wait(timeout=10)


def unpack_portable(archive, parent):
    dst = parent / "portable"
    dst.mkdir()
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            parts = info.filename.rstrip("/").split("/")
            check(parts[0] == "CTFVisionMentor" and all(
                p and p not in (".", "..") and not PureWindowsPath(p).is_reserved()
                and not any(c in p for c in '\\:<>|"*?\x00') and p == p.rstrip(" .")
                for p in parts), "Unsafe or unexpected portable ZIP path")
            target = dst.joinpath(*parts)
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as source, target.open("xb") as out:
                    shutil.copyfileobj(source, out)
    exe = dst / "CTFVisionMentor" / APP
    check(exe.is_file() and (exe.parent / "_internal").is_dir(), "Invalid portable layout")
    return exe


def registration():
    import winreg
    result = []
    for location, hive in [("HKCU", winreg.HKEY_CURRENT_USER), ("HKLM", winreg.HKEY_LOCAL_MACHINE)]:
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                key = winreg.OpenKey(hive, REGKEY, 0, winreg.KEY_READ | view)
            except FileNotFoundError:
                continue
            with key:
                result.append((location, Path(winreg.QueryValueEx(key, "InstallLocation")[0])))
    return result


def install(setup, parent):
    check(not registration(), "Existing product installation detected; refusing install/uninstall")
    target = parent / "安装目录 Test"
    group = "CTF Vision Mentor Smoke " + uuid.uuid4().hex
    programs = ctypes.create_unicode_buffer(260)
    check(ctypes.windll.shell32.SHGetFolderPathW(None, 2, None, 0, programs) == 0,
          "Cannot locate current-user Programs folder")
    menu = Path(programs.value) / group
    check(not target.exists() and not menu.exists(), "Test paths must be unused")
    note = target / "smoke-user-note.txt"  # A file the installer does not own.
    note_bytes = b"keep this user-created practice note"
    try:
        subprocess.run([str(setup), *SILENT, "/SP-", "/CURRENTUSER", "/NOCLOSEAPPLICATIONS",
                        "/NORESTARTAPPLICATIONS", "/TASKS=", f"/DIR={target}", f"/GROUP={group}"],
                       cwd=parent, timeout=180, check=True)
        keys = registration()
        check(keys and all(hive == "HKCU" and path.resolve() == target for hive, path in keys),
              "Installer did not register the requested current-user directory")
        check((menu / "CTF Vision Mentor.lnk").is_file(), "Start menu shortcut missing")
        with note.open("xb") as out:
            out.write(note_bytes)
        launch(target / APP, parent, desktop=True)
        launch(target / APP, parent)
    finally:
        # Never read an executable path from the registry or uninstall another copy.
        uninstall = target / "unins000.exe"
        keys = registration()
        if (uninstall.is_file() and uninstall.resolve().parent == target and keys and
                all(hive == "HKCU" and path.resolve() == target for hive, path in keys)):
            subprocess.run([str(uninstall), *SILENT], cwd=parent, timeout=180, check=True)
    wait_for(lambda: not menu.exists() and not registration() and
             target.is_dir() and set(target.iterdir()) == {note},
             "Uninstaller left files, a shortcut, or a registry entry")
    check(note.read_bytes() == note_bytes, "Uninstaller changed a user-created file")
    print("Setup: installed per user, removed product files + HKCU entry + Start menu shortcut; user note preserved.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--portable", type=Path)
    parser.add_argument("--installer", type=Path)
    parser.add_argument("--screenshot", type=Path, metavar="PNG",
                        help="Save only the portable launcher's Tk client (optional Pillow required)")
    parser.add_argument("--desktop-screenshot", type=Path, metavar="PNG",
                        help="Save only the portable WinForms/WebView2 client (optional Pillow required)")
    parser.add_argument("--require-standard-user", action="store_true")
    args = parser.parse_args()
    if os.name != "nt" or not (args.portable or args.installer):
        parser.error("Supply a trusted --portable ZIP and/or --installer EXE on Windows")
    if args.screenshot and (not args.portable or args.screenshot.suffix.lower() != ".png"):
        parser.error("--screenshot requires --portable and a PNG output path")
    if args.desktop_screenshot and (not args.portable or args.desktop_screenshot.suffix.lower() != ".png"):
        parser.error("--desktop-screenshot requires --portable and a PNG output path")
    if ctypes.windll.shell32.IsUserAnAdmin():
        if args.require_standard_user:
            parser.error("Not a standard-user session")
        print("Process is elevated: a per-user install can be checked, but not standard-token behavior.")
    else:
        print("Process is not elevated.")
    temp = Path(tempfile.gettempdir()).resolve()
    work = Path(tempfile.mkdtemp(prefix="ctf-vision-smoke-", dir=temp)).resolve()
    try:
        if args.portable:
            exe = unpack_portable(args.portable.resolve(strict=True), work)
            launch(exe, work, args.desktop_screenshot.resolve() if args.desktop_screenshot else None, desktop=True)
            launch(exe, work,
                   args.screenshot.resolve() if args.screenshot else None)
        if args.installer:
            install(args.installer.resolve(strict=True), work)
    except BaseException:
        print(f"Smoke failed: test files retained in {work}")
        raise
    else:
        check(work.parent == temp and work.name.startswith("ctf-vision-smoke-"), "Unsafe cleanup")
        shutil.rmtree(work)


if __name__ == "__main__":
    main()
