"""Private, per-account path preferences for local clients; never part of the HTTP API.

No discovery, command lines, environment expansion or tool execution.  Loading only
parses the saved strings: a disconnected drive must not prevent setting a new path.
"""
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unicodedata


MAX_BYTES = 256 * 1024
MAX_TOOLS = 100


class PathSettingsError(ValueError):
    """User-facing error. Messages deliberately do not contain private path values."""


def default_settings():
    return {"version": 1, "practice_dir": "", "tools": {}}


def settings_file():
    """The installed and portable launchers intentionally share this account's file."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local"
        return Path(base) / "CTFVisionMentor" / "paths.json"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "CTFVisionMentor" / "paths.json"
    base = os.environ.get("XDG_CONFIG_HOME", "")
    if not base or not Path(base).is_absolute():
        base = Path.home() / ".config"
    return Path(base) / "ctf-vision-mentor" / "paths.json"


def _plain(text, limit):
    return (isinstance(text, str) and 0 < len(text) <= limit and
            not any(unicodedata.category(ch) in {"Cc", "Cf", "Cs"} for ch in text))


def _absolute(text):
    if (not _plain(text, 4096) or text.replace("\\", "/").startswith("//") or
            "://" in text or (os.name != "nt" and "\\" in text)):
        raise PathSettingsError("请选择本机绝对路径，不支持网络地址、设备路径或命令。")
    path = Path(text)
    if not path.is_absolute() or ".." in path.parts:
        raise PathSettingsError("请选择本机绝对路径，不使用相对路径。")
    if os.name == "nt":
        if (not re.fullmatch("[a-zA-Z]:", path.drive) or
                any(any(ch in part for ch in '<>:"|?*') or part.endswith((" ", ".")) or
                    re.fullmatch(r"(?:CON|PRN|AUX|NUL|CLOCK\$|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³])(?:\..*)?",
                                 part, re.I) for part in path.parts[1:])):
            raise PathSettingsError("请选择普通本地文件或目录，不支持设备名、参数或特殊路径。")
    return path


def _local_drive(path):
    if os.name == "nt":
        from ctypes import windll
        if windll.kernel32.GetDriveTypeW(str(path.anchor)) not in (2, 3, 5, 6):
            raise PathSettingsError("请使用已连接的本地磁盘，不支持映射的网络驱动器。")


def _inspect(path, *, allow_missing=False):
    """Reject links/reparse points before traversing them; do not resolve UNC targets."""
    _local_drive(path)
    for item in (*reversed(path.parents), path):
        try:
            info = item.lstat()
        except FileNotFoundError:
            if allow_missing:
                return None
            raise
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)):
            raise PathSettingsError("路径中含链接或重解析点，请改选本地实际位置。")
    return info


def check_path(value, kind="file"):
    """Validate one explicitly selected local path by metadata only; never open the tool."""
    if kind not in {"file", "directory"}:
        raise PathSettingsError("未知的路径类型。")
    path = _absolute(value)
    try:
        info = _inspect(path)
    except OSError:
        raise PathSettingsError("路径不存在、未连接或没有读取权限，请重新选择。") from None
    expected = stat.S_ISREG if kind == "file" else stat.S_ISDIR
    if not expected(info.st_mode):
        raise PathSettingsError("请选择一个已有文件。" if kind == "file" else "请选择一个已有目录。")
    return str(path)


def _shape(data):
    if (not isinstance(data, dict) or set(data) != {"version", "practice_dir", "tools"} or
            type(data["version"]) is not int or data["version"] != 1 or
            not isinstance(data["practice_dir"], str) or not isinstance(data["tools"], dict) or
            len(data["tools"]) > MAX_TOOLS):
        raise PathSettingsError("路径设置格式或版本不受支持，可重置后重新选择。")
    result = default_settings()
    if data["practice_dir"]:
        result["practice_dir"] = str(_absolute(data["practice_dir"]))
    seen = set()
    for name, target in data["tools"].items():
        if (not _plain(name, 80) or name != name.strip() or
                any(ch in name for ch in '/\\:*?"<>|') or name.casefold() in seen):
            raise PathSettingsError("工具名称需要唯一的简短标签，不含路径分隔符。")
        seen.add(name.casefold())
        result["tools"][name] = str(_absolute(target))
    return result


def _pairs(pairs):
    obj = {}
    for key, val in pairs:
        if key in obj:
            raise PathSettingsError("路径设置包含重复字段，请重置后重新选择。")
        obj[key] = val
    return obj


def _location(config_file):
    return _absolute(str(settings_file() if config_file is None else config_file))


def load_settings(*, config_file=None):
    path = _location(config_file)
    try:
        info = _inspect(path, allow_missing=True)
        if info is None:
            return default_settings()
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            raise PathSettingsError("路径设置文件类型或大小无效。")
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise PathSettingsError("路径设置文件过大。")
        return _shape(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_pairs))
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise PathSettingsError("路径设置无法解析；不会覆盖原文件，可重置后重新选择。") from None
    except OSError:
        raise PathSettingsError("无法读取本账户的路径设置。") from None


def save_settings(data, *, config_file=None):
    """Validate edited destinations. Stale unchanged entries can be fixed separately."""
    path = _location(config_file)
    new = _shape(data)
    previous = load_settings(config_file=path)
    if new["practice_dir"] and new["practice_dir"] != previous["practice_dir"]:
        check_path(new["practice_dir"], "directory")
    for name, target in new["tools"].items():
        if target != previous["tools"].get(name):
            check_path(target, "file")
    payload = (json.dumps(new, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(payload) > MAX_BYTES:
        raise PathSettingsError("路径设置过大，请减少工具条目。")
    tmp = None
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        _inspect(path.parent)
        with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=".paths-",
                                         suffix=".tmp", delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    except OSError:
        raise PathSettingsError("无法保存路径设置，请检查本账户配置目录的写入权限。") from None
    finally:
        if tmp:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
    return new


def reset_settings(*, config_file=None):
    """Remove only the settings file, even when its JSON is damaged; never touch its entries."""
    path = _location(config_file)
    try:
        info = _inspect(path, allow_missing=True)
        if info is not None:
            if not stat.S_ISREG(info.st_mode):
                raise PathSettingsError("不能重置非普通设置文件。")
            path.unlink()
    except OSError:
        raise PathSettingsError("无法重置路径设置，请检查本账户配置目录的写入权限。") from None


def main(argv=None):
    """Explicit local CLI for installations without a Windows launcher."""
    import argparse
    parser = argparse.ArgumentParser(description="本账户的练习目录与工具文件位置（只记录或检查，不运行工具）")
    choices = parser.add_mutually_exclusive_group(required=True)
    choices.add_argument("--list", action="store_true", help="在当前终端显示私有目录配置（不要公开分享）")
    choices.add_argument("--set-tool", nargs=2, metavar=("NAME", "FILE"), help="设置工具别名与已存在文件的绝对路径")
    choices.add_argument("--remove-tool", metavar="NAME", help="清除一个工具登记，不删除文件")
    choices.add_argument("--set-practice", metavar="DIR", help="选择已有的本地练习目录")
    choices.add_argument("--clear-practice", action="store_true", help="取消个人练习目录，不删除资料")
    choices.add_argument("--reset", action="store_true", help="仅删除本账户路径配置，不删除程序、工具或笔记")
    args = parser.parse_args(argv)
    try:
        if args.reset:
            reset_settings()
            print("已重置本账户的路径设置。")
            return
        data = load_settings()
        if args.list:
            print(json.dumps(data, ensure_ascii=False, indent=2))
            return
        if args.set_tool:
            name, path = args.set_tool
            data["tools"][name] = check_path(path)
        elif args.remove_tool is not None:
            if args.remove_tool not in data["tools"]:
                raise PathSettingsError("未登记该名称的工具。")
            del data["tools"][args.remove_tool]
        else:
            data["practice_dir"] = "" if args.clear_practice else check_path(args.set_practice, "directory")
        save_settings(data)
        print("已保存本账户的路径设置。")
    except PathSettingsError as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
