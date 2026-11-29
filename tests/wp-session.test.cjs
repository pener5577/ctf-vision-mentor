const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const code = fs.readFileSync(path.join(__dirname, '../web/app.js'), 'utf8');
const html = fs.readFileSync(path.join(__dirname, '../web/index.html'), 'utf8');

// Run the page handlers without a model, network, browser permissions or real screenshots.
function fixture() {
  class Widget extends EventTarget {
    value = '';
    hidden = false;
    classList = { add() {}, remove() {}, toggle() {} };
    attrs = {};
    append() {}
    replaceChildren() {}
    removeAttribute() {}
    setAttribute(key, value) { this.attrs[key] = value; }
    closest() { return this; }
    querySelector() { return this; }
    get lastElementChild() { return this; }
    focus() {}
  }
  const widgets = new Map(Array.from(html.matchAll(/\bid="([^"]+)"/g), ([, id]) => [id, new Widget()]));
  const get = id => widgets.get(id);
  const document = Object.assign(new EventTarget(), {
    getElementById: get, createElement: () => new Widget(), querySelectorAll: () => [],
  });
  const listeners = new Map();
  const prompts = [];
  const window = {
    MentorCaptureRegion: require('../web/capture-region.js'),
    confirm(msg) { prompts.push(msg); return false; },
    matchMedia: () => ({ matches: false }),
    addEventListener(type, fn) { listeners.set(type, fn); },
    removeEventListener(type, fn) { if (listeners.get(type) === fn) listeners.delete(type); },
  };
  const context = vm.createContext({
    document, window, Event, navigator: {}, fetch: () => new Promise(() => {}),
    ImageInspector: class { clear() {} allowedActions() { return []; } },
    downloadWriteUp() {},
  });
  const run = script => vm.runInContext(script, context);
  run(fs.readFileSync(path.join(__dirname, '../web/layout-crop.js'), 'utf8'));
  run(code);
  function warned() {
    const event = { prevented: false, preventDefault() { this.prevented = true; } };
    listeners.get('beforeunload')?.(event);
    return event.prevented;
  }
  return {
    window, get, run, context, prompts, warned,
    click: id => get(id).dispatchEvent(new Event('click')),
    add: () => run("appendTurn('示例问题', '示例回复', '示例截图'); updateControls()"),
  };
}

test('取消新建练习或切换模式时保留所有状态；确认放弃才清空', () => {
  const app = fixture();
  assert.equal(app.warned(), false);
  app.add();
  app.get('question').value = '草稿';
  assert.equal(app.warned(), true);
  for (const id of ['reset', 'mode-auto']) {
    app.click(id);
    assert.equal(app.run('autoMode'), false);
    assert.equal(app.run('wpRounds.length'), 1);
    assert.equal(app.get('question').value, '草稿');
  }
  assert.equal(app.prompts.length, 2);
  app.window.confirm = () => true;
  app.click('mode-auto');
  assert.equal(app.run('autoMode'), true);
  assert.equal(app.run('wpRounds.length'), 0);
  assert.equal(app.warned(), false);
  assert.equal(app.get('question').value, '');
});

test('发起下载不等于确认保存；后续新轮次重新获得保护', () => {
  const app = fixture();
  app.add();
  app.click('export-wp');
  assert.equal(app.warned(), true);
  assert.equal(app.get('confirm-wp-saved').hidden, false);
  app.add();
  app.click('confirm-wp-saved'); // 上一次下载不含本轮。
  assert.equal(app.get('confirm-wp-saved').hidden, true);
  assert.equal(app.warned(), true);
  app.click('export-wp');
  app.click('confirm-wp-saved');
  assert.equal(app.warned(), false);
  app.add();
  assert.equal(app.warned(), true);
  assert.match(app.get('wp-status').textContent, /有 1 轮/);
});

test('导出失败不清除记录，不显示确认；空练习切换无需提示', () => {
  const app = fixture();
  app.click('mode-auto');
  assert.equal(app.prompts.length, 0);
  app.add();
  app.context.downloadWriteUp = () => { throw new Error('模拟导出失败'); };
  app.click('export-wp');
  assert.equal(app.get('error').textContent, '模拟导出失败');
  assert.equal(app.get('confirm-wp-saved').hidden, true);
  assert.equal(app.get('export-wp').disabled, false);
  assert.equal(app.run('wpRounds.length'), 1);
  assert.equal(app.warned(), true);
});

const profiles = {
  configured: true, default_profile: 'private-gateway',
  profiles: [
    { id: 'private-gateway', label: '内部网关', provider: 'openai-compatible', model: 'local-model', configured: true, transport: 'compatible', destination: 'localhost:8000' },
    { id: 'pi-vision', label: 'Pi 示例', provider: 'anthropic', model: 'vision-model', configured: true, transport: 'pi', destination: 'api.anthropic.com' },
    { id: 'disabled', label: '缺少配置', configured: false, issue: '需配置密钥' },
  ],
};

function configure(app, value = profiles) {
  app.context.testStatus = value;
  app.run('loadProfiles(testStatus)');
}
function change(app, value) {
  app.get('profile').value = value;
  app.get('profile').dispatchEvent(new Event('change'));
}

test('切换目的地可取消，确认后丢弃旧图、草稿和历史；不可用配置不能选', async () => {
  const app = fixture();
  configure(app);
  assert.match(app.get('send-note').textContent, /localhost:8000/);
  app.run("screenshot = 'old-image'; history = [{role:'user', content:'old'}];");
  app.get('question').value = '旧草稿';
  app.add();
  change(app, 'pi-vision');
  assert.equal(app.get('profile').value, 'private-gateway');
  assert.equal(app.run('wpRounds.length'), 1);
  assert.equal(app.run('screenshot'), 'old-image');
  assert.equal(app.get('question').value, '旧草稿');
  assert.match(app.prompts[0], /尚未确认保存.*\n.*api.anthropic.com/);
  app.window.confirm = () => true;
  change(app, 'disabled');
  assert.equal(app.get('profile').value, 'private-gateway');
  change(app, 'pi-vision');
  assert.equal(app.run('wpRounds.length + history.length'), 0);
  assert.equal(app.run('screenshot'), '');
  assert.equal(app.get('question').value, '');
  assert.match(app.get('send-note').textContent, /api.anthropic.com/);
  assert.equal(app.warned(), false);
  const calls = [];
  app.context.fetch = async (url, options) => {
    calls.push({url, data: JSON.parse(options.body)});
    return { ok: true, json: async () => ({reply: 'ok'}) };
  };
  app.run("screenshot = 'new-image'; updateControls()");
  app.get('coach-form').dispatchEvent(new Event('submit', {cancelable:true}));
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, '/api/coach');
  assert.deepEqual(calls[0].data, {image:'new-image', question:'', tool:'', history:[], profile:'pi-vision'});
});

test('旧配置可用，未知状态禁止发送；未配置的默认目的地不自动改投其他模型', () => {
  const app = fixture();
  app.run("screenshot = 'draft'; updateControls()");
  assert.equal(app.get('submit').disabled, true);
  configure(app, {configured:true, model:'legacy'});
  assert.equal(app.get('submit').disabled, false);
  assert.equal(app.get('profile').disabled, true);
  assert.match(app.get('send-note').textContent, /legacy/);
  configure(app, {...profiles, default_profile:'disabled'});
  assert.equal(app.get('submit').disabled, true);
  assert.equal(app.get('profile').disabled, false);
  assert.equal(app.get('profile').value, 'disabled');
  assert.match(app.get('profile-detail').textContent, /需配置密钥/);
  configure(app, {configured:false, profiles:[]});
  assert.equal(app.get('profile').disabled, true);
  assert.equal(app.get('submit').disabled, true);
});
