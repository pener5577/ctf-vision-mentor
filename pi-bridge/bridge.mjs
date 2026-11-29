// Single-use process: credentials arrive on stdin, never argv. No agent, tools or sessions.
import { pathToFileURL } from 'node:url';

const origins = new Map([
  ['openai', 'https://api.openai.com'],
  ['anthropic', 'https://api.anthropic.com'],
  ['google', 'https://generativelanguage.googleapis.com'],
  ['openrouter', 'https://openrouter.ai'],
]);
const actionsKnown = new Set(['none', 'zoom_in', 'zoom_out', 'reset', 'rgb', 'red', 'green', 'blue', 'bit0']);
const maxWireBytes = 1024 * 1024;
class Fault extends Error {}
const fail = code => { throw new Fault(code); };
const str = (s, limit) => typeof s === 'string' && s.trim().length > 0 && s.length <= limit;

async function modelFor(provider, id) {
  if (!origins.has(provider)) fail('unsupported_provider');
  let sdk, providerModule;
  try {
    sdk = await import('@earendil-works/pi-ai/models');
    providerModule = await import('@earendil-works/pi-ai/providers/' + provider);
  } catch { fail('sdk_missing'); }
  const collection = sdk.createModels();
  collection.setProvider(providerModule[provider + 'Provider']());
  const model = collection.getModel(provider, id);
  if (!model || model.id !== id || model.provider !== provider) fail('unknown_model');
  if (!model.input.includes('image')) fail('vision_required');
  if (new URL(model.baseUrl).origin !== origins.get(provider)) fail('upstream_error');
  return { collection, model };
}

function contextFor(messages, actions, model) {
  if (!Array.isArray(messages) || messages.length < 2 || messages.length > 14 ||
      messages[0]?.role !== 'system' || !str(messages[0].content, 160_000)) fail('invalid_input');
  let systemPrompt = messages[0].content;
  if (actions != null) {
    if (!Array.isArray(actions) || !actions.length || actions.length > actionsKnown.size ||
        !actions.every(x => actionsKnown.has(x))) fail('invalid_input');
    // Text contract only; the host additionally validates the exact keys and its per-round action list.
    systemPrompt += '\n仅返回 JSON 对象（不要 Markdown），格式为 {"reply":"解释","action":"动作"}。可选动作：' + actions.join('、') + '。';
  }
  const timestamp = Date.now();
  const history = messages.slice(1, -1).map(m => {
    if (!str(m?.content, 6000)) fail('invalid_input');
    if (m.role === 'user') return { role: 'user', content: m.content, timestamp };
    if (m.role !== 'assistant') fail('invalid_input');
    return {
      role: 'assistant', content: [{ type: 'text', text: m.content }], timestamp,
      api: model.api, provider: model.provider, model: model.id, stopReason: 'stop',
      usage: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, totalTokens: 0,
        cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, total: 0 } },
    };
  });
  const last = messages.at(-1);
  if (last?.role !== 'user' || !Array.isArray(last.content) || last.content.length !== 2) fail('invalid_input');
  const [text, img] = last.content;
  if (text?.type !== 'text' || !str(text.text, 8192) || img?.type !== 'image_url') fail('invalid_input');
  const url = img.image_url?.url;
  if (!str(url, 8 * 1024 * 1024 + 32)) fail('invalid_input');
  const comma = url.indexOf(',');
  const mime = /^data:(image\/(?:png|jpeg|webp));base64$/.exec(url.slice(0, comma))?.[1];
  const data = url.slice(comma + 1);
  if (!mime || !data.length || data.length > 8 * 1024 * 1024 || data.length % 4 || /[^A-Za-z0-9+/=]/.test(data)) fail('invalid_input');
  history.push({ role: 'user', timestamp, content: [text, { type: 'image', mimeType: mime, data }] });
  return { systemPrompt, messages: history };
}

// Never follow even a same-origin redirect: headers and screenshot belong only to the named API.
function checkedFetch(provider, fetchImpl, abort, state) {
  return async (input, init = {}) => {
    const url = new URL(input instanceof Request ? input.url : input);
    if (url.origin !== origins.get(provider) || url.username || url.password) fail('upstream_error');
    const raw = await fetchImpl(input, { ...init, redirect: 'error' });
    state.status = raw.status;
    if (raw.status >= 300 && raw.status < 400) { await raw.body?.cancel(); fail('upstream_error'); }
    if (!raw.body) return raw;
    let bytes = 0;
    // Bound the decoded SSE/error body, not just its optional Content-Length header.
    const body = raw.body.pipeThrough(new TransformStream({
      transform(chunk, controller) {
        bytes += chunk.byteLength;
        if (bytes > maxWireBytes) { state.tooLarge = true; abort.abort(); fail('invalid_reply'); }
        controller.enqueue(chunk);
      },
    }));
    return new Response(body, { status: raw.status, statusText: raw.statusText, headers: raw.headers });
  };
}

// fetchImpl is a JS-only test seam, not configurable on stdin or from the environment.
export async function run(input, fetchImpl = globalThis.fetch) {
  const controller = new AbortController();
  const state = { status: 0, tooLarge: false };
  let timer;
  try {
    if (!input || !str(input.apiKey, 8192) || !str(input.model, 256)) fail('invalid_input');
    const { model, collection } = await modelFor(input.provider, input.model);
    const context = contextFor(input.messages, input.actions, model);
    timer = setTimeout(() => controller.abort(), 65_000);
    const answer = await collection.completeSimple(model, context, {
      apiKey: input.apiKey, signal: controller.signal, transport: 'sse',
      timeoutMs: 60_000, maxRetries: 0, maxTokens: 2048, cacheRetention: 'none',
      fetch: checkedFetch(input.provider, fetchImpl, controller, state),
    });
    if (state.tooLarge) fail('invalid_reply');
    if (controller.signal.aborted || answer.stopReason === 'aborted') fail('timeout');
    if (answer.stopReason === 'error') fail('upstream_error');
    if (!['stop', 'length'].includes(answer.stopReason) || answer.content.some(b => b.type === 'toolCall')) fail('invalid_reply');
    const reply = answer.content.filter(b => b.type === 'text').map(b => b.text).join('\n').trim();
    if (!str(reply, 6000)) fail('invalid_reply');
    return { reply };
  } catch (err) {
    if (state.status === 401 || state.status === 403) return { error: 'auth' };
    if (state.status === 429) return { error: 'rate_limit' };
    if (state.tooLarge) return { error: 'invalid_reply' };
    if (controller.signal.aborted) return { error: 'timeout' };
    return { error: err instanceof Fault ? err.message : 'upstream_error' };
  } finally {
    clearTimeout(timer);
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  // Hard deadline includes SDK loading and misbehaving network streams. The host has a second timeout.
  const watchdog = setTimeout(() => { process.stdout.write('{"error":"timeout"}', () => process.exit(0)); }, 75_000);
  try {
    const chunks = [];
    let n = 0;
    for await (const chunk of process.stdin) {
      n += chunk.length;
      if (n > 10 * 1024 * 1024) fail('invalid_input');
      chunks.push(chunk);
    }
    const input = JSON.parse(Buffer.concat(chunks).toString('utf8'));
    process.stdout.write(JSON.stringify(await run(input)));
  } catch { process.stdout.write('{"error":"invalid_input"}'); }
  finally { clearTimeout(watchdog); }
}
