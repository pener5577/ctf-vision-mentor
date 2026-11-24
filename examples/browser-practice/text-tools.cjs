const assert = require("node:assert/strict");
const sample = require("../../web/practice/files/mentor-text-tools.json");

const pages = {
    "legacy-encodings": "zen/svg/编码转换器.html",
    "character-usage": "zen/svg/字符使用.html",
    "standard-c": "zen/Standard.html",
    whitelips: "regex101-proxy-master/whitespace-master/index.html",
};

async function legacyEncodings(page, step) {
    const input = page.locator("#uChar");
    await step("在左边的 Unicode 字符框输入 accent 字段", "使用同一个字符对照两种字节编码。", async () => {
        await input.fill(sample.accent);
        assert.equal(await input.inputValue(), sample.accent);
        return "输入框显示 é。";
    });
    await step("点击左侧的「转换」", "从 UTF-8 和 Windows-1252 两行读取十六进制字节。", async () => {
        await page.locator("#encodingcolumn").getByRole("button", {name: "转换", exact: true}).click();
        const utf8 = (await page.locator("#utf8encResult").innerText()).trim();
        const latin = (await page.locator("#win1252encResult").innerText()).trim();
        assert.match(utf8, /^c3\s+a9$/i);
        assert.match(latin, /^e9$/i);
        return "UTF-8 行显示 " + utf8 + "，Windows-1252 行显示 " + latin + "。";
    });
}

async function characterUsage(page, step) {
    const input = page.locator("#characters");
    await step("在「查找字符」框填入 omega 字段", "用一个希腊大写字母查询该页的语言资料。", async () => {
        await input.fill(sample.omega);
        assert.equal(await input.inputValue(), sample.omega);
        return "查找字符框显示 Ω。";
    });
    await step("点击查找字符框下方的按钮", "核对结果中列出的语言和文字。", async () => {
        await page.locator('button[onclick*="findChars"]').click();
        const language = await page.locator("#output").innerText();
        const script = await page.locator("#scriptMatchOutput").innerText();
        assert.match(language, /1 languages:\s*Greek, Modern/);
        assert.match(script, /Ω\s*Greek/);
        await page.locator("#scriptMatchOutput").scrollIntoViewIfNeeded();
        return "该页资料列出 Greek, Modern，文字一栏显示 Greek。";
    });
}

async function standardC(page, step) {
    const input = page.locator("#function");
    await step("在 C 语言函数搜索框逐字输入 cFunction 字段", "查看 strlen 所在的函数类别。", async () => {
        await input.pressSequentially(sample.cFunction, {delay: 100});
        await page.getByText(/\[字符操作\]\s*strlen$/).last().waitFor();
        return "搜索框显示 strlen，候选列表显示「[字符操作] strlen」。";
    });
    await step("向下滚动到本页的 strlen(); 条目", "读取速查表给出的函数用途。", async () => {
        const entry = page.getByRole("link", {name: "strlen();", exact: true}).locator("..");
        await entry.scrollIntoViewIfNeeded();
        const text = (await entry.innerText()).trim();
        assert.match(text, /strlen\(\);\s*计算字符串长度/);
        return "函数列表显示「" + text + "」。";
    });
}

async function whitelips(page, step) {
    const code = page.locator("#srcInput");
    await step("关闭启动提示，点击 New，将 whitespaceA 的空格、Tab 和换行放入新文件", "把只包含空白字符的固定程序放入独立练习文件。", async () => {
        const splash = page.locator("#splashScreenModal");
        if (await splash.isVisible()) await splash.click();
        await page.getByRole("link", {name:"[New]",exact:true}).click();
        await code.fill(sample.whitespaceA);
        await code.press("End");
        assert.equal(await code.inputValue(), sample.whitespaceA);
        return "编辑器已收到这段空白程序。可在右侧对照反汇编。";
    });
    await step("点击编辑器上方的 Run，再将输出窗格滚回左上角", "运行这段将 65 作为字符输出的程序。", async () => {
        await page.locator("#btnRun a").click();
        await page.waitForFunction(() => document.querySelector("#printArea").textContent.trim() === "A");
        const panel = page.locator("#printArea");
        await panel.hover();
        await page.mouse.wheel(-900, -1200);
        const output = (await panel.innerText()).trim();
        assert.equal(output, "A");
        return "Input/Output 面板显示 A。";
    });
}

module.exports = {pages, lessons: {
    "legacy-encodings": legacyEncodings, "character-usage": characterUsage,
    "standard-c": standardC, whitelips,
}};
