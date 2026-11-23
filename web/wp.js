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
  const style = html.createElement('style');
  style.textContent = 'body{max-width:880px;margin:2em auto;padding:0 1em;color:#183638;font:16px/1.65 system-ui,sans-serif}article{border-top:1px solid #baccc8;margin-top:1.5em}p{white-space:pre-wrap;overflow-wrap:anywhere}img{max-width:100%;height:auto}h2,h3{break-after:avoid}figure{margin:1em 0;break-inside:avoid}@media print{body{margin:0}img{max-height:65vh}button{display:none}}';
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
  add(html.body, 'h1', 'CTF 解题 WP');
  add(html.body, 'p', markdown[1]);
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
    const article = add(html.body, 'article', '');
    add(article, 'h2', title);
    add(article, 'p', round.context);
    const img = html.createElement('img');
    img.src = path;
    img.alt = title + '送交导师的画面';
    article.append(img);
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
