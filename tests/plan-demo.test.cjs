const test = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {webcrypto} = require('node:crypto');
const js = readFileSync(path.join(__dirname, '../web/plan-demo.js'), 'utf8');
const sample = readFileSync(path.join(__dirname, '../web/practice/files/mentor.png'));

// Minimal DOM to drive the public mount API, including removal during async reads.
function fixture() {
  class Element {
    constructor(tag) { this.tag = tag; this.children = []; this.events = {}; this.value = ''; this.ownerDocument = doc; }
    get isConnected() { return this === root || !!this.parent?.isConnected; }
    append(...els) { for (const el of els) { this.children.push(el); el.parent = this; } }
    remove() { if (this.parent) this.parent.children.splice(this.parent.children.indexOf(this),1); this.parent=null; }
    contains(el) { return this===el || this.children.some(child => child.contains(el)); }
    replaceChildren(...els) { for (const el of this.children) el.parent = null; this.children=[]; this.append(...els); }
    setAttribute(k,v) { this[k]=v; }
    addEventListener(name, fn) { this.events[name]=fn; }
    fire(name) { return this.events[name](); }
  }
  const doc = {createElement: tag=>new Element(tag)};
  const root = new Element('root'), values = [], window = {};
  vm.runInNewContext(js,{window,crypto:webcrypto,atob,TextDecoder,Uint8Array,DataView});
  function show(demo) {
    const dispose = window.MentorPlanDemo.mount(root, {demo}, text => values.push(text));
    if (!root.children.length) return {};
    const [, , label, action, status, record] = root.children[0].children;
    return {input:label.children[0],action,status,record,dispose};
  }
  return {root,show,values};
}
function file(data,name) { return Object.assign(new Blob([data]),{name}); }
async function readFile(view, input) {
  view.input.files=[input]; view.input.fire('change'); await view.action.fire('click');
}

test('PNG demo reads the bundled fixture only after a click, records only on another click', async () => {
  const f=fixture(), v=f.show('png_dimensions');
  v.input.files=[file(sample,'mentor.png')]; v.input.fire('change');
  assert.equal(v.status.textContent,''); assert.equal(v.record.disabled,true);
  await v.action.fire('click'); assert.match(v.status.textContent,/IHDR.+宽 32 px，高 16 px/);
  assert.deepEqual(f.values,[]); v.record.fire('click'); v.record.fire('click');
  assert.equal(f.values.length,1); assert.match(f.values[0],/mentor\.png/);
});
test('invalid signatures, unexpected first chunk, invalid dimensions and oversize files produce no record',async()=>{
  const f=fixture(),v=f.show('png_dimensions');
  const wrongChunk=Buffer.from(sample); wrongChunk[12]=0;
  const wrongWidth=Buffer.from(sample); wrongWidth.fill(0,16,20);
  for (const b of [Buffer.alloc(0),Buffer.alloc(33),wrongChunk,wrongWidth]) {
    await readFile(v,file(b,'not.png')); assert.equal(v.record.disabled,true);
  }
  await readFile(v,{size:17*1024*1024,name:'big',slice(){throw Error('unexpected file read');}});
  assert.match(v.status.textContent,/超过 16 MiB/); assert.deepEqual(f.values,[]);
});
test('SHA-256 digest of abc is computed by Web Crypto',async()=>{
  const f=fixture(),v=f.show('sha256'); await readFile(v,file('abc','three.txt'));
  assert.match(v.status.textContent,/3 字节；SHA-256：ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad/);
});
test('Base64 decodes UTF-8 as text, rejects binary or malformed input, and forgets old readings',async()=>{
  const f=fixture(),v=f.show('base64_text');
  v.input.value=Buffer.from('中文 <b> & \u202e').toString('base64'); v.input.fire('input'); await v.action.fire('click');
  assert.match(v.status.textContent,/中文 <b> & \\u202e/);
  for(const bad of ['/w==','YWJj$','a'.repeat(2049)]) {
    v.input.value=bad; v.input.fire('input'); await v.action.fire('click'); v.record.fire('click');
    assert.equal(v.record.disabled,true); assert.deepEqual(f.values,[]);
  }
});
test('an in-flight reading cannot be recorded after switching steps or changing materials',async()=>{
  const f=fixture(); let done;
  const stale=f.show('sha256');
  const pending=readFile(stale,{size:3,name:'old',arrayBuffer:()=>new Promise(resolve=>{done=resolve;})});
  f.show('base64_text'); done(Uint8Array.of(1,2,3).buffer); await pending;
  stale.record.fire('click'); assert.deepEqual(f.values,[]);
  const v=f.show('sha256');
  const slow=readFile(v,{size:1,name:'stale',arrayBuffer:()=>new Promise(resolve=>{done=resolve;})});
  await readFile(v,file('new','new')); done(Uint8Array.of(2).buffer); await slow;
  v.record.fire('click'); assert.match(f.values[0],/（new）/);
});
test('unknown machine IDs, including object prototype names, do not render executable controls',()=>{
  const f=fixture(); for(const id of [undefined,'__proto__','constructor','code_read','run shell']) {
    f.show(id); assert.equal(f.root.children.length,0);
  }
});
