"""Read the tool census and the project's evidence-backed practice log."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
PRACTICE = HERE.parent / "web" / "practice"
STATUS = {"verified": "已练习", "found": "仅发现", "blocked": "受阻或宿主未配置", "official": "仅有官方名称"}
ENVIRONMENT_PREFIXES = ("子系统信息/", "系统环境/")
BASE_STATUS = {"发现": "found", "受阻": "blocked", "仅官方": "official"}
CANDIDATE_ROLES = ("工具主界面", "同款别名", "助手进程", "安装器", "文档", "待辨认")
TOOL_ENTRIES = {"工具主界面", "同款别名"}


class Candidate(NamedTuple):
    role: str
    name: str
    evidence: str


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def items(field):
    return field.split("；") if field else []


def found_tool(name):
    row = dict.fromkeys(("已核实别名", "桌面入口", "其他本机来源", "官方条目", "点名", "说明", "静态文件"), "")
    return {**row, "名称": name, "基础状态": "发现"}


def load_candidates(mapped_files, aliases):
    raw = {}
    for row in read_csv(HERE / "gui-candidates.csv"):
        path = "/".join(row[k] for k in ("来源", "目录或组件", "文件名称"))
        if path in raw:
            raise ValueError(f"原始候选文件重复：{path}")
        raw[path] = row["静态依据"]

    missing = mapped_files.keys() - raw.keys()
    if missing:
        raise ValueError(f"具名来源指向不存在的原始文件：{sorted(missing)}")

    reviewed = {}
    for row in read_csv(HERE / "candidate-identities.csv"):
        path, role, name, evidence = (row[k] for k in ("来源路径", "结论", "标准名称", "依据"))
        if path not in raw or path in reviewed:
            raise ValueError(f"身份表含未知或重复文件：{path}")
        if role not in CANDIDATE_ROLES or bool(name) != (role != "待辨认") or not evidence.strip():
            raise ValueError(f"文件角色、名称或依据有误：{path}")
        canonical = aliases.get(name.casefold(), name)
        if path in mapped_files and canonical != mapped_files[path]:
            raise ValueError(f"身份表与具名来源的归属不一致：{path}")
        reviewed[path] = Candidate(role, canonical, evidence)

    candidates = {}
    for path, evidence in raw.items():
        if path in reviewed:
            candidates[path] = reviewed[path]
        elif path in mapped_files:
            candidates[path] = Candidate("工具主界面", mapped_files[path], "具名来源表已登记此入口，原始依据为" + evidence + "。")
        else:
            candidates[path] = Candidate("待辨认", "", evidence)
    return candidates


def load_catalog():
    tools = {}
    aliases = {}
    mapped_files = {}
    for row in read_csv(HERE / "tool-sources.csv"):
        name = row["名称"]
        if name in tools or row["基础状态"] not in BASE_STATUS:
            raise ValueError(f"基础台账含重复名称或未知状态：{name}")
        tools[name] = row
        for alias in [name, *items(row["已核实别名"])]:
            key = alias.casefold()
            if key in aliases and aliases[key] != name:
                raise ValueError(f"一个别名指向两个入口：{alias}")
            aliases[key] = name
        for path in items(row["静态文件"]):
            if path in mapped_files:
                raise ValueError(f"一条文件线索重复归属：{path}")
            mapped_files[path] = name

    candidates = load_candidates(mapped_files, aliases)
    for entry in candidates.values():
        if entry.role in TOOL_ENTRIES:
            name = aliases.setdefault(entry.name.casefold(), entry.name)
            if name not in tools:
                tools[name] = found_tool(name)
            elif tools[name]["基础状态"] == "仅官方":
                tools[name]["基础状态"] = "发现"
    lessons = json.loads((PRACTICE / "verified.json").read_text(encoding="utf-8"))
    by_tool = {}
    for lesson in lessons:
        label = lesson["tool"]
        name = aliases.setdefault(label.casefold(), label)
        steps = lesson["steps"]
        if not steps or not all(s.get("action") and s.get("observed") for s in steps):
            raise ValueError(f"练习缺少操作或界面读数：{label} / {lesson['title']}")
        screenshots = [lesson["evidence"], *(s["evidence"] for s in steps if s.get("evidence"))]
        fixture = lesson["fixture"]
        for resource in [fixture, *screenshots]:
            if not (PRACTICE / resource).is_file():
                raise ValueError(f"练习引用的文件缺失：{resource}")
        if name not in tools:
            tools[name] = found_tool(name)
        by_tool.setdefault(name, []).append((lesson["title"], fixture, screenshots))
    # Use the same canonical owner for auxiliary files and standalone entries.
    candidates = {path: entry._replace(name=aliases.get(entry.name.casefold(), entry.name))
                  for path, entry in candidates.items()}
    return tools, aliases, candidates, by_tool


def state(row, lessons):
    return "verified" if row["名称"] in lessons else BASE_STATUS[row["基础状态"]]


def explain(row, lessons, candidates):
    name = row["名称"]
    values = [("名称", name), ("状态", STATUS[state(row, lessons)])]
    values.extend((key, row[key]) for key in ("已核实别名", "桌面入口", "其他本机来源", "官方条目", "点名", "说明") if row[key])
    for key, value in values:
        print(f"{key}  {value}")
    for path, entry in candidates.items():
        if entry.name == name:
            print(f"候选文件  {entry.role}  |  {path}  |  {entry.evidence}")
    for title, fixture, screenshots in lessons.get(name, []):
        print(f"实测  {title}  |  {fixture}  |  {', '.join(dict.fromkeys(screenshots))}")


def main():
    parser = argparse.ArgumentParser(description="从工具来源和有图实测记录计算覆盖情况。")
    parser.add_argument("--scope", choices=("all", "official", "official-tools", "official-env", "named", "wsl"), default="all",
                        help="all 全部，official 官方全部，official-tools 官方工具表，official-env 发行环境，named 点名，wsl 本机 WSL 入口")
    parser.add_argument("--status", choices=STATUS, help="按实测或供应状态筛选")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--list", action="store_true", help="列出选中范围内的名称、状态和练习数")
    group.add_argument("--tool", metavar="名称", help="按名称或已核实别名查看来源及实测")
    group.add_argument("--candidates", action="store_true", help="逐行显示候选文件的角色、标准名称、原始路径和依据")
    args = parser.parse_args()
    if (args.candidates or args.tool) and (args.status or args.scope != "all"):
        parser.error("--candidates 和 --tool 独立查询，请用 --list 组合范围与状态")

    tools, aliases, candidates, lessons = load_catalog()
    # Earlier practice records identify the WSL recording surface in the evidence filename.
    wsl_lessons = {}
    for tool, records in lessons.items():
        in_wsl = [record for record in records if any(p.startswith("evidence/wsl-") for p in record[2])]
        if in_wsl:
            wsl_lessons[tool] = in_wsl
    if args.tool:
        name = aliases.get(args.tool.casefold())
        if name is None:
            parser.exit(1, f"台账中未找到名称或已核实别名：{args.tool}\n")
        explain(tools[name], lessons, candidates)
        if name == "WSL 2":
            print(f"WSL 可见终端已练习 {len(wsl_lessons)} 个独立工具：{', '.join(sorted(wsl_lessons))}")
        return
    if args.candidates:
        for path, entry in candidates.items():
            print(f"{entry.role}\t{entry.name or '—'}\t{path}\t{entry.evidence}")
        return

    rows = list(tools.values())
    if args.scope == "official":
        rows = [row for row in rows if row["官方条目"]]
    elif args.scope == "official-tools":
        rows = [r for r in rows if any(not v.startswith(ENVIRONMENT_PREFIXES) for v in items(r["官方条目"]))]
    elif args.scope == "official-env":
        rows = [r for r in rows if any(v.startswith(ENVIRONMENT_PREFIXES) for v in items(r["官方条目"]))]
    elif args.scope == "named":
        rows = [row for row in rows if row["点名"]]
    elif args.scope == "wsl":
        rows = [row for row in rows if any(v.startswith("WSL（Kali）") for v in items(row["桌面入口"]))
                or "examples/wsl-practice/README.md" in items(row["其他本机来源"])
                or "TOOLS.md/本机 WSL" in items(row["其他本机来源"]) or row["名称"] in wsl_lessons]
        lessons = wsl_lessons
    if args.status:
        rows = [row for row in rows if state(row, lessons) == args.status]
    counts = Counter(state(row, lessons) for row in rows)
    print("范围内名称", len(rows), "|", " / ".join(f"{label} {counts[key]}" for key, label in STATUS.items()))
    selected = [lesson for row in rows for lesson in lessons.get(row["名称"], [])]
    images = {image for _, _, screenshots in selected for image in screenshots}
    materials = images | {fixture for _, fixture, _ in selected}
    print(f"实测记录 {len(selected)} / 独立截图 {len(images)} / 引用材料 {len(materials)}")
    shortcuts = {link for row in rows for link in items(row["桌面入口"])}
    official = {ref for row in rows for ref in items(row["官方条目"])}
    system = {ref for ref in official if ref.startswith(ENVIRONMENT_PREFIXES)}
    print(f"来源行：桌面快捷方式 {len(shortcuts)} / 官方工具对照 {len(official-system)} / 发行环境 {len(system)}")
    if args.scope == "all" and not args.status:
        roles = Counter(entry.role for entry in candidates.values())
        print(f"原始候选文件 {len(candidates)} / 已辨认 {len(candidates)-roles['待辨认']} / 待辨认 {roles['待辨认']}")
        print("已辨认文件角色", " / ".join(f"{role} {roles[role]}" for role in CANDIDATE_ROLES if role != "待辨认"))
    if args.list:
        for row in sorted(rows, key=lambda r: r["名称"].casefold()):
            name = row["名称"]
            print(f"{STATUS[state(row, lessons)]}\t{len(lessons.get(name, []))}\t{name}")


if __name__ == "__main__":
    main()
