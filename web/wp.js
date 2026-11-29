'use strict';

// Store already-compressed screenshots in a standard ZIP without contacting a service.
function buildWpArchive(files) {
  const utf8 = new TextEncoder();
  const checksumTable = Uint32Array.from({ length: 256 }, (_, value) => {
    for (let bit = 0; bit < 8; bit++) value = (value >>> 1) ^ ((value & 1) ? 0xedb88320 : 0);
    return value;
  });
  const entries = [];
  const central = [];
  let offset = 0;
  let directorySize = 0;
  const date = new Date();
  const dosDate = ((date.getFullYear() - 1980) << 9) | ((date.getMonth() + 1) << 5) | date.getDate();
  const dosTime = (date.getHours() << 11) | (date.getMinutes() << 5) | (date.getSeconds() >>> 1);
  for (const [path, content] of files) {
    const name = utf8.encode(path);
    const bytes = typeof content === 'string' ? utf8.encode(content) : content;
    let crc = 0xffffffff;
    for (const byte of bytes) crc = checksumTable[(crc ^ byte) & 255] ^ (crc >>> 8);
    crc = (crc ^ 0xffffffff) >>> 0;
    const local = new DataView(new ArrayBuffer(30));
    local.setUint32(0, 0x04034b50, true);
    local.setUint16(4, 20, true);
    local.setUint16(6, 0x0800, true);
    local.setUint16(10, dosTime, true);
    local.setUint16(12, dosDate, true);
    local.setUint32(14, crc, true);
    local.setUint32(18, bytes.length, true);
    local.setUint32(22, bytes.length, true);
    local.setUint16(26, name.length, true);
    entries.push(local.buffer, name, bytes);
    const record = new DataView(new ArrayBuffer(46));
    record.setUint32(0, 0x02014b50, true);
    record.setUint16(4, 20, true);
    new Uint8Array(record.buffer, 6, 26).set(new Uint8Array(local.buffer, 4, 26));
    record.setUint32(42, offset, true);
    central.push(record.buffer, name);
    offset += 30 + name.length + bytes.length;
    directorySize += 46 + name.length;
    if (files.size >= 65535 || offset + directorySize >= 0xffffffff) {
      throw new Error('本次记录超过 ZIP 单包容量。');
    }
  }
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true);
  end.setUint16(8, files.size, true);
  end.setUint16(10, files.size, true);
  end.setUint32(12, directorySize, true);
  end.setUint32(16, offset, true);
  return new Blob([...entries, ...central, end.buffer], { type: 'application/zip' });
}

