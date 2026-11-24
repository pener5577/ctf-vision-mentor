'use strict';

const vscode = require('vscode');
const { randomBytes } = require('crypto');
const fs = require('fs/promises');

const fixture = Buffer.from('89504e470d0a1a0a0000000d4948445200000020000000100802000000', 'hex');
const signature = Buffer.from('89504e470d0a1a0a', 'hex');
function createSteps(sample) {
  const hex = sample.toString('hex');
  const width = sample.readUInt32BE(16);
  const height = sample.readUInt32BE(20);
  const field = offset => Array.from(sample.subarray(offset, offset + 4),
    byte => byte.toString(16).toUpperCase().padStart(2, '0')).join(' ');
  return [
    {
      title: '把样本头放进编辑器', range: [0, 29],
      reason: '先把屏幕上的 29 个字节原样放进变量。后面的每个判断都能回到同一份样本核对。',
      code: "header = bytes.fromhex('" + hex + "')",
      check: '看左边的第一行。字符串以 89504e47 开头，对应右边样本偏移 00 至 03。'
    },
    {
      title: '核对八字节签名', range: [0, 8],
      reason: '开头出现 PNG 三个字母只能提供线索。比较完整的 8 字节签名，可以确认这个前缀符合 PNG 格式。',
      code: "is_png = header[:8] == bytes.fromhex('89504e470d0a1a0a')",
      check: '对照高亮的八个字节。本样本的比较结果应为 True。'
    },
    {
      title: '读取第一个数据块的长度', range: [8, 12],
      reason: '签名后的四字节按大端序记录数据区长度。先读长度，后面才知道去哪里找图像字段。',
      code: "chunk_length = int.from_bytes(header[8:12], 'big')",
      check: '这里的 00 00 00 0D 表示数据区长 13 字节。'
    },
    {
      title: '辨认数据块类型', range: [12, 16],
      reason: '长度后四字节写的是块名。确认它是 IHDR，才能把随后八个字节解释成宽度和高度。',
      code: "chunk_type = header[12:16].decode('ascii')",
      check: '49 48 44 52 对应大写 IHDR。'
    },
    {
      title: '从 IHDR 读出宽度', range: [16, 20],
      reason: 'IHDR 数据区的头四个字节是宽度。按大端序读取这四个字节，再把结果和画面中的末字节核对。',
      code: "width = int.from_bytes(header[16:20], 'big')",
      check: field(16) + ' 对应十进制 ' + width + '。'
    },
    {
      title: '读取紧接着的高度', range: [20, 24],
      reason: '宽度已占四个字节，从下一个偏移读同样宽的字段，就能取得高度。',
      code: "height = int.from_bytes(header[20:24], 'big')",
      check: field(20) + ' 对应十进制 ' + height + '。'
    },
    {
      title: '写出便于核对的输出', range: [0, 24],
      reason: '最后把签名判断、块名、块长度和尺寸排到同一行，便于与样本逐项核对。',
      code: "print(is_png, chunk_type, chunk_length, f'{width} × {height}')",
      check: '这段 Python 的预期输出为 True IHDR 13 ' + width + ' × ' + height + '。左边保留着你可以自己检查或运行的七行代码。'
    }
  ];
}

async function readPngHeader(uri) {
  if (!uri || uri.scheme !== 'file') throw new Error('请选择本机的 PNG 文件。');
  if (!(await fs.lstat(uri.fsPath)).isFile()) throw new Error('请选择本地普通文件。');
  const handle = await fs.open(uri.fsPath, 'r');
  const bytes = Buffer.alloc(29);
  try {
    if (!(await handle.stat()).isFile()) throw new Error('请选择本地普通文件。');
    let count = 0;
    while (count < bytes.length) {
      const { bytesRead } = await handle.read(bytes, count, bytes.length - count, count);
      if (!bytesRead) throw new Error('文件不足 29 字节，无法读取完整的 IHDR 数据区。');
      count += bytesRead;
    }
  } finally {
    await handle.close();
  }
  if (!bytes.subarray(0, 8).equals(signature)) throw new Error('文件开头与 PNG 八字节签名不符。');
  if (bytes.readUInt32BE(8) !== 13 || !bytes.subarray(12, 16).equals(Buffer.from('IHDR'))) {
    throw new Error('PNG 签名后的首个数据块应为长度 13 的 IHDR。');
  }
  const width = bytes.readUInt32BE(16);
  const height = bytes.readUInt32BE(20);
  if (!width || !height || width > 0x7fffffff || height > 0x7fffffff) throw new Error('IHDR 的宽高超出 PNG 允许的范围。');
  const depths = { 0: [1, 2, 4, 8, 16], 2: [8, 16], 3: [1, 2, 4, 8], 4: [8, 16], 6: [8, 16] };
  if (!depths[bytes[25]]?.includes(bytes[24]) || bytes[26] !== 0 || bytes[27] !== 0 || bytes[28] > 1) {
    throw new Error('IHDR 里的颜色类型、位深或编码参数不符合 PNG 文件头格式。');
  }
  return bytes;
}
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

