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


def package(entry, output):
    entry = entry.resolve(strict=True)
    if entry.suffix.lower() not in (".md", ".markdown") or output.suffix.lower() != ".zip":
        raise ValueError("请输入 Markdown 入口和 .zip 输出文件名")
    sources = linked_files(entry)
    if output.resolve() in {source.resolve() for source in sources}:
        raise ValueError("输出文件也是 WP 引用的附件，请换一个输出文件名")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with ZipFile(temporary, "w", compression=ZIP_DEFLATED) as archive:
            for source in sorted(sources):
                archive.write(source, source.relative_to(entry.parent).as_posix())
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return len(sources)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markdown", type=Path, help="WP 入口，例如 题目/WP.md")
    parser.add_argument("output", type=Path, help="输出 ZIP 路径")
    args = parser.parse_args()
    try:
        count = package(args.markdown, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"WP 打包失败：{error}\n")
    print(f"已打包 {count} 个文件：{args.output}")


if __name__ == "__main__":
    main()
