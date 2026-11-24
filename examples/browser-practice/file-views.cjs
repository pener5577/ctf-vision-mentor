const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const files = path.resolve(__dirname, "../../web/practice/files");

async function xmlToJson(page, step) {
    const xml = fs.readFileSync(path.join(files, "mentor-unicode.xml"), "utf8").trim();
    await step("把 mentor-unicode.xml 的内容填入 XML 输入框", "保留两个子元素，以便对照转换后的结构。", async () => {
        await page.locator("#input").fill(xml);
        assert.equal((await page.locator("#input").inputValue()).trim(), xml);
        return "输入框内有 label 和 marker 两个子元素。";
    });
    await step("点击「转换为 JSON」", "生成两个子元素对应的 JSON 字段。", async () => {
        await page.locator("#convert").click();
        const value = JSON.parse(await page.locator("#output").inputValue());
        assert.deepEqual(value, { sample: { label: { _text: "中文" }, marker: { _text: "MENTOR-OK" } } });
        return "下方的输出框已生成 sample 对象。";
    });
    await step("向下滚动到输出框", "在同一屏核对两个 _text 字段各自的内容。", async () => {
        const output = page.locator("#output");
        await output.scrollIntoViewIfNeeded();
        const value = JSON.parse(await output.inputValue());
        return "sample.label._text 显示 " + value.sample.label._text
            + "，sample.marker._text 显示 " + value.sample.marker._text + "。";
    });
}

async function unicode(page, step) {
    await step("在顶部绿色输入框输入样本中的「中文」", "比较两个字符的 Unicode 码点和 UTF-8 字节。", async () => {
        await page.locator("#escapedInput").fill("中文");
        const input = await page.locator("#escapedInput").inputValue();
        assert.equal(input, "中文");
        return "绿色输入框显示 " + input + "。";
    });
    await step("点击顶部「转换」", "让转换器按多种编码表示这两个字符。", async () => {
        await page.locator('button[value="Convert"]').click();
        const points = await page.locator("#Unicode").inputValue();
        const bytes = await page.locator("#UTF8").inputValue();
        assert.equal(points.replace(/\s+/g, "").toUpperCase(), "U+4E2DU+6587");
        assert.equal(bytes.replace(/\s+/g, "").toUpperCase(), "E4B8ADE69687");
        return "Unicode 字段为 " + points + "，UTF-8 字段为 " + bytes + "。";
    });
    await step("滚动到 Unicode 和 UTF-8 结果行", "在屏幕上直接对照码点与字节。", async () => {
        await page.locator("#UTF8").scrollIntoViewIfNeeded();
        return "UTF-8 结果框显示 " + await page.locator("#UTF8").inputValue() + "。";
    });
}

async function imageLsb(page, step) {
    const sample = path.join(files, "mentor-checker.png");
    const canvas = page.locator("canvas.finalImage");
    const mode = page.locator(".currentModeShowLabel");
    let chooser;
    await step("点击「选择图片」", "打开图片选择器。", async () => {
        [chooser] = await Promise.all([page.waitForEvent("filechooser"), page.locator(".selectImageButton").click()]);
        return "图片选择器已响应。";
    });
    await step("选择 mentor-checker.png", "取得原图作为位平面对照。", async () => {
        await chooser.setFiles(sample);
        await page.waitForFunction(() => document.querySelector("canvas.finalImage")?.width === 256);
        const dimensions = await canvas.evaluate(c => [c.width, c.height]);
        assert.deepEqual(dimensions, [256, 128]);
        return (await mode.innerText()) + "，原图为 256 × 128 的蓝橙棋盘格。";
    });
    const planes = [
        ["Alpha Plane 2", [255, 255, 255, 255], "检查不透明区域的第 2 位。", "白色"],
        ["Blue Plane 2", [0, 0, 0, 0], "比较蓝通道的同一位。", "黑色"],
        ["Green Plane 2", [255, 0, 0, 255], "检查绿通道能否区分相邻色块。", "黑白棋盘格"],
    ];
    for (const [plane, expected, purpose, appearance] of planes) {
        await step("点击一次左箭头，切换到 " + plane, purpose, async () => {
            await page.locator(".switchLeft").click();
            const label = await mode.innerText();
            assert.ok(label.endsWith(plane), label);
            const samples = await canvas.evaluate(c => {
                const ctx = c.getContext("2d");
                return [[16, 16], [48, 16], [16, 48], [48, 48]]
                    .map(([x, y]) => Array.from(ctx.getImageData(x, y, 1, 1).data));
            });
            assert.deepEqual(samples, expected.map(v => [v, v, v, 255]));
            return label + "，画面为" + appearance + "。";
        });
    }
}

module.exports = { "image-lsb": imageLsb, "xml-to-json": xmlToJson, "unicode-codepoints": unicode };
