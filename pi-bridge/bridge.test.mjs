import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { run } from './bridge.mjs';

// Run the actual pinned SDK and its provider serializers/parsers. Only fetch is replaced.
const png = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ncBcAAAAASUVORK5CYII=';
const key = 'test-key-not-a-credential';
const examples = { openai: 'gpt-4o-mini', anthropic: 'claude-sonnet-4-5',
  google: 'gemini-2.5-flash', openrouter: 'openai/gpt-4o-mini' };
function input(provider) {
  return { provider, model: examples[provider], apiKey: key, actions: ['none', 'rgb'],
    messages: [
      { role: 'system', content: '测试系统说明' },
      { role: 'user', content: '历史问题' }, { role: 'assistant', content: '历史回答' },
      { role: 'user', content: [{ type: 'text', text: '本轮文字' },
        { type: 'image_url', image_url: { url: 'data:image/png;base64,' + png } }] },
    ] };
}
const reply = '{"reply":"样例","action":"none"}';
const obj = { type: 'message', id: 'msg_test', role: 'assistant', status: 'completed',
  content: [{ type: 'output_text', text: reply, annotations: [] }] };
const ev = (o, named = false) => (named ? 'event: ' + o.type + '\n' : '') + 'data: ' + JSON.stringify(o) + '\n\n';
const fixtures = {
  openai: [{ type: 'response.created', response: { id: 'resp_test', model: examples.openai } },
    { type: 'response.output_item.added', output_index: 0, item: { ...obj, content: [] } },
    { type: 'response.content_part.added', output_index: 0, content_index: 0, part: { type: 'output_text', text: '', annotations: [] } },
    { type: 'response.output_text.delta', output_index: 0, content_index: 0, delta: reply },
    { type: 'response.output_item.done', output_index: 0, item: obj },
    { type: 'response.completed', response: { id: 'resp_test', model: examples.openai, status: 'completed', output: [obj], usage: { input_tokens: 1, output_tokens: 1 } } },
  ].map(o => ev(o)).join(''),
  anthropic: [{ type: 'message_start', message: { id: 'msg_a', type: 'message', role: 'assistant', model: examples.anthropic, content: [], usage: { input_tokens: 1, output_tokens: 0 } } },
    { type: 'content_block_start', index: 0, content_block: { type: 'text', text: '' } },
    { type: 'content_block_delta', index: 0, delta: { type: 'text_delta', text: reply } },
    { type: 'content_block_stop', index: 0 },
    { type: 'message_delta', delta: { stop_reason: 'end_turn' }, usage: { output_tokens: 1 } },
    { type: 'message_stop' }].map(o => ev(o, true)).join(''),
  google: ev({ candidates: [{ content: { role: 'model', parts: [{ text: reply }] }, finishReason: 'STOP' }] }),
  openrouter: ev({ id: 'chat_test', choices: [{ index: 0, delta: { role: 'assistant', content: reply }, finish_reason: 'stop' }] }) + 'data: [DONE]\n\n',
};
const paths = { openai: '/v1/responses', anthropic: '/v1/messages', google: '/v1beta/models/gemini-2.5-flash:streamGenerateContent', openrouter: '/api/v1/chat/completions' };
for (const provider of Object.keys(examples)) {
  test(provider + ': sends native image and text/history once; decodes a native reply', async () => {
    const requests = [];
    const result = await run(input(provider), async (url, init) => {
      const req = new Request(url, init);
      requests.push([req, await req.json()]);
      return new Response(fixtures[provider], { headers: { 'Content-Type': 'text/event-stream' } });
    });
    assert.equal(requests.length, 1);
    const [[req, body]] = requests;
    assert.equal(new URL(req.url).pathname, paths[provider]);
    assert.equal(req.redirect, 'error');
    assert.equal(req.method, 'POST');
    assert.ok([req.headers.get('authorization'),req.headers.get('x-api-key'),req.headers.get('x-goog-api-key')].some(a => a === key || a === 'Bearer ' + key));
    const serialized = JSON.stringify(body);
    for (const marker of ['测试系统说明','历史问题','历史回答','本轮文字',png,'JSON']) assert.ok(serialized.includes(marker), marker);
    assert.ok(!body.tools?.length);
    if (provider === 'google') assert.equal(body.contents.at(-1).parts.at(-1).inlineData.data, png);
    if (provider === 'anthropic') assert.equal(body.messages.at(-1).content.at(-1).source.data, png);
    if (provider === 'openrouter') assert.equal(body.messages.at(-1).content.at(-1).type, 'image_url');
    if (provider === 'openai') assert.equal(body.input.at(-1).content.at(-1).type, 'input_image');
    assert.deepEqual(result, { reply });
  });
}
test('rejects non-vision/unknown models, remote image URLs and invalid actions before any HTTP', async () => {
  let count = 0;
  const never = () => { count++; throw new Error('no network'); };
  for (const [extra, code] of [
    [{ provider: 'unknown' }, 'unsupported_provider'], [{ model: 'unknown-test' }, 'unknown_model'],
    [{ provider: 'openrouter', model: '~deepseek/deepseek-pro-latest' }, 'vision_required'],
    [{ actions: ['unregistered'] }, 'invalid_input'], [{ apiKey: '' }, 'invalid_input'],
  ]) assert.deepEqual(await run({ ...input('google'), ...extra }, never), { error: code });
  const q = input('google');
  q.messages.at(-1).content[1].image_url.url = 'https://example.invalid/img';
  assert.deepEqual(await run(q, never), { error: 'invalid_input' });
  assert.equal(count, 0);
});
test('never follows 307, never leaks the upstream body or credentials, handles 401/429', async () => {
  for (const [status, expected] of [[307, 'upstream_error'], [401, 'auth'], [429, 'rate_limit']]) {
    let count = 0;
    const result = await run(input('openai'), async (_, init) => {
      assert.equal(init.redirect, 'error'); count++;
      return new Response(key, { status, headers: { Location: 'https://elsewhere.invalid/' } });
    });
    assert.deepEqual(result, { error: expected });
    assert.equal(count, 1);
  }
});
test('limits response bytes; invalid CLI input returns only JSON', async () => {
  assert.deepEqual(await run(input('openrouter'), () => new Response('x'.repeat(1024 * 1024 + 1))),
    { error: 'invalid_reply' });
  const cli = spawnSync(process.execPath, [fileURLToPath(new URL('./bridge.mjs', import.meta.url))],
    { input: 'not json', encoding: 'utf8' });
  assert.equal(cli.status, 0);
  assert.equal(cli.stderr, '');
  assert.deepEqual(JSON.parse(cli.stdout), { error: 'invalid_input' });
});
