'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const vm = require('node:vm');

const web = join(__dirname, '..', 'web');
const script = readFileSync(join(web, 'practice.js'), 'utf8');
const catalog = JSON.parse(readFileSync(join(web, 'practice', 'verified.json'), 'utf8'));
const flush = () => new Promise(resolve => setImmediate(resolve));

// Model only the browser APIs that this widget uses; count actual article allocations.
function widget(fetch) {
  class Element extends EventTarget {
    constructor() { super(); this.children = []; this.textContent = ''; }
    append(...nodes) { this.children.push(...nodes); }
    replaceChildren(...nodes) { this.children = nodes; this.textContent = ''; }
  }
  class Option {
    constructor(text, value) { this.text = text; this.value = value; }
  }
  const tool = Object.assign(new Element(), {
    value: '', options: [new Option('从截图判断', ''), new Option('其他工具', '其他工具')],
    querySelector() { return this.options[this.options.length - 1]; },
    add(option, before) { this.options.splice(this.options.indexOf(before), 0, option); }
  });
  const library = Object.assign(new Element(), { open: false });
  const records = new Element();
  const elements = { tool, 'practice-library': library, 'practice-records': records };
  let articles = 0;
  const document = {
    getElementById: id => elements[id],
    createElement(tag) { if (tag === 'article') articles++; return new Element(); }
  };
  vm.runInNewContext(script, { document, Option, fetch });
  return {
    tool, records, get articles() { return articles; },
    toggle(open) { library.open = open; library.dispatchEvent(new Event('toggle')); },
    select(value) { tool.value = value; tool.dispatchEvent(new Event('change')); }
  };
}

function response(entries) { return { ok: true, json: async () => entries }; }

test('closed catalog populates the selector without allocating cards; first open renders all once', async () => {
  const w = widget(async () => response(catalog));
  await flush();
  const names = [...new Set(catalog.map(entry => entry.tool))];
  assert.deepEqual(w.tool.options.slice(1, -1).map(option => option.value), names);
  assert.equal(w.articles, 0);
  w.toggle(true);
  assert.equal(w.articles, catalog.length);
  assert.equal(w.records.children.length, catalog.length);
  const first = w.records.children[0];
  w.toggle(false);
  w.toggle(true);
  assert.equal(w.records.children[0], first);
  assert.equal(w.articles, catalog.length);
});

test('selection is evaluated on open; changes to the open selector also update cards', async () => {
  const w = widget(async () => response(catalog));
  await flush();
  const [first, second] = [...new Set(catalog.map(entry => entry.tool))];
  const expected = name => catalog.filter(entry => entry.tool === name).map(entry => entry.tool + ' · ' + entry.title);
  const titles = () => w.records.children.map(article => article.children[0].textContent);
  w.select(first);
  assert.equal(w.articles, 0);
  w.toggle(true);
  assert.deepEqual(titles(), expected(first));
  const before = w.articles;
  w.toggle(false);
  w.select(second);
  assert.equal(w.articles, before);
  w.toggle(true);
  assert.deepEqual(titles(), expected(second));
  w.select('其他工具');
  assert.equal(w.records.children.length, 0);
  assert.equal(w.records.textContent, '这个工具还没有实测记录。');
  w.select(first);
  assert.deepEqual(titles(), expected(first));
});

test('opening during fetch renders the latest selection when data arrives', async () => {
  let finish;
  const w = widget(() => new Promise(resolve => { finish = resolve; }));
  w.toggle(true);
  w.select(catalog[0].tool);
  finish(response(catalog));
  await flush();
  assert.equal(w.articles, catalog.filter(entry => entry.tool === catalog[0].tool).length);
});

test('empty catalogs and failed loads retain distinct messages', async () => {
  const empty = widget(async () => response([]));
  const failed = widget(async () => ({ ok: false }));
  await flush();
  empty.toggle(true);
  failed.toggle(true);
  assert.equal(empty.records.textContent, '目前还没有实测记录。');
  assert.equal(failed.records.textContent, '无法读取实测记录，请检查本地服务后重试。');
});
