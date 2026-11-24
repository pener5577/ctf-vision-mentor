const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const files = path.resolve(__dirname, "../../web/practice/files");

async function brainfuck(page, step) {
    const program = fs.readFileSync(path.join(files, "mentor-letter.bf"), "utf8").trim();
    const source = page.locator("#input-code");
    const input = page.locator("#input");
    const output = page.locator("#output");
    await step("在代码区输入四条指令 " + program, "分别观察增加数值、读取字符和输出字符。", async () => {
        await source.fill(program);
        assert.equal(await source.inputValue(), "+,+.");
        return "代码区显示 " + await source.inputValue() + "。";
    });
    await step("点击代码框右上两个绿色按钮中靠右的单步按钮", "观察第一条加号指令怎样改变第一个存储格。", async () => {
        await page.locator("#step").click();
        const first = (await page.locator(".case").first().innerText()).trim();
        assert.equal(first, "1");
        return "第一个存储格变为 " + first + "。";
    });
    await step("点击红色停止按钮左侧的绿色单步按钮", "逗号指令需要一个输入字符。", async () => {
        await page.locator("#step").click();
        await input.waitFor({state: "visible"});
        return "出现字符输入框，提示为「" + await input.getAttribute("placeholder") + "」。";
    });
    await step("在字符框中输入 @", "用 ASCII 值为 64 的字符建立对照。", async () => {
        await input.fill("@");
        assert.equal(await input.inputValue(), "@");
        return "输入框显示 @。";
    });
    await step("点击字符框旁的发送按钮", "输入覆盖当前存储格，加号再增加一，句点输出对应字符。", async () => {
        await page.locator("#input-submit").click();
        await page.waitForFunction(() => document.querySelector("#output")?.textContent.trim() === "A");
        return "Output 区显示 " + (await output.innerText()).trim() + "。";
    });
}

async function maze(page, step) {
    const grid = fs.readFileSync(path.join(files, "mentor-maze.txt"), "utf8").trim().replace(/\r\n/g, "\n");
    const input = page.locator("#maze-input");
    const solution = page.getByText("ddddssaaaa", {exact: true});
    await step("把 mentor-maze.txt 的五行文本填入「迷宫输入」", "先看 C、E 以及 '#' 墙壁之间那条通路。", async () => {
        await input.fill(grid);
        assert.equal(await input.inputValue(), grid);
        const rows = grid.split("\n");
        assert.equal(rows.length, 5);
        assert.ok(rows.every(row => row.length === 7));
        return "输入框有 5 行，每行 7 格。第二行有起点 C，第四行有终点 E。";
    });
    await step("点击「解决迷宫」", "让工具从起点查找到终点的行走顺序。", async () => {
        await page.getByRole("button", {name: "解决迷宫", exact: true}).click();
        await solution.waitFor();
        return "解决方案显示 " + await solution.innerText() + "。";
    });
    await step("滚动到解决方案", "对照 d、s、a 的默认方向，数出从 C 到 E 的步数。", async () => {
        await solution.scrollIntoViewIfNeeded();
        const moves = (await solution.innerText()).trim();
        assert.equal(moves.length, 10);
        return moves + " 共 10 步，即向右 4 格、向下 2 格、向左 4 格。";
    });
}

module.exports = { "brainfuck-visualizer": brainfuck, "maze-solver": maze };
