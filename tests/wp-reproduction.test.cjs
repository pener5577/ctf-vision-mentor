const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { setImmediate: settle } = require('node:timers/promises');

const web = name => fs.readFileSync(path.join(__dirname, '..', 'web', name), 'utf8');
function response(mode, demo = '') {
  return { version: 1, mode, title: '练习', steps: [1, 2].map(n => ({
    id: 'step-' + n, tool: '文本编辑器', goal: '核对 ' + n, actions: ['观察当前字符'], inputs: ['样本'],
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
  const win = Object.assign(new EventTarget(), { matchMedia: () => ({matches: false}), confirm: () => false,
    MentorCaptureRegion: require('../web/capture-region.js') });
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
  for (const name of ['layout-crop.js','app.js','plan.js']) vm.runInContext(web(name), ctx);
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
  assert.deepEqual(exported.observations[0],{step:'step-1', confirmed:true, text:'实际看到 A'});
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

function selectBackup(a, string, options = {}) {
  const bytes = new TextEncoder().encode(string);
  const file = a.get('plan-restore-file');
  file.files = [{name:'备份.json', size:bytes.byteLength, arrayBuffer: async () => bytes.buffer, ...options}];
  file.dispatchEvent(new Event('change'));
}
async function restore(a, data, options) {
  selectBackup(a, JSON.stringify(data), options);
  a.click('plan-restore'); await settle();
}
function readNotes(a) {
  a.click('plan-export');
  return a.blobs.at(-1).text().then(JSON.parse);
}
async function sampleBackup(mode = 'challenge') {
  const original = fixture();
  if (mode !== 'challenge') original.click('entry-wp');
  original.write('plan-text','# 两项观察\n<img src=x>\n记录\n第二条');
  original.click('plan-build'); await settle();
  original.write('plan-note','第一步的实测'); original.click('plan-next');
  original.write('plan-note','第二条未确认的观察 <img src=bad>');
  original.click('plan-back');
  return readNotes(original);
}
test('round trip restores both entries and the saved cursor without sending private notes or trusting imported controls', async () => {
  for (const mode of ['challenge','wp_reproduction']) {
    const a = fixture(), data = await sampleBackup(mode);
    if (mode !== 'challenge') a.click('entry-wp');
    a.write('question','保留截图区草稿');
    if (mode === 'wp_reproduction') a.run("appendTurn('上下文', '回复', '图片'); updateControls()");
    selectBackup(a, JSON.stringify(data)); assert.equal(a.calls.length,0);
    a.click('plan-restore'); await settle();
    assert.match(a.get('plan-status').textContent,/已从备份恢复/);
    assert.equal(a.get('plan-note').value,'第一步的实测');
    assert.match(a.get('plan-state').textContent,/已记录/);
    assert.equal(a.get('plan-counter').textContent,'练习 · 1 / 2');
    assert.deepEqual(await readNotes(a),data);
    assert.deepEqual(a.calls,[{url:'/api/plan',data:{mode,text:data.sourceText},redirect:'error'}]);
    assert.equal(a.get('question').value,'保留截图区草稿'); assert.equal(a.run('wpRounds.length'),mode === 'wp_reproduction' ? 1 : 0);
    // Restoring a plan must not clear the separate screenshot workspace's unsaved guard.
    assert.equal(a.win.dispatchEvent(new Event('beforeunload',{cancelable:true})),mode !== 'wp_reproduction');
    a.click('plan-next');
    assert.equal(a.get('plan-note').value,'第二条未确认的观察 <img src=bad>');
    assert.equal(a.get('plan-state').textContent,'待现场确认');
    assert.equal(a.win.dispatchEvent(new Event('beforeunload',{cancelable:true})),false);
  }
});
test('old backups resume first unconfirmed card or last when all confirmed; divergent drafts and draft-only backups survive', async () => {
  const data = await sampleBackup(); delete data.currentStep;
  for (const complete of [false,true]) {
    const a = fixture(), mark = structuredClone(data);
    mark.observations[1].confirmed = complete;
    await restore(a,mark);
    assert.equal(a.get('plan-counter').textContent,'练习 · 2 / 2');
    assert.equal(a.get('plan-state').textContent, complete ? '已记录个人观察' : '待现场确认');
  }
  const a = fixture(), changed = {...data, draft:'尚未生成新步骤的私有草稿', currentStep:'step-1'};
  await restore(a,changed);
  assert.equal(a.get('plan-result').hidden,true);
  assert.equal(a.get('plan-text').value,changed.draft);
  assert.deepEqual(await readNotes(a),changed);
  assert.deepEqual(a.calls[0].data,{mode:'challenge',text:data.sourceText});
  const blank = fixture(), d = {version:1,mode:'challenge',draft:'只有草稿',sourceText:'',plan:null,observations:[]};
  await restore(blank,d);
  assert.equal(blank.calls.length,0);
  assert.equal(blank.get('plan-text').value,d.draft);
  assert.deepEqual(await readNotes(blank),{...d,currentStep:null});
});
test('invalid imports and cancelled replacement preserve existing state and never mount saved actions', async () => {
  const a = fixture(), data = await sampleBackup();
  a.write('plan-text','不要替换我'); let prompts=0;
  a.win.confirm=()=>{prompts++;return false;};
  for (const mutate of [
    b=>{b.version=2;}, b=>{b.mode='wp_reproduction';}, b=>{b.provider='hidden';},
    b=>{b.observations[1].step=b.observations[0].step;}, b=>{b.currentStep='step-9';},
    b=>{b.plan.steps[0].demo='intruder';}, b=>{b.plan.steps[0].runtime={url:'https://invalid'};},
    b=>{b.observations[0].text=' ';}, b=>{b.observations[1].text='A'.repeat(2001);},
  ]) {
    const bad = structuredClone(data); mutate(bad); await restore(a,bad);
    assert.equal(a.get('plan-error').hidden,false);
    assert.equal(a.get('plan-text').value,'不要替换我');
  }
  await restore(a,data,{size:8*1024*1024+1,arrayBuffer:()=>{throw Error('should not read');}});
  assert.match(a.get('plan-error').textContent,/8 MiB/);
  assert.equal(a.calls.length,0);
  for (const mutate of [s=>{s.source.line=999;},s=>{s.source.quote='<iframe>';},s=>{s.demo='sha256';},s=>{s.actions[0]='其他指令';}]) {
    const bad = structuredClone(data); mutate(bad.plan.steps[0]);
    await restore(a,bad);
    assert.match(a.get('plan-error').textContent,/不一致/);
    assert.equal(a.get('plan-result').hidden,true);
  }
  assert.equal(prompts,0);
  a.setResponse(()=>({ok:false,json:async()=>({error:'解析失败'})}));
  await restore(a,data); assert.match(a.get('plan-error').textContent,/解析失败/);
  a.setResponse(d=>({ok:true,json:async()=>response(d.mode)}));
  await restore(a,data); assert.match(a.get('plan-status').textContent,/取消/);
  assert.match(a.get('plan-restore-feedback').textContent,/取消/);
  assert.equal(prompts,1); assert.equal(a.get('plan-text').value,'不要替换我');
  a.win.confirm=()=>true; await restore(a,data); assert.deepEqual(await readNotes(a),data);
});
test('pending restore cannot overwrite edits, a new selection or a different entry', async () => {
  const a = fixture(), data = await sampleBackup(); let finish;
  await restore(a,data);
  a.win.confirm=()=>true;
  a.setResponse(()=>new Promise(resolve=>{finish=resolve;}));
  const finishFetch=()=>finish({ok:true,json:async()=>response('challenge')});
  await restore(a,data);
  a.write('plan-note','读取备份时继续记的笔记'); finishFetch(); await settle();
  assert.equal(a.get('plan-note').value,'读取备份时继续记的笔记');
  assert.match(a.get('plan-status').textContent,/保留当前进度/);
  await restore(a,data);
  a.click('entry-wp'); finishFetch(); await settle();
  assert.equal(a.get('plan-text').value,'');
  a.click('entry-challenge'); assert.equal(a.get('plan-note').value,'读取备份时继续记的笔记');
  let read;
  selectBackup(a,'{}',{arrayBuffer:()=>new Promise(r=>{read=r;})});
  a.click('plan-restore'); const count=a.calls.length;
  selectBackup(a,'{'); read(new TextEncoder().encode(JSON.stringify(data)).buffer); await settle();
  assert.equal(a.calls.length,count); assert.equal(a.get('plan-note').value,'读取备份时继续记的笔记');
  a.click('plan-restore'); await settle(); assert.match(a.get('plan-error').textContent,/UTF-8 JSON/);
});