function downloadWriteUp(rounds) {
  if (!rounds.length) return;
  const files = new Map();
  const images = new Map();
  const markdown = ['# CTF 解题 WP', '以下记录按操作顺序整理。每张图是该轮发给导师的画面。'];
  const html = document.implementation.createHTMLDocument('CTF 解题 WP');
  html.documentElement.lang = 'zh-CN';
  const encoding = html.createElement('meta');
  encoding.setAttribute('charset', 'utf-8');
  html.head.prepend(encoding);
  const viewport = html.createElement('meta');
  viewport.name = 'viewport';
  viewport.content = 'width=device-width, initial-scale=1';
  const policy = html.createElement('meta');
  policy.httpEquiv = 'Content-Security-Policy';
  policy.content = "default-src 'none'; style-src 'unsafe-inline'; img-src 'self' file:; base-uri 'none'; form-action 'none'";
  html.head.append(viewport, policy);
  const style = html.createElement('style');
  // Standalone: opening the extracted report needs no server, fonts, scripts or external CSS.
  style.textContent = [
    ':root{color-scheme:dark;--canvas:#10191f;--surface:#18262d;--well:#111d24;--edge:#34454e;--text:#eff4f1;--muted:#afc0c3;--aqua:#94ddcf}',
    '*{box-sizing:border-box}body{margin:0;background:var(--canvas);color:var(--text);font:16px/1.65 system-ui,"Segoe UI","Microsoft YaHei UI",sans-serif}',
    'main{max-width:58rem;margin:auto;padding:clamp(20px,4vw,56px) clamp(14px,3vw,32px)}',
    'header{border-bottom:1px solid var(--edge);padding-bottom:1.1rem}.eyebrow,figcaption{font:600 .78rem/1.6 ui-monospace,Consolas,monospace;color:var(--aqua)}',
    'h1,h2,h3,p,figure{margin:0}h1{font-size:clamp(1.7rem,4vw,2.5rem);line-height:1.25;margin:.3rem 0 .55rem}h2{font-size:1.25rem}h3{font-size:1rem;color:var(--aqua);margin-top:1.2rem}',
    'header>p:last-child,figcaption{color:var(--muted)}article{margin-top:1rem;border:1px solid var(--edge);border-radius:12px;background:var(--surface);padding:clamp(14px,2.6vw,28px)}',
    'article>p{margin:.45rem 0;white-space:pre-wrap;overflow-wrap:anywhere}article>p:last-child{border-left:2px solid var(--aqua);padding-left:.75rem}',
    'figure{margin-top:1rem;background:var(--well);border:1px solid var(--edge);border-radius:8px;padding:.65rem}img{display:block;max-width:100%;height:auto;margin:auto}figcaption{margin-top:.45rem}',
    '@page{margin:16mm}@media print{:root{color-scheme:light;--canvas:#fff;--surface:#fff;--well:#fff;--edge:#b8c4c4;--text:#172326;--muted:#3d5355;--aqua:#205650}',
    'main{max-width:none;padding:0}body{font-size:11pt}article{border:0;border-top:1px solid var(--edge);border-radius:0;padding:1rem 0 0}h1,h2,h3{break-after:avoid}figure{break-inside:avoid}img{max-height:60vh;object-fit:contain}p{orphans:3;widows:3}}'
  ].join('\n');
  html.head.append(style);
  function add(parent, tag, text) {
    const item = html.createElement(tag);
    item.textContent = text;
    parent.append(item);
    return item;
  }
  function quote(text) {
    const safe = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/\\/g, '\\\\').replace(/\[/g, '\\[').replace(/\]/g, '\\]');
    return safe.split(/\r?\n/).map(line => '> ' + line).join('\n');
  }
  const main = add(html.body, 'main', '');
  const header = add(main, 'header', '');
  const eyebrow = add(header, 'p', 'CTF 视觉导师 · 练习记录 / ' + rounds.length + ' 轮');
  eyebrow.className = 'eyebrow';
  add(header, 'h1', 'CTF 解题 WP');
  add(header, 'p', markdown[1]);
  for (const [index, round] of rounds.entries()) {
    let path = images.get(round.image);
    if (!path) {
      const match = /^data:image\/(png|jpeg|webp);base64,/i.exec(round.image);
      if (!match) throw new Error('本轮截图格式无法导出。');
      const ext = match[1].toLowerCase();
      path = 'screenshots/' + String(index + 1).padStart(3, '0') + '.' + (ext === 'jpeg' ? 'jpg' : ext);
      images.set(round.image, path);
      files.set(path, Uint8Array.from(atob(round.image.slice(match[0].length)), char => char.charCodeAt(0)));
    }
    const title = '第 ' + (index + 1) + ' 轮';
    const article = add(main, 'article', '');
    add(article, 'h2', title);
    add(article, 'p', round.context);
    const img = html.createElement('img');
    img.src = path;
    img.alt = title + '送交导师的画面';
    const figure = add(article, 'figure', '');
    figure.append(img);
    add(figure, 'figcaption', title + ' · 本轮实际发送的截图');
    add(article, 'h3', '导师会话');
    add(article, 'p', round.reply);
    markdown.push('## ' + title, quote(round.context), '![' + img.alt + '](' + path + ')',
      '### 导师会话', quote(round.reply));
  }
  files.set('WP.md', markdown.join('\n\n') + '\n');
  files.set('WP.html', '<!doctype html>\n' + html.documentElement.outerHTML);
  const link = document.createElement('a');
  const url = URL.createObjectURL(buildWpArchive(files));
  link.href = url;
  link.download = 'CTF-WP.zip';
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}
