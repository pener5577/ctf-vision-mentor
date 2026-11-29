import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from wp_steps import MAX_BYTES, MAX_STEPS, parse_challenge, parse_wp, parse_wp_file


class WpTests(unittest.TestCase):
    def test_prose_to_hex_steps_does_not_invent_a_reading(self):
        wp = "# PNG 的字段\r\n\r\n宽度来自文件头，查看 sample.png 的宽度。"
        plan = parse_wp(wp)
        self.assertEqual(plan, json.loads(json.dumps(plan, ensure_ascii=False)))
        self.assertEqual(plan["version"], 1)
        self.assertEqual(plan["mode"], "wp_reproduction")
        card, = plan["steps"]
        self.assertEqual(card["tool"], "十六进制查看器")
        self.assertEqual(card["inputs"], ["sample.png"])
        self.assertEqual(card["confidence"], "inferred")
        self.assertEqual(card["demo"], "png_dimensions")
        self.assertIn("0x10", " ".join(card["actions"]))
        self.assertTrue(card["expected"][0].startswith("方法预期"))
        self.assertIn("待采集", card["evidence"][0])
        self.assertEqual(card["source"]["line"], 3)
        self.assertEqual(card["source"]["quote"], wp.splitlines()[2])
        self.assertEqual(plan, parse_wp(wp.replace("\r\n", "\n")))

    def test_section_list_and_evidence_attach_to_correct_step(self):
        wp = ("# 复现\n## 检查文件\n1. 用 HxD 查看 sample.png 的宽度\n"
              "> 输出：原文说是 32\n![截图](ref.png)\n\n"
              "- 比对两份文本的差异。\n证据：待记录工具名称。")
        cards = parse_wp(wp)["steps"]
        self.assertEqual([(c["source"]["line"], c["id"]) for c in cards],
                         [(3, "step-1"), (7, "step-2")])
        self.assertEqual(cards[0]["confidence"], "stated")
        self.assertEqual(cards[0]["tool"], "HxD")
        self.assertIn("第 4 行记载：原文说是 32", cards[0]["expected"][0])
        self.assertTrue(any("ref.png" in e for e in cards[0]["evidence"]))
        self.assertNotIn("ref.png", json.dumps(cards[1], ensure_ascii=False))
        self.assertIn("比较视图", cards[1]["tool"])

    def test_prose_sequence_splits_only_distinct_observations_and_keeps_source(self):
        for connector in ("然后", "接着", "随后", "再将"):
            left = "先查看 sample.png 的宽度，然后核对高度"
            right = connector + " Base64 文本解码并观察输出。"
            wp = "# WP\n\n" + left + "，" + right + "\n> 输出：原文记录仅属于解码步骤。"
            first, second = parse_wp(wp)["steps"]
            self.assertEqual([first["demo"], second["demo"]], ["png_dimensions", "base64_text"])
            self.assertEqual([c["source"]["line"] for c in (first, second)], [3, 3])
            self.assertEqual([c["source"]["quote"] for c in (first, second)], [left, right])
            self.assertNotIn("sample.png", second["inputs"])
            self.assertIn("0x14", " ".join(first["actions"]))
            self.assertTrue(first["expected"][0].startswith("方法预期"))
            self.assertIn("原文记录", second["expected"][0])
        same, = parse_wp("打开 sample.png 查看宽度，然后从同一 PNG 读取高度。")["steps"]
        self.assertEqual(same["demo"], "png_dimensions")
        count = len(parse_wp("核对 PNG 尺寸，参见[随后解码Base64文本](doc.md)。")["steps"])
        self.assertEqual(count, 1)

    def test_code_can_map_to_benign_gui_without_running_original_code(self):
        wp = ('# 文本练习\n```python\nx = base64.b64decode(data).decode("utf-8")\n```\n'
              '~~~stdout\nreference only\n~~~')
        card, = parse_wp(wp)["steps"]
        self.assertEqual(card["tool"], "CyberChef")
        self.assertEqual(card["demo"], "base64_text")
        self.assertEqual(card["source"]["line"], 3)
        self.assertEqual(card["inputs"], [])
        self.assertIn("reference only", card["expected"][0])
        self.assertNotIn("reference only", card["inputs"])
        self.assertNotIn("b64decode", " ".join(card["actions"]))

    def test_code_literals_to_independent_gui_cards_do_not_decode_or_open(self):
        code = ('import base64\nprint(base64.b64decode("TUVOVE9SLU9L").decode("utf-8"))\n'
                'size = Image.open("mentor.png").size')
        for prefix, suffix, shift in [("", "", 0), ("# 观察\n~~~python\n", "\n~~~", 2)]:
            first, second = parse_wp(prefix + code + suffix)["steps"]
            self.assertEqual(first["inputs"], ["TUVOVE9SLU9L"])
            self.assertEqual(first["source"]["line"], 2 + shift)
            self.assertIn("b64decode", first["source"]["quote"])
            self.assertIn("Base64", first["goal"])
            self.assertNotIn("MENTOR-OK", json.dumps(first))
            self.assertEqual(second["inputs"], ["mentor.png"])
            self.assertEqual(second["source"]["line"], 3 + shift)
            self.assertIn("尺寸", second["goal"])
            self.assertEqual(second["demo"], "png_dimensions")

    def test_code_comments_dynamic_names_fake_strings_and_other_formats_are_not_png(self):
        for expr in ('Image.open(path).size', 'Image.open("note.txt").size',
                     'Image.open("https://example.invalid/sample.png").size',
                     'Image.open("one.png")', 'print("Image.open(another.png).width")',
                     '# Image.open("example.png").size\nprint("not an observation")'):
            card, = parse_wp("~~~python\n" + expr + "\n~~~")["steps"]
            self.assertNotIn("demo", card)
            self.assertEqual(card["inputs"], [])

    def test_zip_listing_is_read_only_and_only_suggested_for_list_intent(self):
        good, = parse_wp("列出 sample.zip 的文件目录，核对文件名称和大小。")["steps"]
        self.assertIn("7-Zip", good["tool"])
        self.assertEqual(good["inputs"], ["sample.zip"])
        self.assertIn("不提取", good["actions"][0])
        self.assertNotIn("demo", good)
        vague, = parse_wp("原文提到 sample.zip；不知道怎么处理。")["steps"]
        self.assertEqual(vague["confidence"], "needs_confirmation")

    def test_capture_file_and_audio_readings_are_not_assumed(self):
        for text, tool, filename in [
            ("比较 local.pcap 的总帧数和时间跨度。", "Wireshark", "local.pcap"),
            ("选择本地 tone.wav 的一个时段、观察频谱。", "Audacity", "tone.wav"),
        ]:
            card, = parse_wp(text)["steps"]
            self.assertEqual(card["tool"], tool)
            self.assertIn(filename, card["inputs"])
            self.assertNotIn("demo", card)
            self.assertTrue(card["expected"][0].startswith("方法预期"))

    def test_arbitrary_shell_and_links_are_review_material_only(self):
        wp = "# 笔记\n~~~bash\ncustom-tool --example\n~~~\n> 未经本机核实\n[参考](https://example.invalid/ref)"
        card, = parse_wp(wp)["steps"]
        self.assertEqual(card["tool"], "文本编辑器（只读）")
        self.assertEqual(card["confidence"], "needs_confirmation")
        self.assertEqual(card["expected"], [])
        self.assertNotIn("demo", card)
        self.assertNotIn("custom-tool", " ".join(card["actions"]))
        self.assertTrue(any("对照" in a for a in card["actions"]))
        self.assertTrue(any("引述" in e for e in card["evidence"]))
        self.assertTrue(any("example.invalid" in e for e in card["evidence"]))

    def test_unknown_tool_no_assumed_results_or_demos(self):
        card, = parse_wp("原文只说处理某个值，然后查看结果。")["steps"]
        self.assertEqual(card["tool"], "待确认工具")
        self.assertEqual(card["inputs"], [])
        self.assertEqual(card["expected"], [])
        self.assertNotIn("demo", card)
        self.assertNotIn("demo", parse_wp("样本可能是 PNG；确认尺寸。")["steps"][0])

    def test_challenge_uses_same_schema_but_own_evidence_source(self):
        plan = parse_challenge("# 核对 sample.txt 的 SHA-256 摘要")
        self.assertEqual(plan["mode"], "challenge")
        card, = plan["steps"]
        self.assertEqual(card["source"]["kind"], "challenge")
        self.assertEqual(card["source"]["line"], 1)
        self.assertEqual(card["demo"], "sha256")
        self.assertEqual(card["inputs"], ["sample.txt"])
        fallback, = parse_challenge("要先确认题目给了哪些数据。")["steps"]
        self.assertEqual(fallback["tool"], "文本编辑器（只读）")
        self.assertEqual(fallback["confidence"], "needs_confirmation")

    def test_rejects_empty_excessive_and_unclosed_input(self):
        for invalid in ["\r\n", "# 仅标题", "x" * (MAX_BYTES + 1),
                        "汉" * (MAX_BYTES // 3 + 1), "x\x00y", "~~~py\nprint(0)",
                        "\n".join(f"- 步骤{i}" for i in range(MAX_STEPS + 1))]:
            with self.subTest(length=len(invalid)), self.assertRaises(ValueError):
                parse_wp(invalid)

    def test_file_import_has_an_explicit_root_and_no_implicit_disk_access(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "in"
            root.mkdir()
            (root / "wp.md").write_text("# WP\n比较文本差异。", encoding="utf-8-sig")
            outside = Path(tmp) / "private.md"
            outside.write_text("unrelated", encoding="utf-8")
            self.assertEqual(parse_wp_file("wp.md", root=root)["title"], "WP")
            for p in ("../private.md", outside, "../not-present.md"):
                with self.subTest(path=p), self.assertRaises(ValueError):
                    parse_wp_file(p, root=root)
            self.assertNotEqual(parse_wp("wp.md")["title"], "WP")
            (root / "large.md").write_bytes(b"x" * (MAX_BYTES + 1))
            with self.assertRaises(ValueError):
                parse_wp_file("large.md", root=root)
