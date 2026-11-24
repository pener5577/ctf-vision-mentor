const assert = require("node:assert/strict");
const sample = require("../../web/practice/files/mentor-extra-views.json");

const pages = {
    "character-details": "zen/svg/分析字符串工具.html",
    "character-lists": "zen/svg/列出字符工具.html",
    "roman-counters": "zen/svg/计数器样式转换器.html",
    "language-subtag": "zen/svg/Language.html",
    "tupper-graph": "zen/svg/图珀的公式工具.html",
    "multi-encoder": "zen/yikouqi/q.html",
    "logo-interpreter": "regex101-proxy-master/jslogo-main/index.html",
    "tadpole-codec": "zen/kd/蝌蚪文加解密.html",
    "text-watermark": "up2/yin1/index.html",
};

async function characterDetails(page, step) {
    const input = page.locator("#in");
    await step("清空顶部框并点一次分析，再填入 letters 字段", "清掉页面自带的示例，准备比较 A 和 Ω。", async () => {
        await input.fill("");
        await page.getByRole("button",{name:"分析上面的文本",exact:true}).click();
        await input.fill(sample.letters);
        assert.equal(await input.inputValue(), sample.letters);
        return "文本框显示 AΩ。";
    });
    await step("点击「分析上面的文本」", "在结果中依次读取两个字母的码点和名称。", async () => {
        await page.getByRole("button", {name: "分析上面的文本", exact:true}).click();
        const names = await page.locator("#out .charNameAndNum").allInnerTexts();
        assert.equal(names.length, 2);
        assert.match(names[0], /U\+0*41\s+LATIN CAPITAL LETTER A/);
        assert.match(names[1], /U\+0*3A9\s+GREEK CAPITAL LETTER OMEGA/);
        return names.map(name => name.replace(/\s+/g," ").trim()).join("，") + "。";
    });
}

async function characterLists(page, step) {
    const left = page.locator("#leftList"), right = page.locator("#rightList");
    await step("在两个比较框分别填入 left 和 right", "用两份都含 B 和中的列表，找出各自独有的字。", async () => {
        await left.fill(sample.left);
        await right.fill(sample.right);
        assert.equal(await left.inputValue(), sample.left);
        assert.equal(await right.inputValue(), sample.right);
        return "左侧显示 AB中，右侧显示 BC中。";
    });
    await step("点击两个列表下的「比较」", "核对左侧独有、双方共有、右侧独有的结果。", async () => {
        await page.getByRole("button", {name:"比较", exact:true}).click();
        const result = [];
        for (const field of ["leftOut","bothOut","rightOut"]) result.push((await page.locator("#"+field).innerText()).trim());
        assert.deepEqual(result, ["A","B 中","C"]);
        return "左侧独有 A，双方共有 B 和中，右侧独有 C。";
    });
}

async function romanCounters(page, step) {
    await step("在数字框输入 numbers 字段", "准备三个可以对照的十进制数。", async () => {
        const numbers=page.locator("#numbers");
        await numbers.fill(sample.numbers);
        assert.equal(await numbers.inputValue(), sample.numbers);
        return "数字框显示 4 9 14。";
    });
    await step("选择大写罗马数字样式，点击「转换」", "依次核对 4、9、14 对应的可见计数符。", async () => {
        const system=page.locator("#system");
        const option=system.locator("option").filter({hasText:"大写罗马"});
        await system.selectOption(await option.getAttribute("value"));
        await page.getByRole("button",{name:"转换", exact:true}).click();
        const output=page.locator("#output .nativeNumber");
        const marks=(await output.allInnerTexts()).map(text=>text.trim());
        assert.deepEqual(marks,["IV.","IX.","XIV."]);
        await output.first().scrollIntoViewIfNeeded();
        return "输出中依次读到 IV.、IX.、XIV.，各项都带列表项末尾的点。";
    });
}

async function languageSubtag(page, step) {
    const input=page.locator("#lookupinput");
    await step("在 Look up 输入框填入 subtag 字段", "查询一个固定的语言文字子标签。", async () => {
        await input.fill(sample.subtag);
        assert.equal(await input.inputValue(), sample.subtag);
        return "Look up 输入框中显示 Latn。";
    });
    await step("点击 Look up", "核对字母标签对应的文字名称。", async () => {
        await page.getByRole("button",{name:"Look up",exact:true}).click();
        const output=page.locator("#out");
        const result=await output.innerText();
        assert.match(result,/Latin/i);
        assert.match(result,/Latn/i);
        return "script codes 结果行中显示 latn 和 latin。";
    });
}

