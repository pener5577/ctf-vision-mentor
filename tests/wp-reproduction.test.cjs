const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { setImmediate: settle } = require('node:timers/promises');

const web = name => fs.readFileSync(path.join(__dirname, '..', 'web', name), 'utf8');
function response(mode, demo = '') {
  return { version: 1, mode, title: '练习', steps: [1, 2].map(n => ({
    id: 's' + n, tool: '文本编辑器', goal: '核对 ' + n, actions: ['观察当前字符'], inputs: ['样本'],
    expected: [], evidence: [], confidence: 'inferred',
    source: { kind: mode === 'challenge' ? 'challenge' : 'wp', quote: '<img src=x>', line: 2 * n },
    ...(demo ? { demo } : {}),
  })) };
}
function fixture() {
  class Node extends EventTarget {
    constructor() { super(); this.value = ''; this.textContent = ''; this.children = []; }
    append(...items) { this.children.push(...items); }
    replaceChildren(...items) { this.children = items; }
    setAttribute(k,v) { this[k] = v; }
    removeAttribute(k) { delete this[k]; }
    querySelector() { return this; }
    closest() { return this; }
    get lastElementChild() { return this; }
    classList = { add() {}, remove() {}, toggle() {} };
    click() { this.dispatchEvent(new Event('click')); }
    focus() { this.focused = true; }
  }
  const nodes = new Map([...web('index.html').matchAll(/\bid="([^"]+)"/g)].map(m => [m[1], new Node()]));
  const get = id => nodes.get(id);
  const doc = Object.assign(new EventTarget(), { getElementById: get, createElement: () => new Node(), querySelectorAll: () => [] });
  const win = Object.assign(new EventTarget(), { matchMedia: () => ({matches: false}), confirm: () => false });
  const calls = [], blobs = [];
  let responder = (data) => ({ok: true, json: async () => response(data.mode)});
  const ctx = vm.createContext({ window: win, document: doc, Event, TypeError, SyntaxError, TextDecoder, TextEncoder, Blob,
    URL: {createObjectURL: blob => { blobs.push(blob); return 'blob:local'; }, revokeObjectURL() {}},
    setTimeout() {}, navigator: {}, ImageInspector: class {clear(){} allowedActions(){return [];}},
    fetch: async (url, args) => {
      if (url === '/api/status') return new Promise(() => {}); // pre-existing page load
      const data = JSON.parse(args.body);
      calls.push({url, data, redirect: args.redirect});
      return responder(data);
    } });
  for (const name of ['app.js','plan.js']) vm.runInContext(web(name), ctx);
  const write = (id, value) => { get(id).value = value; get(id).dispatchEvent(new Event('input')); };
  return {get, win, write, calls, blobs, setResponse(fn) {responder = fn;},
    click: id => get(id).click(), run: code => vm.runInContext(code, ctx)};
}
test('pasting/file selection/read-only rendering never upload; explicit conversion only posts text and mode to the local parser', async () => {
  const a = fixture(), src = '# 复盘\n<img src=x>\n读取样本';
  a.click('entry-wp');
  const file = a.get('plan-file'), bytes = new TextEncoder().encode(src);
  file.files = [{name: '笔记.md', size: bytes.length, arrayBuffer: async () => bytes.buffer}];
  file.dispatchEvent(new Event('change')); await settle();
  assert.equal(a.get('plan-text').value, src);
  assert.equal(a.calls.length, 0);
  a.click('plan-build'); await settle();
  assert.deepEqual(a.calls, [{url:'/api/plan', data:{mode:'wp_reproduction',text:src}, redirect:'error'}]);
  assert.equal(a.get('plan-goal').textContent, '核对 1');
  assert.equal(a.get('plan-state').textContent, '待现场确认');
  assert.equal(a.get('plan-original').textContent, src);
  assert.equal(a.get('plan-quote').textContent, '<img src=x>');
  assert.equal(a.get('plan-quote').children.length, 0);
  a.click('plan-next');
  assert.equal(a.get('plan-goal').textContent, '核对 1');
  assert.match(a.get('plan-error').textContent, /实际看到/);
  a.write('plan-note','实际看到 A'); a.click('plan-next');
  assert.equal(a.get('plan-goal').textContent, '核对 2');
  assert.equal(a.get('plan-state').textContent, '待现场确认');
  a.click('plan-back'); assert.equal(a.get('plan-note').value,'实际看到 A');
  a.click('plan-export'); a.click('plan-saved');
  const exported = JSON.parse(await a.blobs[0].text());
  assert.equal(exported.sourceText,src);
  assert.deepEqual(exported.observations[0],{step:'s1', confirmed:true, text:'实际看到 A'});
  assert.equal(a.calls.length,1);
});
test('entry switch protects unsaved visual rounds, and retains per-entry text and progress', async () => {
  const a = fixture();
  a.write('plan-text','PNG 宽度'); a.click('plan-build'); await settle();
  a.write('plan-note','草稿');
  a.run("appendTurn('上下文', '回复', '截图'); updateControls()");
  const prompts = []; a.win.confirm = msg => {prompts.push(msg); return false;};
  a.click('entry-wp');
  assert.match(prompts[0], /尚未确认保存/);
  assert.equal(a.run('wpRounds.length'),1);
  assert.equal(a.get('entry-challenge')['aria-pressed'],'true');
  a.win.confirm = () => true; a.click('entry-wp');
  assert.equal(a.run('wpRounds.length'),0);
  assert.equal(a.get('plan-text').value,'');
  a.click('entry-challenge');
  assert.equal(a.get('plan-text').value,'PNG 宽度');
  assert.equal(a.get('plan-note').value,'草稿');
});

test('Markdown is a readable report, not a backup: imported markup stays indented and unfinished steps stay unconfirmed', async () => {
  const a = fixture(), marker = 'MATERIAL-BOUNDARY';
  const sample = marker + '\r\n~~~\r\n![image](https://invalid.test/img)\r<img src=x>\u2028# heading\u2029[ref]: https://invalid.test';
  a.click('entry-wp'); a.write('plan-text','private draft not in report');
  assert.equal(a.get('plan-report').disabled,true);
  a.click('plan-report'); assert.equal(a.blobs.length,0);
  a.setResponse(() => ({ok:true, json:async()=> {
    const r = response('wp_reproduction');
    r.title = sample;
    Object.assign(r.steps[0], {goal:sample,tool:sample,actions:[sample],inputs:[sample],expected:[sample],evidence:[sample]});
    r.steps[0].source.quote = sample;
    return r;
  }}));
  a.click('plan-build'); await settle();
  a.write('plan-note',sample + '\n现场 32×16'); a.click('plan-next');
  a.click('plan-report');
  assert.equal(a.blobs[0].type, 'text/markdown;charset=utf-8');
  const report = await a.blobs[0].text();
  assert.match(report,/原文引文（参考 WP，第 2 行）/);
  assert.match(report,/参考预期（不是实测）/);
  assert.match(report,/第 1 步[\s\S]+核对状态：已确认个人读数[\s\S]+现场 32×16/);
  assert.match(report,/第 2 步[\s\S]+核对状态：待现场确认[\s\S]+我的现场读数\n\n    待现场确认/);
  assert.doesNotMatch(report,/private draft|\r|\u2028|\u2029/);
  const marked = report.split('\n').filter(line => /MATERIAL-BOUNDARY|~~~|invalid\.test|src=x|# heading/.test(line));
  assert.ok(marked.length > 20 && marked.every(line => line.startsWith('    ')));
  assert.equal(a.get('plan-saved').hidden,true);
  const dirty = () => !a.win.dispatchEvent(new Event('beforeunload',{cancelable:true}));
  assert.equal(dirty(),true);
  a.write('plan-text','new draft');
  assert.equal(a.get('plan-report').disabled,true);
  a.click('plan-report'); assert.equal(a.blobs.length,1);
  a.click('plan-export'); a.click('plan-saved'); assert.equal(dirty(),false);
  assert.equal(a.calls.length,1);
});
test('bounds and malformed plans surface errors; stale requests and prior demo cannot overwrite new observations', async () => {
  const a = fixture();
  a.click('plan-build'); assert.match(a.get('plan-error').textContent,/非空/);
  a.write('plan-text','图'.repeat(66667)); a.click('plan-build');
  assert.match(a.get('plan-error').textContent,/200,000/); assert.equal(a.calls.length,0);
  let finish;
  a.setResponse(() => new Promise(resolve => {finish=resolve;}));
  a.write('plan-text','old'); a.click('plan-build');
  a.write('plan-text','new');
  finish({ok:true, json:async()=>response('challenge')}); await settle();
  assert.equal(a.get('plan-result').hidden,true); assert.equal(a.get('plan-text').value,'new');
  a.setResponse(() => ({ok:true, json:async()=>({steps:[{}]})}));
  a.click('plan-build'); await settle();
  assert.match(a.get('plan-error').textContent,/有效的工具步骤/);
  let sink;
  a.win.MentorPlanDemo = { mount(slot, step, show) {sink=show; return () => {}; } };
  a.setResponse(() => ({ok:true, json:async()=>response('challenge','png')}));
  a.click('plan-build'); await settle();
  const oldSink=sink;
  oldSink('工具实际读数'); assert.equal(a.get('plan-note').value,'工具实际读数');
  assert.equal(a.get('plan-state').textContent,'待现场确认');
  a.click('plan-next'); oldSink('过时'); assert.equal(a.get('plan-note').value,'');
});

test('only known observation templates can fill a chat draft; nothing is sent or silently overwritten', async () => {
  const a = fixture();
  a.write('plan-text', '私有原文不得带入模型');
  a.setResponse(() => ({ok:true, json:async()=>response('challenge','png_dimensions')}));
  a.click('plan-build'); await settle();
  assert.equal(a.get('plan-coach-link').hidden, false);
  a.write('plan-note', '私有实测也不得带入模型');
  a.write('question', '保留这份草稿');
  a.click('plan-to-coach'); assert.equal(a.get('question').value,'保留这份草稿');
  a.win.confirm = () => true;
  a.click('plan-to-coach');
  assert.match(a.get('question').value,/PNG/); assert.doesNotMatch(a.get('question').value,/私有/);
  assert.equal(a.get('question').focused,true);
  assert.equal(a.calls.length,1);
  a.write('plan-text', '未知步骤');
  a.setResponse(() => ({ok:true, json:async()=>response('challenge','nonexistent')}));
  a.click('plan-build'); await settle();
  assert.equal(a.get('plan-coach-link').hidden,true);
  a.write('question', '不变'); a.click('plan-to-coach'); assert.equal(a.get('question').value,'不变');
});
