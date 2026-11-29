'use strict';

// All assets are inline and nonce-protected: the lesson needs no webview file or network access.
function panelHtml(nonce) {
  return `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'nonce-${nonce}'; script-src 'nonce-${nonce}'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>读取 PNG 文件头 · CTF 视觉导师</title>
<style nonce="${nonce}">
* { box-sizing: border-box; }
body {
  --canvas: var(--vscode-editor-background, #10191f);
  --surface: var(--vscode-sideBar-background, #18262d);
  --ink: var(--vscode-editor-foreground, #eff4f1);
  --muted: var(--vscode-descriptionForeground, #afc0c3);
  --edge: var(--vscode-contrastBorder, var(--vscode-panel-border, #34454e));
  --accent: var(--vscode-textLink-foreground, #94ddcf);
  --action: var(--vscode-button-background, #94ddcf);
  --on-action: var(--vscode-button-foreground, #152b2a);
  --hover: var(--vscode-button-hoverBackground, #abe9db);
  --field: var(--vscode-textCodeBlock-background, var(--canvas));
  --focus: var(--vscode-focusBorder, #f2c083);
  --mono: var(--vscode-editor-font-family, Consolas, monospace);
  margin: 0; padding: 0; background: var(--canvas); color: var(--ink);
  font: var(--vscode-font-size, 14px)/1.65 var(--vscode-font-family, system-ui), "Microsoft YaHei UI", sans-serif;
}
body.vscode-dark {
  --canvas: #10191f; --surface: #18262d; --ink: #eff4f1; --muted: #afc0c3; --edge: #34454e;
  --accent: #94ddcf; --action: #94ddcf; --on-action: #152b2a; --hover: #abe9db; --field: #111d24;
  --focus: #f2c083;
}
main { max-width: 680px; margin: auto; padding: clamp(12px, 4vw, 28px); display: grid; gap: 14px; }
header { padding: 2px 2px 5px; }
h1, h2, p, pre { margin: 0; }
h1 { margin: 5px 0; font-size: 1.65em; line-height: 1.3; }
h2 { font-size: 1.15em; line-height: 1.45; overflow-wrap: anywhere; }
.eyebrow, .number, #progress { font-family: var(--mono); font-size: .88em; }
.eyebrow { display: flex; gap: 7px; align-items: center; color: var(--accent); }
.eyebrow::before { content: ""; width: 14px; height: 3px; border-radius: 2px; background: currentColor; }
.intro, .hint, #status { color: var(--muted); }
.card { min-width: 0; border: 1px solid var(--edge); border-radius: 12px; padding: clamp(14px, 3vw, 24px); background: var(--surface); }
.section-head, .step-top { display: flex; align-items: baseline; gap: 9px; flex-wrap: wrap; }
.step-top { justify-content: space-between; color: var(--muted); margin-bottom: 5px; }
.number { color: var(--accent); font-weight: 600; }
#progress { color: var(--ink); border: 1px solid var(--edge); border-radius: 100px; padding: 1px 9px; }
.bytes { background: var(--field); border: 1px solid var(--edge); border-radius: 7px; margin-top: 10px; overflow-x: auto; }
pre { min-height: 6.6em; padding: 9px 12px; line-height: 1.65; font-family: var(--mono); font-size: 1em; white-space: pre; }
.offset { color: var(--muted); }
mark { background: var(--vscode-editor-findMatchHighlightBackground, var(--surface)); color: var(--ink); font-weight: 700; border-bottom: 2px solid var(--accent); }
.controls { margin: 13px 0 8px; display: flex; flex-wrap: wrap; gap: 8px 16px; align-items: center; }
button, input { font: inherit; }
button { min-height: 38px; padding: 6px 14px; border: 1px solid var(--vscode-contrastBorder, transparent); border-radius: 7px; background: var(--action); color: var(--on-action); font-weight: 700; cursor: pointer; }
button:hover:not(:disabled) { background: var(--hover); }
button:disabled { cursor: default; background: var(--canvas); color: var(--muted); border: 1px dashed var(--edge); }
label { display: inline-flex; gap: 7px; align-items: center; min-height: 32px; cursor: pointer; }
input { accent-color: var(--accent); margin: 0; }
label:has(input:disabled) { cursor: default; color: var(--muted); }
.hint { font-size: .92em; }
#status { margin-top: 8px; font-size: .95em; }
#status:not(:empty) { padding-left: 9px; border-left: 2px solid var(--accent); }
:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
#conversation { margin-top: 10px; max-height: 42vh; overflow: auto; padding-right: 3px; overflow-wrap: anywhere; }
.entry { padding: 8px 0; }
.entry + .entry { border-top: 1px solid var(--edge); }
.entry strong { font-size: .93em; color: var(--accent); }
.entry p { margin-top: 2px; }
.entry.check strong { color: var(--ink); }
@media (max-width: 350px) {
  main { gap: 10px; } .controls { gap: 6px 10px; } pre { padding-inline: 7px; }
}
@media (forced-colors: active) {
  .card, .bytes, #progress, button, #status:not(:empty) { border-color: CanvasText; }
  mark { border-bottom: 3px double Highlight; } :focus-visible { outline-color: Highlight; }
}
</style></head><body><main>
<header><p class="eyebrow">CTF 视觉导师 · 编辑器练习</p><h1>读取 PNG 文件头</h1>
<p class="intro">每点一次「下一步」，先在这里看一组字节，再看左侧 Python 文档写入对应的一行。</p></header>
<section class="card" aria-labelledby="sample-title">
  <div class="section-head"><span class="number" aria-hidden="true">01</span><h2 id="sample-title">样本前 29 字节</h2></div>
  <p class="hint">左列是十六进制偏移；下划线标出本步要读的字节。</p>
  <div class="bytes" tabindex="0" role="region" aria-label="十六进制字节"><pre id="bytes"></pre></div>
</section>
<section class="card" aria-labelledby="title">
  <div class="step-top"><span><span class="number" aria-hidden="true">02</span>　当前步骤</span><span id="progress">准备开始</span></div>
  <h2 id="title">先看看样本开头</h2>
  <div class="controls"><button id="next" type="button" disabled>下一步</button>
    <label><input id="ai" type="checkbox" disabled aria-describedby="ai-hint"> 使用编辑器 AI 讲解本步</label></div>
  <p class="hint" id="ai-hint">默认使用本地讲解。勾选后，本步的样本字节和代码会发给编辑器模型，可能消耗 token。</p>
  <p id="status" role="status" aria-live="polite"></p>
</section>
<section class="card" aria-labelledby="log-title">
  <div class="section-head"><span class="number" aria-hidden="true">03</span><h2 id="log-title">导师会话</h2></div>
  <div id="conversation" role="log" aria-labelledby="log-title" aria-live="polite" tabindex="0"></div>
</section></main>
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
   entry.className=message.kind==='check'?'entry check':'entry';
   label.textContent=message.label;text.textContent=message.text;
   entry.append(label,text);log.append(entry);
 }
 if(following)log.scrollTop=log.scrollHeight;
 byId('next').disabled=s.locked;byId('ai').checked=s.ai;byId('ai').disabled=s.busy||!s.aiAvailable;
 const pane=byId('bytes');pane.replaceChildren();
 s.bytes.forEach((b,i)=>{
   if(i%8===0){
     const offset=document.createElement('span');offset.className='offset';offset.textContent=i.toString(16).padStart(2,'0').toUpperCase()+'  ';
     if(i)pane.append(document.createTextNode(String.fromCharCode(10)));pane.append(offset);
   }
   const node=document.createElement(i>=s.range[0]&&i<s.range[1]?'mark':'span');node.textContent=b;pane.append(node,document.createTextNode(' '));
 });
});api.postMessage({type:'ready'});
</script></body></html>`;
}

module.exports = { panelHtml };
