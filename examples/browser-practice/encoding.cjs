const assert = require("node:assert/strict");

const marker = "MENTOR-OK";
const practiceKey = "mentor-practice";

async function typeChecked(step, field, text, instruction, purpose, masked = false) {
    await step(instruction, purpose, async () => {
        await field.pressSequentially(text, { delay: 90 });
        const actual = await field.inputValue();
        assert.equal(actual, text);
        return masked ? "密钥框已填入 " + actual.length + " 个字符。" : "输入框显示 " + actual + "。";
    });
}

async function emojiAes(page, step) {
    const source = page.locator("#message-for-encryption");
    const target = page.locator("#message-for-decryption");
    let ciphertext;
    await typeChecked(step, source, marker, "在加密区的「消息」逐字输入 MENTOR-OK",
        "用练习文件第二行作为明文，最后可以逐字对照。");
    await typeChecked(step, page.locator("#key-for-encryption"), practiceKey, "在加密区的「密钥」输入 mentor-practice",
        "使用公开练习口令，稍后在解密区输入同一串字符。", true);
    await step("点击「加密」", "看原消息框如何显示这一次生成的表情密文。", async () => {
        await page.getByRole("button", { name: "加密", exact: true }).click();
        await page.locator("#encryption-success").waitFor();
        ciphertext = await source.inputValue();
        assert.match(ciphertext, /\p{Extended_Pictographic}/u);
        return "加密区的消息框显示 " + ciphertext + "。";
    });
    await step("把刚生成的整串表情填入解密区「消息」", "保留每个符号的顺序。", async () => {
        await target.fill(ciphertext);
        const actual = await target.inputValue();
        assert.equal(actual, ciphertext);
        return "解密区消息框已收到相同的 " + [...actual].length + " 个 Unicode 码点。";
    });
    await typeChecked(step, page.locator("#key-for-decryption"), practiceKey, "在解密区的「密钥」输入 mentor-practice",
        "用与加密时相同的公开口令还原消息。", true);
    await step("点击「解密」", "将还原的消息与练习文件第二行对照。", async () => {
        await page.getByRole("button", { name: "解密", exact: true }).click();
        await page.locator("#decryption-success").waitFor();
        const actual = await target.inputValue();
        assert.equal(actual, marker);
        return "解密区的消息框显示 " + actual + "。";
    });
}

async function zeroWidth(page, step) {
    const cover = "Practice note";
    const visible = page.getByPlaceholder("Type visible text", { exact: true });
    const hidden = page.getByPlaceholder("Type invisible text (support😆)", { exact: true });
    let encodedText;
    await typeChecked(step, visible, cover, "在 Encode 的可见文本框输入 Practice note",
        "设置读者在屏幕上能看到的文字。");
    await step("在 Encode 的隐藏文本框输入 MENTOR-OK", "观察右侧编码框如何保留可见文字。", async () => {
        await hidden.pressSequentially(marker, { delay: 90 });
        assert.equal(await hidden.inputValue(), marker);
        encodedText = await page.getByPlaceholder("Copy the encoded text here and paste to the decode section below").inputValue();
        const displayed = encodedText.replace(/[\u200B-\u200F\u2060-\u2064\uFEFF]/gu, "");
        assert.equal(displayed, cover);
        assert.ok(encodedText.length > displayed.length);
        return "右侧编码框的可见部分是 " + displayed + "，完整字段还有 " +
            (encodedText.length - displayed.length) + " 个不可见字符。";
    });
    await step("把完整的编码结果填入 Decode 的 Paste the encoded text", "让页面分别显示可见文字和隐藏文字。", async () => {
        await page.getByPlaceholder("Paste the encoded text", { exact: true }).fill(encodedText);
        const visibleResult = await page.getByPlaceholder("Decoded visible text", { exact: true }).inputValue();
        const hiddenResult = await page.getByPlaceholder("Decoded invisible text", { exact: true }).inputValue();
        assert.equal(visibleResult, cover);
        assert.equal(hiddenResult, marker);
        return "Decoded visible text 显示 " + visibleResult + "，Decoded invisible text 显示 " + hiddenResult + "。";
    });
}

async function caesar(page, step) {
    const panel = page.locator("#divCaesar");
    const field = page.locator("#oInput");
    await step("选择「凯撒密码」", "查看这种密码当前使用的位移数。", async () => {
        const choice = page.locator('input[type="radio"][onclick*="divCaesar.style"]');
        await choice.check();
        await panel.waitFor();
        const offset = await panel.locator("#oCaesarOffset").inputValue();
        assert.equal(offset, "1");
        return "「凯撒密码」已选中，面板的位移数为 " + offset + "。";
    });
    await typeChecked(step, field, marker, "在下方「密文框」输入 MENTOR-OK",
        "用包含字母和连字符的已知文本观察移位规则。");
    await step("点击凯撒面板里的「加密」", "看字母向后平移一位时，连字符所在位置是否变化。", async () => {
        await panel.getByRole("button", { name: "加密", exact: true }).click();
        const actual = await field.inputValue();
        assert.equal(actual, "NFOUPS-PL");
        return "密文框显示 " + actual + "，连字符仍在第七个字符的位置。";
    });
    await step("点击同一面板的「解密」", "沿相反方向移位，与起始文字逐字核对。", async () => {
        await panel.getByRole("button", { name: "解密", exact: true }).click();
        const actual = await field.inputValue();
        assert.equal(actual, marker);
        return "密文框恢复为 " + actual + "。";
    });
}

module.exports = { "emoji-aes": emojiAes, "zero-width": zeroWidth, caesar };
