"""将一份 Markdown WP 和它引用的本地文件打成便携 ZIP，使用 Python 3.9+ 标准库。"""

import argparse
import os
import re
import tempfile
from html import unescape
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile


# Angle brackets allow spaces; one level of parentheses covers common capture names.
DEST = r'(?:<([^>\n]+)>|((?:[^()<>\s]|\([^()\n]*\))+))'
INLINE = re.compile(r'(!?)\[[^\]\n]*\]\(\s*' + DEST + r'(?:\s+["\'][^\n]*?["\'])?\s*\)')
DEFINITION = re.compile(r'^ {0,3}\[([^\]\n]+)\]:\s*' + DEST, re.MULTILINE)
REFERENCE = re.compile(r'(!?)\[([^\]\n]+)\](?:\[([^\]\n]*)\])?(?!\()')
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')


def markdown_links(text):
    lines = []
    fence = ""
    for line in text.splitlines():
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
        elif marker:
            fence = marker[1]
        else:
            lines.append(line)
    prose = re.sub(r'(`+)([^`\n]*?)\1', " ", "\n".join(lines))
    prose = re.sub(r'<!--.*?-->', "", prose, flags=re.DOTALL)
    definitions = {m[1].casefold(): m[2] or m[3] for m in DEFINITION.finditer(prose)}
    prose = DEFINITION.sub("", prose)
    for match in INLINE.finditer(prose):
        yield match[2] or match[3], bool(match[1])
    for match in REFERENCE.finditer(INLINE.sub("", prose)):
        label = (match[3] or match[2]).casefold()
        if label in definitions:
            yield definitions[label], bool(match[1])


def linked_files(entry):
    root = entry.parent
    pending = [entry]
    included = set()
    while pending:
        document = pending.pop()
        if document in included:
            continue
        included.add(document)
        if not document.is_file():
            raise ValueError(f"找不到引用的文件：{document.relative_to(root)}")
        if document.suffix.lower() not in (".md", ".markdown"):
            continue
        for target, image in markdown_links(document.read_text(encoding="utf-8-sig")):
            parts = urlsplit(unescape(target))
            if parts.scheme in ("http", "https", "mailto") or target.startswith("//"):
                if image:
                    raise ValueError(f"离线 WP 的图片需要本地文件：{target}")
                continue
            path = unquote(parts.path)
            if not path:
                continue
            if parts.scheme or PureWindowsPath(path).anchor or "\x00" in path:
                raise ValueError(f"请改用相对路径：{target}")
            source = document.parent / path
            resolved = source.resolve()
            if not resolved.is_relative_to(root):
                raise ValueError(f"链接指向包目录以外：{document.name} → {target}")
            if resolved != Path(os.path.abspath(source)):
                raise ValueError(f"请将引用文件放在 WP 目录中并直接链接：{target}")
            pending.append(resolved)
    return included


def package_manifest(entry, output=None):
    """Return (source, archive name) pairs in portable archive order, without writing."""
    entry = entry.resolve(strict=True)
    if entry.suffix.lower() not in (".md", ".markdown"):
        raise ValueError("请输入 Markdown 入口")
    sources = linked_files(entry)
    if output is not None:
        if output.suffix.lower() != ".zip":
            raise ValueError("请输入 .zip 输出文件名")
        if output.resolve() in sources:
            raise ValueError("输出文件也是 WP 引用的附件，请换一个输出文件名")
    entries = [(source, source.relative_to(entry.parent).as_posix()) for source in sources]
    return sorted(entries, key=lambda item: item[1])


def package(entry, output):
    entries = package_manifest(entry, output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with ZipFile(temporary, "w", compression=ZIP_DEFLATED) as archive:
            for source, name in entries:
                archive.write(source, name)
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return len(entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="只列出将打包的相对路径，不写入 ZIP")
    parser.add_argument("markdown", type=Path, help="WP 入口，例如 题目/WP.md")
    parser.add_argument("output", nargs="?", type=Path, help="输出 ZIP 路径（--list 时可省略）")
    args = parser.parse_args()
    if not args.list and args.output is None:
        parser.error("请指定输出 ZIP 路径，或用 --list 预览")
    try:
        if args.list:
            for _, name in package_manifest(args.markdown, args.output):
                print(name)
            return
        count = package(args.markdown, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"WP 打包失败：{error}\n")
    print(f"已打包 {count} 个文件：{args.output}")


if __name__ == "__main__":
    main()
