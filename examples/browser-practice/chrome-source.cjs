const assert = require("node:assert/strict");
const {readFile} = require("node:fs/promises");
const http = require("node:http");
const path = require("node:path");

async function openSample() {
    const filename = "mentor-chrome-source.html";
    const body = await readFile(path.resolve(__dirname, "../../web/practice/files", filename));
    const server = http.createServer((request, response) => {
        if (request.method !== "GET" || request.url !== "/" + filename) {
            response.writeHead(404).end();
            return;
        }
        response.writeHead(200, {"Content-Type": "text/html; charset=utf-8"}).end(body);
    });
    await new Promise((resolve, reject) => {
        server.once("error", reject);
        server.listen(0, "127.0.0.1", resolve);
    });
    server.unref();
    const origin = "http://127.0.0.1:" + server.address().port;
    const url = origin + "/" + filename;
    return {origin, url, sourceURL: "view-source:" + url, close: () => server.close()};
}

async function chromeSource(page, step) {
    const original = page.url();
    await step("在普通网页中读取 Visible marker", "找出浏览器实际绘制到页面上的练习文字。", async () => {
        const body = await page.locator("body").innerText();
        assert.match(body, /Visible marker:\s*MENTOR-OK/);
        assert.doesNotMatch(body, /SOURCE-ONLY-42/);
        return "页面显示标题 Mentor Chrome Practice 和标记 MENTOR-OK。";
    });
    await step("在当前地址前加上 view-source: 并进入 Chrome 内置源代码视图", "对照浏览器显示的 HTML，找到普通页面中看不到的注释。", async () => {
        await page.goto("view-source:" + original, {waitUntil: "domcontentloaded"});
        const line = page.locator("td.line-content").filter({hasText:"SOURCE-ONLY-42"});
        const text = (await line.innerText()).trim();
        assert.equal(text, "<!-- SOURCE-ONLY-42 -->");
        return "内置源代码视图用行号列出 HTML，其中一行显示 " + text + "。";
    });
}

module.exports = {openSample, chromeSource};
