const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const readline = require("node:readline");
const { fileURLToPath, pathToFileURL } = require("node:url");

const marker = "MENTOR-OK";
const files = path.resolve(__dirname, "../../web/practice/files");
const qrFile = path.join(files, "mentor-qr.png");
const pixelFile = path.join(files, "mentor-pixel.png");
const pixelPage = "misc/PixelJihad-master/index.html";
const formatTools = require("./format-tools.cjs");
const offlineViews = require("./offline-views.cjs");
const extraViews = require("./extra-views.cjs");
const textTools = require("./text-tools.cjs");
const {openSample, chromeSource} = require("./chrome-source.cjs");
const loopbackPages = require("./loopback-pages.cjs");
const toolPages = {
    ...loopbackPages.pages,
    ...textTools.pages,
    ...extraViews.pages,
    ...offlineViews.pages,
    ...formatTools.pages,
    qrazybox: "misc/qrazybox-master/index.html",
    pixeljihad: pixelPage,
    "pixeljihad-read": pixelPage,
    "emoji-aes": "zen/emoji-aes-master/index.html",
    "zero-width": "misc/zero-width-web/index.html",
    caesar: "misc/liyou.html",
    "image-lsb": "newUP/ImageLSBViewer/index.html",
    "xml-to-json": "newUP/wb/XML2JSON.html",
    "unicode-codepoints": "zen/svg/Unicode代码转换器.html",
    "brainfuck-visualizer": "up2/bk/BrainfuckVisualizer.html",
    "maze-solver": "misc/MazeSolver/index.html",
};
const cancelled = Symbol("cancelled");

function loadPlaywright() {
    const search = [__dirname];
    if (process.env.APPDATA) search.push(path.join(process.env.APPDATA, "npm"));
    try {
        return require(require.resolve("playwright", { paths: search }));
    } catch (error) {
        if (error.code !== "MODULE_NOT_FOUND") throw error;
        throw new Error("本机未找到可选的 Playwright。请使用已配置它的教学环境运行回放。");
    }
}

async function locate(tool) {
    if (tool === "chrome-source") return openSample();
    if (tool === "cyberchef") {
        for (let port = 48175; port <= 48179; port++) {
            const origin = "http://127.0.0.1:" + port;
            try {
                const response = await fetch(origin + "/.cyberchef-local-status", {
                    redirect: "error", signal: AbortSignal.timeout(1000),
                });
                if (response.ok && await response.text() === "CyberChef local launcher 10.18.8") {
                    return { origin, url: origin + "/CyberChef_v10.18.8.html" };
                }
            } catch {
                // The Windows launcher tries each of the same five loopback ports.
            }
        }
        throw new Error("请先用桌面的 CyberChef 快捷方式启动本机 10.18.8 服务。");
    }
    const roots = [process.env.CTFTOOLS_ROOT, "D:/Program Files/CTFtools_all"];
    if (process.env.ProgramFiles) roots.push(path.join(process.env.ProgramFiles, "CTFtools_all"));
    for (const root of roots.filter(Boolean)) {
        const index = path.resolve(root, "7z.dist", "libdll", toolPages[tool]);
        if (fs.existsSync(index)) {
            if (Object.hasOwn(loopbackPages.pages, tool)) return loopbackPages.openInstalledPage(tool, index);
            return { url: pathToFileURL(index).href, site: tool === "caesar" ? index : path.dirname(index) };
        }
    }
    throw new Error("未找到 " + toolPages[tool] + "。CTFTOOLS_ROOT 应指向本机安装的 CTFtools_all 目录。");
}

function allowed(address, { site, origin, sourceURL }) {
    if (address === sourceURL) return true;
    const url = new URL(address);
    if (url.protocol === "data:" || url.href === "about:blank") return true;
    if (url.protocol === "blob:") return url.origin === (origin || "null");
    if (origin) return url.origin === origin;
    if (url.protocol !== "file:" || url.hostname) return false;
    const rel = path.relative(site, fileURLToPath(url));
    return rel !== ".." && !rel.startsWith(".." + path.sep) && !path.isAbsolute(rel);
}

async function selectSample(page, step, button, purpose, afterImport, file = qrFile) {
    fs.accessSync(file, fs.constants.R_OK);
    let chooser;
    await step("点击“" + button.label + "”", purpose, async () => {
        [chooser] = await Promise.all([page.waitForEvent("filechooser"), button.locator.click()]);
        return chooser.isMultiple() ? "文件选择器允许多选。" : "文件选择器已响应，可选择一张图片。";
    });
    await step("选择 " + path.basename(file), "载入项目里这次要核对的固定图片。", async () => {
        await chooser.setFiles(file);
        return afterImport();
    });
}

async function qrazybox(page, step) {
    await step("点击“新项目”", "从这张图片建立新的二维码矩阵。", async () => {
        await page.locator("#home-new").click();
        return "新项目面板显示“" + await page.locator("#new-btn-import-img").innerText() + "”。";
    });
    await selectSample(page, step, { label: "从图像导入", locator: page.locator("#new-btn-import-img") },
        "进入图像导入流程。", async () => {
            await page.locator("#div-new").waitFor({ state: "hidden" });
            const version = await page.locator("#qr-version").inputValue();
            assert.match(version, /21\s*x\s*21\s*\(ver\.\s*1\)/i);
            return "版本栏显示 " + version + "。";
        });
    await step("点击左栏模式按钮", "切换到解码视图，显示 QR 解码器。", async () => {
        await page.locator("#btn-switch-mode").click();
        await page.locator("#btn-qr-decode").waitFor();
        return "模式按钮显示 " + await page.locator("#btn-switch-mode").innerText() + "。";
    });
    await step("点击“解码”", "从重建的二维码矩阵读取明文。", async () => {
        await page.locator("#btn-qr-decode").click();
        await page.locator("#decode-message").waitFor();
        await page.waitForFunction(value => document.querySelector("#decode-message").value === value, marker);
        return "明文框显示 " + await page.locator("#decode-message").inputValue() + "。";
    });
}

