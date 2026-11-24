const assert = require("node:assert/strict");
const samples = require("../../web/practice/files/mentor-format-inputs.json");

const pages = {
    graphemes: "zen/svg/字素分割器.html",
    coordinates: "zen/svg/转换纬度_经度.html",
    "cfrs-drawing": "misc/cfrs-main/cfrs.html",
};

async function graphemes(page, step) {
    const input = page.locator("#in");
    await step("在文本框中填入 graphemes 字段", "输入字母 e、组合尖音符和汉字中。", async () => {
        await input.fill(samples.graphemes);
        assert.equal(await input.inputValue(), samples.graphemes);
        return "输入框中看见带尖音符的 e 和汉字中。";
    });
    await step("点击「Unicode 字素簇」", "看分隔线画在字符之间的哪个位置。", async () => {
        await page.locator("#analyseGCButton").click();
        const parts = page.locator("#out .segment");
        await parts.first().waitFor();
        assert.deepEqual(await parts.allTextContents(), ["e\u0301", "中"]);
        return "结果区显示两个字素簇 é 和 中，中间有一条分隔线。";
    });
}

async function coordinates(page, step) {
    const input = page.locator("#lat");
    await step("在 GPS 坐标框填入 coordinates 字段", "使用给定的两个十进制度数。", async () => {
        await input.fill(samples.coordinates);
        assert.equal(await input.inputValue(), samples.coordinates);
        return "输入框显示 12.5 34.25。";
    });
    await step("点击「转换」", "对照十进制度数和度分秒。", async () => {
        await page.getByRole("button", {name: "转换", exact: true}).click();
        const decimal = (await page.locator("#decimal").innerText()).replace(/\s+/g, " ");
        const degrees = (await page.locator("#degrees").innerText()).replace(/\s+/g, " ");
        assert.equal(decimal, "12.500000 34.250000");
        assert.match(degrees.replace(/\s/g, ""), /^12°30'0"N34°15'0"E$/);
        return "十进制行显示 " + decimal + "，度分秒行显示 " + degrees + "。";
    });
}

// Count the coloured raster cells actually displayed by the application.
async function drawingBounds(page) {
    return page.locator("#canvas").evaluate(canvas => {
        const data = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
        let left = canvas.width, top = canvas.height, right = -1, bottom = -1;
        for (let y = 0; y < canvas.height; y++) {
            for (let x = 0; x < canvas.width; x++) {
                const pixel = (y * canvas.width + x) * 4;
                if (!data[pixel] && !data[pixel + 1] && !data[pixel + 2]) continue;
                left = Math.min(left, x);
                right = Math.max(right, x);
                top = Math.min(top, y);
                bottom = Math.max(bottom, y);
            }
        }
        return {width: right-left+1, height: bottom-top+1};
    });
}

async function cfrsDrawing(page, step) {
    const text = page.locator("#text");
    await step("在画布下方的输入框逐字键入 cfrs 字段", "五层重复各执行两次，让 F 朝上画 32 格。", async () => {
        await text.fill("");
        await text.pressSequentially(samples.cfrs, {delay: 70});
        const box = await drawingBounds(page);
        assert.ok(box.width > 0);
        assert.equal(box.height, box.width * 32);
        const status = (await page.locator("#status").innerText()).split(",").slice(0,2).join(",");
        assert.match(status, /^11 bytes, \d+ ops$/);
        return "黑色画布中出现一条竖线。状态栏显示 " + status + "。";
    });
    await step("点两次 R，再在代码末尾键入同一段 cfrs", "每次 R 顺时针转 45 度，继续画 32 格便能观察直角。", async () => {
        await page.locator("#rotate").click();
        await page.locator("#rotate").click();
        await text.press("End");
        await text.pressSequentially(samples.cfrs, {delay: 70});
        assert.equal(await text.inputValue(), samples.cfrs + "RR" + samples.cfrs);
        const box = await drawingBounds(page);
        assert.ok(box.height > 0);
        assert.equal(box.width * 32, box.height * 33);
        const status = (await page.locator("#status").innerText()).split(",").slice(0,2).join(",");
        assert.match(status, /^24 bytes, \d+ ops$/);
        return "竖线顶端向右画出了第二条线，状态栏显示 " + status + "。";
    });
}
module.exports = {pages, lessons: {graphemes, coordinates, "cfrs-drawing": cfrsDrawing}};
