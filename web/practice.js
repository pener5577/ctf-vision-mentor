'use strict';

(() => {
  const tool = document.getElementById('tool');
  const library = document.getElementById('practice-library');
  const search = document.getElementById('practice-search');
  const status = document.getElementById('practice-status');
  const records = document.getElementById('practice-records');

  // Searching inside the coach form must never trigger its screenshot submission.
  search.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.isComposing && event.keyCode !== 229) event.preventDefault();
  });

  const normalize = text => text.normalize('NFKC').toLowerCase();
  function searchableText(entry) {
    return normalize([entry.tool, entry.title, ...entry.steps.flatMap(step =>
      [step.purpose, step.action, step.observed])].join('\n'));
  }

  function textElement(tag, value) {
    const element = document.createElement(tag);
    element.textContent = value;
    return element;
  }

  function materialLink(label, path) {
    const link = textElement('a', label);
    link.href = '/practice/' + path.split('/').map(encodeURIComponent).join('/');
    return link;
  }

  function screenshotLink(label, path) {
    const link = materialLink(label, path);
    link.target = '_blank';
    link.rel = 'noopener';
    return link;
  }

  function card(practice) {
    const article = document.createElement('article');
    article.append(textElement('h3', practice.tool + ' · ' + practice.title));
    const source = practice.provenance === '历史截图复核' ? '历史截图复核' : '界面实测';
    article.append(textElement('p', [source, practice.reviewed_on].filter(Boolean).join(' · ')));
    const steps = document.createElement('ol');
    for (const step of practice.steps) {
      const item = textElement('li', step.purpose);
      item.append(textElement('p', step.action), textElement('p', '当时看到：' + step.observed));
      if (step.evidence) item.append(screenshotLink('查看这一步', step.evidence));
      steps.append(item);
    }
    const sample = materialLink('下载练习文件', practice.fixture);
    sample.download = practice.fixture.split('/').pop();
    const screenshot = screenshotLink('查看实测截图', practice.evidence);
    article.append(steps, sample, screenshot);
    return article;
  }

  async function load() {
    const response = await fetch('/practice/verified.json');
    if (!response.ok) throw new Error('读取练习失败');
    const practices = await response.json();
    for (const name of new Set(practices.map(entry => entry.tool))) {
      const existing = Array.from(tool.options).find(option => option.value.toLowerCase() === name.toLowerCase());
      if (existing) {
        existing.value = name;
        existing.text = name;
      } else {
        tool.add(new Option(name, name), tool.querySelector('option:last-child'));
      }
    }
    let index;
    let renderedTool = null, renderedQuery = '';
    function render() {
      if (!library.open) return;
      const selected = tool.value;
      const query = normalize(search.value).trim().replace(/\s+/gu, ' ');
      if (selected === renderedTool && query === renderedQuery) return;
      const words = query ? query.split(' ') : [];
      if (query && !index) index = practices.map(searchableText);
      const matches = practices.filter((entry, i) => (!selected || entry.tool === selected)
        && words.every(word => index[i].includes(word)));
      records.replaceChildren(...matches.map(card));
      status.textContent = matches.length ? `找到 ${matches.length} 条实测记录。`
        : query ? '找到 0 条实测记录。试试其他关键词，或切换当前工具。'
        : selected ? '这个工具还没有实测记录。' : '目前还没有实测记录。';
      renderedTool = selected;
      renderedQuery = query;
    }
    search.addEventListener('input', event => { if (!event.isComposing) render(); });
    search.addEventListener('compositionend', render);
    tool.addEventListener('change', render);
    library.addEventListener('toggle', render);
    render();
  }
  load().catch(() => { status.textContent = '无法读取实测记录，请检查本地服务后重试。'; });
})();
