const fs = require("node:fs/promises");
const http = require("node:http");
const path = require("node:path");
const assert = require("node:assert/strict");
const sample = require("../../web/practice/files/mentor-browser-inputs.json");

const pages = {
    "regex101-local": "regex101-proxy-master/index.html",
    "watermark-wasm": "regex101-proxy-master/yin2/wasm_text_watermark/text_hidden_watermark.html",
};
const media = {
    ".css": "text/css", ".html": "text/html; charset=utf-8", ".js": "text/javascript",
    ".json": "application/json", ".wasm": "application/wasm", ".png": "image/png",
    ".svg": "image/svg+xml", ".ico": "image/x-icon", ".woff": "font/woff", ".woff2": "font/woff2",
    ".ttf": "font/ttf", ".eot": "application/vnd.ms-fontobject", ".gif": "image/gif",
};

// Both applications need a browser origin for their bundled modules or workers.
// Only the installed page and its own asset paths are served on the loopback interface.
async function openInstalledPage(tool, entry) {
    if (!Object.hasOwn(pages, tool)) throw new Error("Unknown local page");
    const root = await fs.realpath(path.dirname(entry));
    const filename = path.basename(entry);
    const server = http.createServer(async (request, response) => {
        try {
            const pathname = new URL(request.url, "http://127.0.0.1").pathname;
            const index = pathname === "/" || pathname === "/" + filename;
            const regexAsset = tool === "regex101-local" && /^\/static\/(?:assets\/|translations\/)?[\w.-]+$/.test(pathname);
            const wasmAsset = tool === "watermark-wasm" && /^\/pkg\/wasm_text_watermark(?:\.js|_bg\.wasm)$/.test(pathname);
            if (request.method !== "GET" || !(index || regexAsset || wasmAsset)) {
                response.writeHead(404).end();
                return;
            }
            const file = await fs.realpath(path.join(root, index ? filename : pathname.slice(1)));
            const rel = path.relative(root, file);
            const type = media[path.extname(file)];
            if (!type || rel === ".." || rel.startsWith(".." + path.sep) || path.isAbsolute(rel)) {
                response.writeHead(404).end();
                return;
            }
            const bytes = await fs.readFile(file);
            response.writeHead(200, {"Content-Type": type}).end(bytes);
        } catch {
            response.writeHead(404).end();
        }
    });
    await new Promise((resolve, reject) => {
        server.once("error", reject);
        server.listen(0, "127.0.0.1", resolve);
    });
    server.unref();
    const origin = "http://127.0.0.1:" + server.address().port;
    return {origin, url: origin + "/", close: () => server.close()};
}

async function regex101(page, step) {
    const editors = page.locator(".CodeMirror");
    await step("选中 PCRE (PHP)，在 Test string 输入 text 字段", "准备两组各有两位数字的文本。", async () => {
        await page.getByText("PCRE (PHP)", {exact: true}).click();
        await editors.nth(1).click();
        await page.keyboard.insertText(sample.text);
        assert.equal((await editors.nth(1).locator(".CodeMirror-line").innerText()).trim(), sample.text);
        return "Test string 显示 A12 B34。";
    });
    await step("在 Regular expression 输入 pattern 字段", "用两位连续数字的表达式核对两处匹配及其位置。", async () => {
        await editors.first().click();
        await page.keyboard.insertText(sample.pattern);
        await page.waitForFunction(() => document.body.innerText.includes("2 matches"));
        const displayed = (await page.locator("body").innerText()).replace(/\s+/g, " ");
        assert.match(displayed, /Match 1 Full match 1-3 12 Match 2 Full match 5-7 34/);
        return "显示 2 matches。Match information 把 12 列在 1–3，把 34 列在 5–7。";
    });
}

async function wasmWatermark(page, step) {
    let markedText;
    await step("依次填入 password、watermark 和 cover 的公开练习字段", "使用固定文字和口令，方便在同一页面核对提取结果。", async () => {
        await page.locator("#password").fill(sample.password);
        await page.locator("#wm").fill(sample.watermark);
        await page.locator("#baseText").fill(sample.cover);
        assert.equal(await page.locator("#wm").inputValue(), sample.watermark);
        assert.equal(await page.locator("#baseText").inputValue(), sample.cover);
        return "水印框显示 OK，掩护明文中有三句 Public practice note.。";
    });
    await step("点击 embed=>", "取得页面实际生成的带水印文本。", async () => {
        await page.locator("#embedBtn").click();
        await page.waitForFunction(() => document.querySelector("#newText").value.length > 0);
        markedText = await page.locator("#newText").inputValue();
        assert.ok(markedText.length > sample.cover.length);
        return "嵌入结果仍显示三句掩护明文，输出字段比原文字段多 " + (markedText.length - sample.cover.length) + " 个 UTF-16 码元。";
    });
    await step("将嵌入结果放到下方提取框，再点击 extract=>", "用同一公开口令读取练习水印。", async () => {
        await page.locator("#text_embed2").fill(markedText);
        await page.locator("#extractBtn").click();
        const output = page.locator("#wm_extract");
        assert.equal(await output.inputValue(), sample.watermark);
        await output.scrollIntoViewIfNeeded();
        return "解出的密文框显示 OK。";
    });
}

const lessons = {"regex101-local": regex101, "watermark-wasm": wasmWatermark};
module.exports = {pages, lessons, openInstalledPage};
