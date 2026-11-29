"""Offline Markdown → evidence cards. No shell, network or model is used."""

import ast
import re
from pathlib import Path


MAX_BYTES = 200_000
MAX_STEPS = 100
MAX_FIELD = 400
MAX_ITEMS = 12
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.+?)\s*$")
LIST = re.compile(r"^\s*(?:[-*+]\s+|\d{1,6}[.)、]\s*)(?:\[[ xX]\]\s+)?(.+)$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
FIELD = re.compile(r"^(输入|文件|预期(?:现象|输出|结果)?|输出|结果|证据|截图|input|expected|output|evidence)\s*[:：]\s*(.+)$", re.I)
LINK = re.compile(r"!?\[([^\]\n]{0,200})\]\(([^)\n]{1,400})\)")
FILENAME = re.compile(r"(?<![\w./\\-])([\w-]+\.(?:png|jpe?g|gif|bmp|txt|csv|json|md|py|pcap(?:ng)?|zip|wav|flac|mp3))(?![\w.-])", re.I | re.ASCII)
DIMENSIONS = r"宽度|高度|宽高|长宽|尺寸|分辨率|width|height|dimensions?"
BOTH_AXES = r"宽高|长宽|尺寸|分辨率|dimensions?"
SHELL = {"sh", "bash", "zsh", "shell", "console", "powershell", "pwsh", "cmd", "bat"}
OUTPUT = {"output", "stdout", "result"}
_READOUT_PATTERNS = [
    ("png", r"\bPNG\b|\.png\b", DIMENSIONS + r"|文件头|签名|IHDR|signature"),
    ("base64", r"base64", r"解码|还原|decode"),
    ("sha256", r"sha[- ]?256", r"校验|摘要|散列|哈希|核对|计算|对比|digest|hash|checksum"),
    ("diff", r"文本|\.txt\b|text", r"比较|比对|对比|差异|diff|compare"),
    ("zip", r"\bzip\b|\.zip\b", r"列出|列表|条目|清单|文件目录|list(?:ing)?|entries"),
    ("capture", r"pcap(?:ng)?|抓包文件", r"帧数|数据包数|时间跨度|持续时间|packet count|duration"),
    ("audio", r"音频|声音|\.wav\b|\.flac\b|\.mp3\b|audio", r"频谱|频率|spectrum|frequency"),
]
_READOUTS = [(name, re.compile(subject, re.I | re.ASCII), re.compile(action, re.I))
             for name, subject, action in _READOUT_PATTERNS]
_TRANSITIONS = re.compile(LINK.pattern + r"|`+|然后|接着|随后|再将")


def _family(hints):
    return next((name for name, subject, action in _READOUTS
                 if subject.search(hints) and action.search(hints)), "")


def _split_prose(content):
    """Split only explicit sequential transitions between different known observations."""
    cuts, fence = [0], 0
    for token in _TRANSITIONS.finditer(content):
        word = token[0]
        if word.startswith("`"):
            if fence == len(word):
                fence = 0
            elif not fence:
                fence = len(word)
        elif not fence and word in {"然后", "接着", "随后", "再将"} and token.start():
            cuts.append(token.start())
    if len(cuts) == 1:
        return [content]
    cuts.append(len(content))
    boundaries, previous = [0], ""
    for start, stop in zip(cuts, cuts[1:]):
        family = _family(LINK.sub("", content[start:stop]))
        if previous and family and family != previous:
            boundaries.append(start)
        previous = family or previous
    if len(boundaries) == 1:
        return [content]
    boundaries.append(len(content))
    return [content[start:stop].strip().rstrip("，,；;").rstrip()
            for start, stop in zip(boundaries, boundaries[1:])]


def _short(value, n=MAX_FIELD):
    return value if len(value) <= n else value[:n - 1] + "…"


def _add(target, text):
    text = _short(text.strip())
    if text and text not in target:
        if len(target) >= MAX_ITEMS:
            raise ValueError("单个步骤的字段过多，请拆分 WP 段落。")
        target.append(text)


def _unit(number, quote, text=""):
    return dict(line=number, quote=_short(quote.strip(), 160), prose=[text] if text else [],
                inputs=[], expected=[], evidence=[], code=None)


def _notes(unit, text, number, origin):
    """Consume explicitly marked inputs/results/reference links, without following them."""
    for match in LINK.finditer(text):
        _add(unit["evidence"], f"{origin}第 {number} 行引用：{match.group(0)}")
    field = FIELD.match(text)
    if field:
        tag, value = field[1].lower(), field[2].strip()
        if tag in ("输入", "文件", "input"):
            _add(unit["inputs"], value)
        elif tag in ("证据", "截图", "evidence"):
            _add(unit["evidence"], f"{origin}第 {number} 行：{value}")
        else:
            _add(unit["expected"], f"{origin}第 {number} 行记载：{value}")
        return True
    return LINK.sub("", text).strip() == ""


def _method(node, name):
    return (isinstance(node, ast.Call) and not node.keywords and
            isinstance(node.func, ast.Attribute) and node.func.attr == name)


def _literal(node):
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else ""


def _observations(contents, lang):
    """Recognize fixed top-level observations. No evaluation, imports or data-flow guessing."""
    if lang in SHELL:
        for n, line in enumerate(contents.splitlines(), 1):
            match = re.fullmatch(r"\s*(?:sha256sum\s+|Get-FileHash\s+-Algorithm\s+SHA256\s+)([\w-]+\.[\w-]+)\s*", line, re.I)
            if match:
                yield n, "计算文件的 SHA-256 摘要", match[1]
        return
    if lang not in {"", "python", "python3", "py"} or len(contents) > 16_000:
        return
    try:
        module = ast.parse(contents)
    except (ValueError, SyntaxError, RecursionError):
        return
    for statement in module.body:
        if not isinstance(statement, (ast.Expr, ast.Assign, ast.AnnAssign)):
            continue
        node = statement.value
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print" and len(node.args) == 1 and not node.keywords:
            node = node.args[0]
        utf8 = (_method(node, "decode") and len(node.args) == 1 and
                _literal(node.args[0]).lower() in {"utf-8", "utf8"})
        if utf8:
            node = node.func.value
        if _method(node, "b64decode") and isinstance(node.func.value, ast.Name) and node.func.value.id == "base64" and len(node.args) == 1:
            data = _literal(node.args[0])
            value = data if len(data) <= 256 and len(data) % 4 == 0 and re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", data) else ""
            yield statement.lineno, "将 Base64 解码" + ("并核对 UTF-8 文本" if utf8 else "并观察输出"), value
        elif isinstance(node, ast.Attribute) and node.attr in {"size", "width", "height"}:
            call = node.value
            if (_method(call, "open") and isinstance(call.func.value, ast.Name) and call.func.value.id == "Image"
                    and len(call.args) == 1 and re.fullmatch(r"[\w-][\w .-]{0,120}\.png", _literal(call.args[0]), re.I)):
                yield statement.lineno, "核对 PNG 的" + {"size": "尺寸", "width": "宽度", "height": "高度"}[node.attr], _literal(call.args[0])


def _record_code(unit, append, lines, lang, start, end, first, last):
    contents = "\n".join(lines[start:end])
    unit["code"] = (lang, first, last, "")
    for j, (offset, hint, value) in enumerate(_observations(contents, lang)):
        lineno = start + offset
        if j:
            unit = append(_unit(lineno, lines[lineno - 1]))
        if not unit["prose"]:
            unit["line"], unit["quote"] = lineno, _short(lines[lineno - 1].strip(), 160)
        unit["code"] = (lang, first, last, hint)
        _add(unit["inputs"], value)
    return unit


def _blocks(lines, origin):
    title, pending, unit, new_paragraph = "", None, None, True
    units = []

    def append(value):
        if len(units) >= MAX_STEPS:
            raise ValueError(f"步骤数超过 {MAX_STEPS}，请分段导入。")
        units.append(value)
        return value

    # An unwrapped Python snippet is still source material, never untrusted prose
    # to translate into commands. Keep any recognized line numbers unchanged.
    nonblank = next(((i, x) for i, x in enumerate(lines) if x.strip()), None)
    if nonblank and re.match(r"^(?:print\s*\(|Image\.open\s*\(|base64\.b64decode\s*\(|(?:from|import)\s+\w+|\w+\s*=\s*(?:Image\.open|base64\.b64decode)\s*\()", nonblank[1].strip()):
        if not any(HEADING.match(s) or FENCE.match(s) for s in lines):
            n, first = nonblank
            _record_code(append(_unit(n + 1, first)), append, lines, "python", 0, len(lines), n + 1, len(lines))
            return title, units

    i = 0
    while i < len(lines):
        raw = lines[i]
        number = i + 1
        i += 1
        line = raw.strip()
        if not line:
            new_paragraph = True
            continue
        fence, heading = FENCE.match(raw), HEADING.match(raw)
        if heading:
            if pending:
                append(_unit(*pending))
            if len(heading[1]) == 1 and not title:
                title, pending = _short(heading[2], 120), None
            else:
                pending = (number, raw, heading[2])
            unit, new_paragraph = None, True
            continue
        if fence:
            marker, lang = fence[1], fence[2].strip().lower().split()
            lang = lang[0] if lang else ""
            start = i
            while i < len(lines):
                closing = FENCE.match(lines[i])
                if closing and closing[1].startswith(marker) and not closing[2].strip():
                    break
                i += 1
            if i == len(lines):
                raise ValueError(f"第 {number} 行的代码围栏没有结束。")
            i += 1
            if not any(s.strip() for s in lines[start:i - 1]):
                continue
            if unit is None or (unit["code"] and lang not in OUTPUT):
                unit = append(_unit(*(pending or (number, raw, ""))))
            pending = None
            if lang in OUTPUT:
                contents = "\n".join(lines[start:i - 1])
                _add(unit["expected"], f"{origin}第 {start + 1} 行记载：{_short(contents.strip())}")
            else:
                unit = _record_code(unit, append, lines, lang, start, i - 1, number, i)
            new_paragraph = True
            continue

        listed = LIST.match(raw)
        content = listed[1].strip() if listed else line
        quoted = content.startswith(">")
        content = content.lstrip(">").strip() if quoted else content
        annotation = quoted or FIELD.match(content) or (LINK.search(content) and not LINK.sub("", content).strip())
        if unit is None or (not annotation and (listed or new_paragraph)):
            unit = append(_unit(number, raw))
            if pending:
                # Retain the section topic for tool inference, not as a verified outcome.
                unit["section"] = pending[2]
            pending = None
        pieces = [content] if annotation else _split_prose(content)
        for j, piece in enumerate(pieces):
            if j:
                unit = append(_unit(number, piece))
            elif len(pieces) > 1 and unit["line"] == number:
                unit["quote"] = _short(piece.strip(), 160)
            if not _notes(unit, piece, number, origin):
                if quoted:
                    _add(unit["evidence"], f"{origin}第 {number} 行引述：{piece}")
                else:
                    unit["prose"].append(piece)
        new_paragraph = False
    if pending:
        append(_unit(*pending))
    return title, units


def _card(unit, index, kind, topic):
    prose = " ".join(unit["prose"])
    # Links and arbitrary code are not commands or inputs to execute.
    hints = LINK.sub("", unit.get("section", "") + " " + prose)
    code = unit["code"]
    if code:
        hints += " " + code[3]
    contextual_png = (not re.search(r"\.png\b|\bPNG\b", hints, re.I | re.ASCII)
                      and re.search(r"\.png\b|\bPNG\b", topic, re.I | re.ASCII))
    if contextual_png:
        hints += " PNG"
    goal = _short(prose or (code[3] if code else "") or unit.get("section", "") or "复核原文片段", 180)
    inputs, evidence = unit["inputs"], unit["evidence"]
    for match in FILENAME.finditer(hints):
        _add(inputs, match[1])
    if code:
        _add(evidence, f"原文第 {code[1]}–{code[2]} 行代码块（只读引用；未运行）")

    tool, confidence = "待确认工具", "needs_confirmation"
    actions = ["打开原文并定位本步行号，圈出需要核验的对象。",
               "确认要使用的本地工具与观察位置；不要把原文结论记作本次结果。"]
    observation, capture, demo = "", "", None
    explicit_hex = re.search(r"\b(?:HxD|WinHex|010 Editor)\b", hints, re.I)
    family = _family(hints)
    if family == "png":
        tool = explicit_hex[0] if explicit_hex else "十六进制查看器"
        actions = ["在十六进制查看器里以只读方式打开本地 PNG 样本并定位开头。",
                   "先比对 8 字节 PNG 签名，再查看首块类型是否为 IHDR。"]
        if re.search(BOTH_AXES + r"|宽度|width", hints, re.I):
            actions.append("仅当首块确认为 IHDR，选中偏移 0x10–0x13 的四个字节，按大端读取宽度。")
        if re.search(BOTH_AXES + r"|高度|height", hints, re.I):
            actions.append("仅当首块确认为 IHDR，选中偏移 0x14–0x17 的四个字节，按大端读取高度。")
        confidence = "stated" if explicit_hex else "inferred"
        observation, capture = "若为有效 PNG，开头可核对签名并定位 IHDR；具体字节需现场读取。", "文件名、原始字节、选区偏移与字节序"
        if re.search(DIMENSIONS, hints, re.I) and not re.search(r"是否|可能|未知|不一定|非\s*PNG|jpe?g|GIF|WebP|maybe|possibly", hints + " " + topic, re.I):
            demo = "png_dimensions"
    elif family == "base64":
        tool = "CyberChef"
        actions = ["打开本地 CyberChef，在 Input 粘贴本步明确给出的编码文本。",
                   "从 Operations 添加 From Base64，对照 Input 和 Output；记下实际字符或报错。"]
        confidence = "stated" if "cyberchef" in hints.lower() else "inferred"
        observation, capture = "Output 给出转换结果或输入格式提示；可读性取决于实际输入。", "Input、操作名和 Output"
        if re.search(r"文本|字符|utf-?8|文字|text|string", hints, re.I):
            demo = "base64_text"
    elif family == "sha256":
        tool, confidence = "本地哈希校验工具", "inferred"
        actions = ["在本地哈希工具中选择同一份样本并选择 SHA-256。",
                   "计算文件摘要，逐位对照原文引用的摘要；没有参考值时只记录读数。"]
        observation, capture = "SHA-256 通常以 64 位十六进制字符显示；是否匹配要现场核对。", "文件名、算法选择和完整摘要"
        demo = "sha256"
    elif family == "diff":
        tool, confidence = "文本编辑器（文件比较视图）", "inferred"
        actions = ["将两份本地文本分别作为左、右文件打开比较视图。",
                   "保持两侧使用一致的编码，切换到下一处差异，核对左右行号与字符。"]
        observation, capture = "若文本不同，比较视图应能定位差异；不要预先假定存在差异。", "两个文件名、左右行号、差异片段"
    elif family == "zip":
        tool, confidence = "7-Zip 文件管理器（只读列表）", "inferred"
        actions = ["在本地 7-Zip 文件管理器中打开样本归档，只停留在条目列表，不提取或打开成员。",
                   "核对名称和大小列，对照原文点名的条目；缺少或不可读时记录实际提示。"]
        observation, capture = "可读取的 ZIP 应显示成员清单；成员名称、数量和大小均以当前列表为准。", "归档文件名、条目名称列与大小列"
    elif family == "capture":
        tool = "Wireshark"
        confidence = "stated" if "wireshark" in hints.lower() else "inferred"
        actions = ["选择“文件 → 打开”载入已有的本地捕获文件，不启动实时捕获。",
                   "打开“统计 → 捕获文件属性”（Statistics → Capture File Properties），记录文件的总包数、起止时间或持续时间，留意不要把过滤后的数量当成总数。"]
        observation, capture = "可读取的捕获文件应显示统计属性；实际包数与时间以所选文件为准。", "文件名、时间范围和数据包计数（标注是否经过过滤）"
    elif family == "audio":
        tool = "Audacity"
        confidence = "stated" if "audacity" in hints.lower() else "inferred"
        actions = ["打开本地音频，用选择工具在波形上选中待比较的时间段；不改动源文件。",
                   "打开“分析 → 绘制频谱”（Analyze → Plot Spectrum），核对频率轴、当前分析参数和所选时段。"]
        observation, capture = "频谱窗口展示所选时段的频率分布；不预设峰值位置或隐藏内容。", "选区时间、频率刻度、分析窗口和实测读数"
    elif explicit_hex:
        tool, confidence = explicit_hex[0], "stated"
        actions = ["用原文点名的十六进制查看器以只读方式打开同一样本。",
                   "按原文的字段或位置核对偏移和选区；保存当前画面中的实际读数。"]
    elif code or re.search(r"源代码|源码|脚本|命令|terminal|shell", hints, re.I):
        tool = "文本编辑器（只读）"
        actions = ["在带行号的文本编辑器打开原文，定位所引用的代码或命令。",
                   "区分输入、计算和输出位置，标记依赖的样本与待确认参数；不直接运行导入内容。"]
        if code and code[0] in SHELL:
            actions.append("如已有该次终端输出记录，在另一窗格只读打开它，逐行对照。")
        # Code is source material only; never insert its body into actions or inputs.
    elif kind == "challenge":
        tool = "文本编辑器（只读）"
    if observation and not unit["expected"]:
        _add(unit["expected"], "方法预期（非本次读数）：" + observation)
    _add(evidence, "待采集：" + (capture or "本次操作的工具画面、选区或输出") + "。")
    card = dict(id=f"step-{index}", goal=goal, tool=tool, actions=actions, inputs=inputs,
                expected=unit["expected"], evidence=evidence,
                source=dict(kind=kind, quote=unit["quote"], line=unit["line"]), confidence=confidence)
    if demo:
        card["demo"] = demo
    return card


def _parse(markdown, kind):
    if not isinstance(markdown, str):
        raise ValueError("WP 需要是 UTF-8 Markdown 文本。")
    if len(markdown) > MAX_BYTES or len(markdown.encode("utf-8")) > MAX_BYTES:
        raise ValueError(f"WP 大小超过 {MAX_BYTES} 字节。")
    if "\x00" in markdown:
        raise ValueError("WP 中不能包含空字符。")
    lines = markdown.lstrip("\ufeff").splitlines()
    title, units = _blocks(lines, "WP " if kind == "wp" else "题面")
    if not units and title and kind == "challenge":
        n, raw = next((n, raw) for n, raw in enumerate(lines, 1) if HEADING.match(raw))
        units = [_unit(n, raw, title)]
    if not units:
        raise ValueError("没有可复核的 WP 步骤，请提供正文而不只是标题。")
    is_wp = kind == "wp"
    return dict(version=1, mode="wp_reproduction" if is_wp else "challenge",
                title=title or ("WP 复现" if is_wp else "题目解题"),
                steps=[_card(unit, i, kind, title) for i, unit in enumerate(units, 1)])


def parse_wp(markdown):
    """Convert untrusted Markdown *text*; string arguments are never opened as paths."""
    return _parse(markdown, "wp")


def parse_challenge(text):
    """Use the same printable cards for an explicitly stated challenge objective."""
    return _parse(text, "challenge")


def parse_wp_file(path, *, root):
    """Explicit trusted local file import; no link in the document is fetched."""
    directory = Path(root).resolve(strict=True)
    # Reject foreign drives, UNC paths and traversal before even querying their metadata.
    candidate = directory / path
    if not directory.is_dir() or ".." in candidate.parts or not candidate.is_relative_to(directory):
        raise ValueError("WP 路径必须位于指定目录中。")
    path = candidate.resolve(strict=True)
    if not path.is_relative_to(directory):
        raise ValueError("WP 路径必须位于指定目录中。")
    if path.suffix.lower() not in {".md", ".markdown", ".txt"} or not path.is_file():
        raise ValueError("仅支持本地 Markdown 或 TXT 文件。")
    with path.open("rb") as handle:
        data = handle.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"WP 大小超过 {MAX_BYTES} 字节。")
    return parse_wp(data.decode("utf-8-sig"))
