const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const samples = JSON.parse(fs.readFileSync(path.resolve(__dirname, "../../web/practice/files/mentor-format-inputs.json"), "utf8"));

// Each entry belongs to a separate installed page with the same input/output layout.
const formats = {
    "base64-text": {
        file: "Base64_dsdDD.html", key: "base64", button: "decode", label: "解码 Base64",
        task: "读取一段 Base64 表示的文本。", expected: /^MENTOR-OK$/,
    },
    "base64-unicode": {
        file: "UdB64.html", key: "cjk", button: "encode", label: "对文本进行编码",
        task: "将两个汉字的 UTF-8 字节编码为 Base64。", expected: /^5Lit5paH$/,
    },
    "uuencode": {
        file: "Uuencode.html", key: "uu", button: "encode", label: "对文本进行编码",
        task: "查看三个 ASCII 字节在 UUencode 下的表示。", expected: /^#0V%T\n\x60$/,
    },
    "html-entities": {
        file: "HTML_biMM.html", key: "entities", button: "decode", label: "解码 HTML",
        task: "将尖括号和与号的实体引用还原为文本。", expected: /^<tag> & OK$/,
    },
    "html-to-markdown": {
        file: "HTMLtomd.html", key: "html", button: "convert", label: "转换为 Markdown",
        task: "对照 HTML 的 strong 元素与 Markdown 的粗体标记。", expected: /^Read \*\*MENTOR-OK\*\*\.$/,
    },
    "markdown-to-html": {
        file: "mdtoHTML_butt.html", key: "markdown", button: "convert", label: "转换为 HTML",
        task: "查看段落及加粗文字转换得到的 HTML 结构。", expected: /^<p>Read <strong>MENTOR-OK<\/strong>\.<\/p>$/,
    },
    "json-to-xml": {
        file: "JSON2XML.html", key: "compactJson", button: "convert", label: "转换为 XML",
        task: "检查两个 _text 字段怎样成为元素内的文字。", expected: /^<sample>\s*<marker>MENTOR-OK<\/marker>\s*<count>3<\/count>\s*<\/sample>$/,
    },
    "css-pretty": {
        file: "CSS_butt.html", key: "css", button: "beautify", label: "CSS 美化器",
        task: "将一行样式展开，核对两条属性声明。", expected: /^p\s*\{\n\s+color:\s*blue;\n\s+margin:\s*0;?\n\}$/,
    },
    "js-pretty": {
        file: "JavaScript_B.html", key: "javascript", button: "beautify", label: "美化 JavaScript",
        task: "展开一行示例函数，定位 return 语句。", expected: /^function label\(\)\s*\{\n\s+return "MENTOR-OK";\n\}$/,
    },
    "html-pretty": {
        file: "HTML_butt.html", key: "nestedHtml", button: "beautify", label: "HTML 美化器",
        task: "从缩进中识别 section 的两个段落。", expected: /^<section>\n\s+<p>MENTOR-OK<\/p>\n\s+<p>END<\/p>\n<\/section>$/,
    },
};

function replayFormat(spec) {
    return async (page, step) => {
        const source = page.locator("#input");
        const output = page.locator("#output");
        const value = samples[spec.key];
        await step("将练习样本的 " + spec.key + " 字段填入输入框", spec.task, async () => {
            await source.fill(value);
            assert.equal(await source.inputValue(), value);
            return "输入框显示 " + value + "。";
        });
        await step("点击「" + spec.label + "」", "从输出框核对转换结果。", async () => {
            await page.locator("#" + spec.button).click();
            await page.waitForFunction(() => document.querySelector("#output")?.value.length > 0);
            const actual = (await output.inputValue()).replace(/\r\n/g, "\n").trim();
            assert.match(actual, spec.expected);
            return "输出框显示\n" + actual;
        });
        await step("将输出框滚动到可见位置", "对照输入字段和输出行。", async () => {
            await output.scrollIntoViewIfNeeded();
            const actual = (await output.inputValue()).trim();
            return "读到 " + actual.split(/\r?\n/).length + " 行输出。";
        });
    };
}

const pages = {};
const lessons = {};
for (const [name, spec] of Object.entries(formats)) {
    pages[name] = "newUP/wb/" + spec.file;
    lessons[name] = replayFormat(spec);
}
module.exports = {pages, lessons};