async function tupperGraph(page, step) {
    const number=page.locator("#numTA");
    await step("在 Number 框填入 tupper 并点击 Number to graph，画好后清空数字框", "只保留网格中的图形，准备从网格独立读回整数。", async () => {
        await number.fill(sample.tupper);
        await page.locator('input[value^="Number to graph"]').click();
        await number.fill("");
        await page.locator("#canvas").scrollIntoViewIfNeeded();
        assert.equal(await number.inputValue(), "");
        return "网格左侧出现两列相邻的黑色方格，数字框为空。";
    });
    await step("点击 Graph to number", "从当前网格重新计算整数，核对图形与输入是否对应。", async () => {
        await page.locator('input[value^="Graph to number"]').click();
        const result=(await number.inputValue()).trim();
        assert.equal(result, sample.tupper);
        await number.scrollIntoViewIfNeeded();
        return "数字框重新显示 " + result + "。";
    });
}

async function multiEncoder(page, step) {
    const source=page.locator('textarea[name="EingabeBox"]');
    await step("将 rot13 字段填入 Input / Eingabe", "用一个五字母单词对照不同旋转量的输出。", async () => {
        await source.fill(sample.rot13);
        assert.equal(await source.inputValue(), sample.rot13);
        return "输入框显示 HELLO。";
    });
    await step("点击 Encode，再滚动到 ROT13 输出框", "逐字核对字母表旋转十三位的结果。", async () => {
        await page.locator('input[name="Encode"]').click();
        const output=page.locator('textarea[name="AusgabeBoxRot13"]');
        await output.scrollIntoViewIfNeeded();
        const value=(await output.inputValue()).trim();
        assert.equal(value,"URYYB");
        return "ROT13 结果框显示 URYYB。";
    });
}

async function logoInterpreter(page, step) {
    const command=page.locator("#logo-ta-single-line");
    await step("逐字键入 logo 字段中的指令", "让 Logo 打印 6 乘以 7 的结果。", async () => {
        await command.pressSequentially(sample.logo,{delay:90});
        assert.equal(await command.inputValue(),sample.logo);
        return "命令框显示 print 6 * 7。";
    });
    await step("点击 Run", "在画布的输出文字区核对返回值。", async () => {
        await page.locator("#run").click();
        const output=page.locator("#overlay");
        await page.waitForFunction(()=>document.querySelector("#overlay").innerText.trim()==="42");
        return "Logo 输出区显示 " + (await output.innerText()).trim() + "。";
    });
}

async function tadpoleCodec(page, step) {
    const input=page.locator("#message"), output=page.locator("#output");
    let encoded;
    await step("在上方的原文框逐字键入 tadpole 字段", "观察工具输入时生成的蝌蚪文。", async () => {
        await input.pressSequentially(sample.tadpole,{delay:120});
        encoded=await output.inputValue();
        assert.equal(await input.inputValue(),sample.tadpole);
        assert.ok(encoded.length > 2 && /[^\x00-\x7f]/.test(encoded));
        return "原文框显示 OK，旁边的输出框出现蝌蚪文符号。";
    });
    await step("将上一步生成的符号放入下方的待解码框，按方向键触发刷新", "检查同一份符号能否还原成两个原字符。", async () => {
        const decode=page.locator("#ft_message"), plain=page.locator("#jt_output");
        await decode.fill(encoded);
        await decode.press("ArrowRight");
        assert.equal(await plain.inputValue(),sample.tadpole+" ");
        return "下方的明文框显示 OK，字段实际还带一个末尾空格。";
    });
}

async function textWatermark(page, step) {
    const input=page.locator("#text_embed2"), output=page.locator("#wm_extract");
    await step("将 markedText 字段填入第二部分的待提取文本框", "用练习样本读取预先放入的单字母水印。", async () => {
        await input.fill(sample.markedText);
        assert.equal(await input.inputValue(),sample.markedText);
        return "输入框中肉眼可见的文字是 abcdefg。";
    });
    await step("点击 extract=>", "读取水印结果框。", async () => {
        await page.getByRole("button",{name:"extract=>",exact:true}).click();
        const actual=await output.inputValue();
        assert.equal(actual,"A");
        await output.scrollIntoViewIfNeeded();
        return "水印结果框显示 A。";
    });
}

const lessons={"character-details":characterDetails, "character-lists":characterLists,
    "roman-counters":romanCounters, "language-subtag":languageSubtag, "tupper-graph":tupperGraph,
    "multi-encoder":multiEncoder, "logo-interpreter":logoInterpreter, "tadpole-codec":tadpoleCodec,
    "text-watermark":textWatermark};
module.exports={pages,lessons};