function panelHtml(nonce) {
  return `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'nonce-${nonce}'; script-src 'nonce-${nonce}'">
<style nonce="${nonce}">
body{font:var(--vscode-font-size)/1.65 var(--vscode-font-family);color:var(--vscode-foreground);padding:14px 18px;max-width:670px;margin:auto}h1{font-size:1.4rem}h2{font-size:1.12rem;margin:.6em 0}p{margin:8px 0 14px}fieldset{margin:12px 0;padding:12px;border:1px solid var(--vscode-panel-border)}legend,small{color:var(--vscode-descriptionForeground)}pre{font-family:var(--vscode-editor-font-family);line-height:1.8;margin:0;white-space:pre-wrap}mark{background:var(--vscode-editor-findMatchHighlightBackground);color:var(--vscode-editor-foreground);outline:1px solid var(--vscode-focusBorder)}button{border:0;background:var(--vscode-button-background);color:var(--vscode-button-foreground);padding:6px 18px;cursor:pointer;font:inherit}button:disabled{opacity:.55;cursor:default}label{display:block;margin:12px 0}button:focus-visible,input:focus-visible{outline:2px solid var(--vscode-focusBorder)}#status{color:var(--vscode-descriptionForeground)}
#conversation{max-height:42vh;overflow:auto;padding:0 10px;border-left:2px solid var(--vscode-panel-border)}#conversation p{margin:3px 0 12px}#conversation strong{font-size:.9em}
</style></head><body>
<h1>读取 PNG 文件头</h1><p>左侧是本次练习的 Python 文档。点一次「下一步」，看一处证据，写一行代码。</p>
<fieldset><legend>样本前 29 字节 · 十六进制偏移</legend><pre id="bytes"></pre></fieldset>
<small id="progress"></small><h2 id="title"></h2>
<label><input id="ai" type="checkbox"> 使用编辑器 AI 讲解本步</label>
<button id="next" disabled>下一步</button><p id="status" role="status" aria-live="polite"></p>
<div id="conversation" role="log" aria-label="导师会话" aria-live="polite" tabindex="0"></div>
<script nonce="${nonce}">
const api=acquireVsCodeApi(), byId=id=>document.getElementById(id);
byId('next').onclick=()=>{byId('next').disabled=true;api.postMessage({type:'next'});};
byId('ai').onchange=()=>api.postMessage({type:'ai',value:byId('ai').checked});
window.addEventListener('message',event=>{
 const s=event.data;
 for(const field of ['progress','title','status'])byId(field).textContent=s[field];
 const log=byId('conversation');
 const following=log.scrollHeight-log.scrollTop-log.clientHeight<12;
 for(const message of s.messages.slice(log.childElementCount)){
   const entry=document.createElement('div'),label=document.createElement('strong'),text=document.createElement('p');
   label.textContent=message.label;text.textContent=message.text;
   entry.append(label,text);log.append(entry);
 }
 if(following)log.scrollTop=log.scrollHeight;
 byId('next').disabled=s.locked;byId('ai').checked=s.ai;byId('ai').disabled=s.busy||!s.aiAvailable;
 const pane=byId('bytes');pane.replaceChildren();
 s.bytes.forEach((b,i)=>{if(i%8===0)pane.append(document.createTextNode((i?String.fromCharCode(10):'')+i.toString(16).padStart(2,'0').toUpperCase()+'  '));
 const node=document.createElement(i>=s.range[0]&&i<s.range[1]?'mark':'span');node.textContent=b;pane.append(node,document.createTextNode(' '));});
});api.postMessage({type:'ready'});
</script></body></html>`;
}