async function pixeljihad(page, step, readMessage = false) {
    const file = readMessage ? pixelFile : qrFile;
    await selectSample(page, step, { label: "Choose File", locator: page.locator("#file") },
        "指定要在 PixelJihad 预览的图片。", async () => {
            const preview = page.locator("#preview");
            await preview.waitFor();
            await page.waitForFunction(() => document.querySelector("#preview").naturalWidth === 290);
            const size = await preview.evaluate(img => [img.naturalWidth, img.naturalHeight]);
            assert.deepEqual(size, [290, 290]);
            const name = await page.locator("#file").evaluate(el => el.files[0].name);
            assert.equal(name, path.basename(file));
            return "图像预览已显示 " + name + "，图像尺寸为 " + size.join(" × ") + " 像素。";
        }, file);
    if (readMessage) {
        await step("查看 Hidden message", "读取图片导入后自动显示的隐藏文字。", async () => {
            const revealed = page.locator("#messageDecoded");
            await revealed.waitFor();
            await revealed.scrollIntoViewIfNeeded();
            const value = (await revealed.innerText()).trim();
            assert.equal(value, marker);
            return "Hidden message 显示 " + value + "。";
        });
    }
}

async function cyberchef(page, step) {
    const input = page.locator("#input-text .cm-content");
    const operation = page.locator("#search-results").getByText("To Hex", { exact: true }).first();
    await step("在 Input 区逐字输入 MENTOR-OK", "准备一段容易逐字核对的九字符文本。", async () => {
        await input.pressSequentially(marker, { delay: 110 });
        const value = (await input.innerText()).trim();
        assert.equal(value, marker);
        return "Input 显示 " + value + "。";
    });
    await step("在 Operations 搜索框逐字输入 To Hex", "找到把输入转换为十六进制字节的操作。", async () => {
        await page.locator("#search").pressSequentially("To Hex", { delay: 100 });
        await operation.waitFor();
        return "候选列表显示 " + await operation.innerText() + "。";
    });
    await step("双击搜索结果 To Hex", "把操作加入 Recipe，再核对 Output 的九个字节。", async () => {
        await operation.dblclick();
        await page.waitForFunction(() => document.querySelector("#output-text .cm-content")
            ?.innerText.trim().toLowerCase() === "4d 45 4e 54 4f 52 2d 4f 4b");
        return "Output 显示 " + (await page.locator("#output-text .cm-content").innerText()).trim() + "。";
    });
}

async function run() {
    const [tool, ...extra] = process.argv.slice(2);
    const replays = {
        qrazybox, pixeljihad, cyberchef, "chrome-source": chromeSource,
        "pixeljihad-read": (page, step) => pixeljihad(page, step, true),
        ...require("./encoding.cjs"), ...require("./file-views.cjs"), ...require("./puzzles.cjs"),
        ...formatTools.lessons, ...offlineViews.lessons, ...extraViews.lessons, ...textTools.lessons,
        ...loopbackPages.lessons,
    };
    if (extra.length || !Object.hasOwn(replays, tool)) {
        throw new Error("用法：node examples/browser-practice/replay.cjs " + Object.keys(replays).join("|"));
    }
    const { chromium } = loadPlaywright();
    const app = await locate(tool);
    const browser = await chromium.launch({
        channel: "chrome", headless: false, handleSIGINT: false,
        args: ["--disable-background-networking", "--no-proxy-server",
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"],
    });
    const terminal = readline.createInterface({ input: process.stdin, output: process.stdout });
    const lines = terminal[Symbol.asyncIterator]();
    let interrupted = false;
    const interrupt = () => {
        interrupted = true;
        process.exitCode = 130;
        terminal.close();
        browser.close().catch(() => {});
    };
    terminal.on("SIGINT", interrupt);
    process.on("SIGINT", interrupt);
    let number = 0;
    async function next() {
        process.stdout.write("按 Enter 执行，Ctrl+C 退出 > ");
        for (;;) {
            const line = await lines.next();
            if (line.done || interrupted) throw cancelled;
            if (line.value === "") return;
            process.stdout.write("请直接按 Enter > ");
        }
    }
    async function step(action, purpose, perform) {
        console.log("\n第 " + (++number) + " 步　" + action + "\n目的：" + purpose);
        await next();
        console.log("观察：" + await perform());
    }
    try {
        const context = await browser.newContext({
            viewport: { width: 1260, height: 800 }, serviceWorkers: "block", acceptDownloads: false,
        });
        await context.route("**/*", route => allowed(route.request().url(), app)
            ? route.continue() : route.abort("blockedbyclient"));
        await context.routeWebSocket("**/*", ws => ws.close());
        const page = await context.newPage();
        page.setDefaultTimeout(25000);
        await step("打开本机 " + tool, "确认窗口属于本轮练习工具。", async () => {
            await page.goto(app.url, { waitUntil: "domcontentloaded" });
            return "页面标题为“" + await page.title() + "”。";
        });
        await replays[tool](page, step);
        console.log("\n练习完成。可保留窗口核对结果，再按 Enter 关闭回放。");
        await next();
    } catch (error) {
        if (error !== cancelled && !interrupted) throw error;
    } finally {
        process.removeListener("SIGINT", interrupt);
        terminal.close();
        await browser.close();
        if (app.close) app.close();
    }
}

run().catch(error => {
    console.error(error.message);
    process.exitCode = 1;
});
