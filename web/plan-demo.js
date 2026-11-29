'use strict';

// A plan can select one of these readers, never a URL, command or script.
(() => {
  const readers = new Map([
    ['png_dimensions', {
      label: '选择本地 PNG 文件（最多 16 MiB）', accept: '.png,image/png',
      intent: '只读所选文件的前 33 字节：检查 PNG 签名、首块类型和长度，再按大端读取宽高。不验证整张图片。',
      async read(file) {
        const bytes = new Uint8Array(await file.slice(0, 33).arrayBuffer());
        const signature = [137, 80, 78, 71, 13, 10, 26, 10];
        if (bytes.length !== 33 || signature.some((n, i) => n !== bytes[i])) throw new Error('不是完整的 PNG 文件头。');
        const view = new DataView(bytes.buffer);
        if (view.getUint32(8) !== 13 || view.getUint32(12) !== 0x49484452) throw new Error('首个数据块不是 13 字节的 IHDR。');
        const width = view.getUint32(16), height = view.getUint32(20);
        if (!width || !height || width > 0x7fffffff || height > 0x7fffffff) throw new Error('IHDR 尺寸超出 PNG 的有效范围。');
        return '签名 89 50 4E 47 0D 0A 1A 0A；首块 IHDR（13 字节）；宽 ' + width + ' px，高 ' + height + ' px。';
      },
    }],
    ['sha256', {
      label: '选择要校验的本地文件（最多 16 MiB）',
      intent: '在本页内读取所选文件并计算 SHA-256；请自行对照题面或 WP 的预期摘要。',
      async read(file) {
        if (!globalThis.crypto?.subtle) throw new Error('当前浏览器无法使用 Web Crypto，请通过本机导师地址打开。');
        const hash = await crypto.subtle.digest('SHA-256', await file.arrayBuffer());
        return file.size + ' 字节；SHA-256：' + Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, '0')).join('');
      },
    }],
    ['base64_text', {
      label: '粘贴要读的标准 Base64（最多 2048 个字符）', text: true,
      intent: '按标准 Base64 解码并以 UTF-8 纯文本查看；不会打开链接、执行脚本或解释 HTML。',
      read(value) {
        const b64 = value.replace(/[ \t\r\n]/g, '');
        if (value.length > 2048 || !b64 || !/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(b64)) {
          throw new Error('请输入有效的标准 Base64，保留需要的等号填充。');
        }
        const bytes = Uint8Array.from(atob(b64), ch => ch.charCodeAt(0));
        let text;
        try { text = new TextDecoder('utf-8', { fatal: true }).decode(bytes); }
        catch { throw new Error('解码结果不是有效的 UTF-8 文本。'); }
        // Display control and bidirectional formatting characters visibly; nothing becomes markup.
        const shown = JSON.stringify(Array.from(text).slice(0, 200).join(''))
          .replace(/[\u007f-\u009f\u061c\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]/g, ch => '\\u' + ch.charCodeAt(0).toString(16).padStart(4, '0'));
        return '解码 ' + bytes.length + ' 字节；UTF-8 文本：' + shown + (Array.from(text).length > 200 ? '（仅显示前 200 个字符）' : '');
      },
    }],
  ]);
  const active = new WeakMap();
  function mount(container, step, onEvidence) {
    active.get(container)?.();
    container.replaceChildren();
    const reader = readers.get(step?.demo);
    if (!reader) return () => {};
    const doc = container.ownerDocument;
    const make = (tag, text) => Object.assign(doc.createElement(tag), { textContent: text });
    const panel = make('section', '');
    panel.className = 'plan-demo';
    panel.setAttribute('aria-label', '本地单步演示');
    const title = make('h4', '本地单步演示');
    const purpose = make('p', reader.intent);
    const label = make('label', reader.label);
    const input = make(reader.text ? 'textarea' : 'input', '');
    if (reader.text) { input.maxLength = 2048; input.rows = 2; input.spellcheck = false; }
    else { input.type = 'file'; if (reader.accept) input.accept = reader.accept; }
    label.append(input);
    const action = make('button', '演示这一步'), record = make('button', '记入本步');
    action.type = record.type = 'button';
    action.className = record.className = 'secondary';
    const status = make('p', '');
    status.setAttribute('role', 'status');
    let revision = 0, reading = '';
    const selected = () => reader.text ? input.value.trim() : input.files?.[0];
    const valid = stamp => stamp === revision && container.contains(panel) && panel.isConnected;
    function reset() {
      revision++; reading = ''; record.disabled = true; action.disabled = !selected();
      status.textContent = '';
    }
    input.addEventListener(reader.text ? 'input' : 'change', reset);
    action.addEventListener('click', async () => {
      if (action.disabled) return;
      const material = selected(), stamp = ++revision;
      action.disabled = record.disabled = true; reading = '';
      try {
        if (!material) throw new Error('请先提供本次演示的材料。');
        if (!reader.text && material.size > 16 * 1024 * 1024) throw new Error('文件超过 16 MiB；请选择更小的练习样本。');
        status.textContent = '正在本页读取…';
        const result = await reader.read(material);
        if (!valid(stamp)) return;
        reading = '本页实测' + (reader.text ? '' : '（' + material.name + '）') + '：' + result;
        status.textContent = reading;
        record.disabled = false;
      } catch (error) {
        if (valid(stamp)) status.textContent = error.message || '读取失败，请重新选择材料。';
      } finally { if (valid(stamp)) action.disabled = !selected(); }
    });
    record.addEventListener('click', () => {
      if (!reading || record.disabled || !valid(revision)) return;
      record.disabled = true; onEvidence(reading);
    });
    panel.append(title, purpose, label, action, status, record);
    container.append(panel); reset();
    const dispose = () => {
      revision++; reading = ''; panel.remove();
      if (active.get(container) === dispose) active.delete(container);
    };
    active.set(container, dispose);
    return dispose;
  }
  window.MentorPlanDemo = Object.freeze({ mount });
})();