function activate(context) {
  let current;
  let opening;
  const highlight = vscode.window.createTextEditorDecorationType({
    isWholeLine: true, backgroundColor: new vscode.ThemeColor('editor.wordHighlightBackground')
  });
  const aiAvailable = Boolean(vscode.lm && vscode.lm.selectChatModels && vscode.LanguageModelChatMessage);

  function show(s) {
    if (s !== current) return;
    const lesson = s.steps[s.shown];
    s.panel.webview.postMessage({
      title: lesson ? lesson.title : '先看看样本开头',
      messages: s.messages,
      range: lesson ? lesson.range : [0, 0],
      bytes: Array.from(s.sample, b => b.toString(16).padStart(2, '0').toUpperCase()),
      progress: s.shown < 0 ? '准备开始 · 共 7 步' : '第 ' + (s.shown + 1) + ' / 7 步',
      status: s.status, locked: s.busy || s.closed || s.step === s.steps.length,
      ai: s.ai, aiAvailable, busy: s.busy
    });
  }

  async function aiExplanation(s, lesson) {
    const source = new vscode.CancellationTokenSource();
    s.cancellation = source;
    let timer;
    try {
      const request = async () => {
        const [model] = await vscode.lm.selectChatModels({});
        if (!model) throw new Error('unavailable');
        const prompt = [
          '你正在用中文教一个人阅读 PNG 样本。用至多两句说明下面一个动作依据的可见字节，以及这次操作能验证什么。只说明本步，不提前透露其他步骤。不要声称已执行程序。',
          '字节（十六进制）：' + s.sample.subarray(...lesson.range).toString('hex'),
          '本步：' + lesson.title, '动作：' + lesson.code, '已核对的参考：' + lesson.reason
        ].join(String.fromCharCode(10));
        const response = await model.sendRequest([vscode.LanguageModelChatMessage.User(prompt)], {}, source.token);
        let text = '';
        for await (const fragment of response.text) {
          text += fragment;
          if (text.length > 500) break;
        }
        if (!text.trim()) throw new Error('missing explanation');
        return text.trim().slice(0, 500);
      };
      return await Promise.race([request(), new Promise((_, reject) => {
        timer = setTimeout(() => reject(new Error('timeout')), 20000);
      })]);
    } finally {
      clearTimeout(timer);
      source.cancel();
      source.dispose();
      s.cancellation = undefined;
    }
  }

  async function start(sample = fixture) {
    if (current) {
      current.panel.reveal(vscode.ViewColumn.Two);
      return;
    }
    if (opening) return opening;
    opening = (async () => {
      const doc = await vscode.workspace.openTextDocument({ language: 'python', content: '' });
      await vscode.window.showTextDocument(doc, { viewColumn: vscode.ViewColumn.One, preview: false });
      const panel = vscode.window.createWebviewPanel('ctfMentor.lesson', 'CTF 导师 · 文件分析',
        vscode.ViewColumn.Two, { enableScripts: true, retainContextWhenHidden: true, localResourceRoots: [] });
      const s = { doc, panel, sample, steps: createSteps(sample), step: 0, shown: -1, expected: '', busy: false, closed: false, ai: false,
        messages: [{ kind: 'explanation', label: '开题', text: '已取得样本开头的 29 个字节。先核对文件签名和首个数据块，再从块内读取宽度和高度。' }],
        status: aiAvailable ? '本地示范。勾选后可由编辑器的模型讲解每一步。' : '本地示范 · 当前编辑器未提供 AI 讲解接口。' };
      current = s;
      panel.onDidDispose(() => { if (current === s) current = undefined; s.cancellation?.cancel(); });
      panel.webview.onDidReceiveMessage(msg => {
        if (!msg || current !== s) return;
        if (msg.type === 'ready') show(s);
        if (msg.type === 'next') void next();
        if (msg.type === 'ai' && !s.busy && aiAvailable) {
          s.ai = msg.value === true;
          s.status = s.ai ? '下一步使用编辑器模型解释当前样本。' : '本地示范';
          show(s);
        }
      });
      panel.webview.html = panelHtml(randomBytes(16).toString('hex'));
      show(s);
    })();
    try { await opening; } finally { opening = undefined; }
  }

  async function openPng(uri) {
    if (!uri) {
      const selection = await vscode.window.showOpenDialog({ canSelectMany: false,
        filters: { 'PNG 图像': ['png'] }, openLabel: '分析前 29 字节' });
      uri = selection?.[0];
      if (!uri) return false;
    }
    let sample;
    try { sample = await readPngHeader(uri); }
    catch (error) {
      void vscode.window.showWarningMessage('CTF 视觉导师：' + error.message);
      return false;
    }
    if (opening) await opening;
    if (current?.busy) {
      void vscode.window.showInformationMessage('这一行还在写入，请等本步完成后再换样本。');
      return false;
    }
    if (current) {
      const previous = current;
      current = undefined;
      previous.panel.dispose();
    }
    await start(sample);
    return true;
  }

  async function next() {
    const s = current;
    if (!s) return start();
    if (s.busy || s.closed || s.step >= s.steps.length) return;
    const lesson = s.steps[s.step];
    s.busy = true;
    const guard = () => {
      if (s !== current || s.doc.isClosed || !s.doc.isUntitled) throw new Error('练习标签页已关闭或已保存。关闭导师面板并重新开始即可创建新练习。');
      if (s.doc.getText() !== s.expected) throw new Error('检测到你手动修改了练习。为保留修改，演示已暂停。关闭导师面板后可重新开始。');
    };
    try {
      guard();
      s.shown = s.step;
      let explanation = lesson.reason;
      s.status = s.ai ? '正在向编辑器模型请求本步讲解…' : '本地示范 · 先看高亮字节';
      show(s);
      let source = '本地示范';
      if (s.ai) {
        try { explanation = await aiExplanation(s, lesson); source = '编辑器 AI'; }
        catch { source = '模型暂不可用，已采用本地示范'; }
      }
      guard();
      s.messages.push({ kind: 'explanation', label: '第 ' + (s.step + 1) + ' 行 · ' + source + ' · ' + lesson.title, text: explanation });
      s.status = source + ' · 即将在左边写入本步代码';
      show(s);
      await wait(550);
      guard();
      const editor = await vscode.window.showTextDocument(s.doc, {
        viewColumn: vscode.ViewColumn.One, preserveFocus: true, preview: false
      });
      const lineStart = s.doc.positionAt(s.expected.length);
      // Only this newly created untitled document and the current vetted line are writable.
      // Keep its existing end-of-line convention in the optimistic edit guards on Windows.
      const eol = s.doc.eol === vscode.EndOfLine.CRLF ? String.fromCharCode(13, 10) : String.fromCharCode(10);
      const fragments = lesson.code.match(/.{1,5}/gu);
      fragments.push(eol);
      for (const [i, fragment] of fragments.entries()) {
        guard();
        const end = s.doc.positionAt(s.expected.length);
        const applied = await editor.edit(builder => builder.insert(end, fragment), {
          undoStopBefore: i === 0, undoStopAfter: i === fragments.length - 1
        });
        if (!applied) throw new Error('编辑器未接受这次写入。已暂停以保留当前内容。');
        s.expected += fragment;
        const cursor = s.doc.positionAt(s.expected.length);
        editor.selection = new vscode.Selection(cursor, cursor);
        editor.revealRange(new vscode.Range(lineStart, cursor));
        editor.setDecorations(highlight, [new vscode.Range(lineStart, lineStart)]);
        if (i < fragments.length - 1) await wait(48);
      }
      guard();
      s.step++;
      s.messages.push({ kind: 'check', label: '第 ' + s.step + ' 行 · 写入核验',
        text: '已核对编辑器中的代码与本步一致。' + lesson.check });
      s.status = source + (s.step === s.steps.length ? ' · 演示完成' : ' · 已写入一行。等你点下一步。');
    } catch (error) {
      s.closed = true;
      s.status = error.message;
    } finally {
      s.busy = false;
      show(s);
    }
  }

  context.subscriptions.push(highlight, vscode.commands.registerCommand('ctfMentor.start', () => start()),
    vscode.commands.registerCommand('ctfMentor.openPng', openPng),
    vscode.commands.registerCommand('ctfMentor.next', next),
    vscode.workspace.onDidCloseTextDocument(doc => {
      if (current?.doc !== doc) return;
      current.closed = true;
      current.status = '练习文档已关闭。关闭导师面板后可重新开始。';
      current.cancellation?.cancel();
      show(current);
    }), { dispose() { current?.panel.dispose(); } });
  return { start: () => start(), openPng, next, state() {
    return current && { step: current.step, total: current.steps.length, uri: current.doc.uri.toString(),
      text: current.doc.getText(), explanation: current.messages.findLast(message => message.kind === 'explanation').text,
      busy: current.busy, status: current.status };
  } };
}

module.exports = { activate };
