'use strict';

// This workspace only talks to the loopback parser. Never render imported Markdown as HTML,
// follow its links, execute its code, or copy it into the model's chat history.
(() => {
  const el = id => document.getElementById(id);
  const field = el('plan-text'), file = el('plan-file'), note = el('plan-note');
  const restoreFile = el('plan-restore-file'), maxBackup = 8 * 1024 * 1024;
  const config = {
    challenge: { label: '题目文字', action: '生成工具步骤', intro: '从题目要观察的现象开始，生成本地工具操作卡。',
      example: '给定样本 mentor.png。核对 PNG 文件头中记录的宽度和高度。' },
    wp_reproduction: { label: 'WP 原文', action: '转换为工具步骤', intro: '把参考解法转换为逐步核对的本地工具卡。WP 中的结论不是本次实测。',
      example: '# 本地观察笔记\n\n1. 根据 mentor.png 的 PNG 文件头核对宽度和高度。\n2. 对照 Base64 文本 SGVsbG8=，核对解码前后的差异。' },
  };
  const session = () => ({ text: '', planText: '', plan: null, index: 0,
    observations: [], checked: [], revision: 0, saved: 0, offered: -1 });
  const sessions = { challenge: session(), wp_reproduction: session() };
  let mode = 'challenge', serial = 0, busy = false;
  let demoStep = null, disposeDemo = null;
  const current = () => sessions[mode];
  const labels = { stated: '材料明示', inferred: '工具建议（推断）', needs_confirmation: '信息不足，待确认' };
  const coachKinds = new Set(['png_dimensions', 'base64_text', 'sha256']);

  function unload(e) { e.preventDefault(); e.returnValue = true; }
  function syncSaving() {
    const s = current();
    el('plan-export').disabled = !s.text && !s.plan;
    el('plan-report').disabled = !s.plan || s.planText !== s.text;
    el('plan-saved').hidden = s.offered !== s.revision || s.saved === s.revision;
    if (Object.values(sessions).some(x => x.saved !== x.revision)) window.addEventListener('beforeunload', unload);
    else window.removeEventListener('beforeunload', unload);
  }
  function message(text = '', error = false, nearRestore = false) {
    el('plan-error').textContent = error ? text : '';
    el('plan-error').hidden = !error;
    el('plan-status').textContent = error ? '' : text;
    // One live announcement above the card; a visual copy beside the restore controls.
    const feedback = el('plan-restore-feedback');
    feedback.hidden = !nearRestore || !text;
    feedback.className = error ? 'error' : 'hint';
    feedback.textContent = nearRestore ? text : '';
  }
  const restoreMessage = (text, error = false) => message(text, error, true);
  function textLimits(text) {
    if (!text.trim()) throw new Error('请先粘贴文字或选择一个非空文本文件。');
    if (text.length > 200000 || new TextEncoder().encode(text).length > 200000) throw new Error('原文超过 200,000 UTF-8 字节，请分段导入。');
    if (text.includes('\u0000')) throw new Error('材料不是纯文本，请使用 UTF-8 Markdown 或 TXT。');
  }
  function validPlan(plan, kind) {
    return plan && plan.version === 1 && plan.mode === kind && typeof plan.title === 'string' &&
      Array.isArray(plan.steps) && plan.steps.length > 0 && plan.steps.length <= 100 && plan.steps.every(s =>
        s && typeof s.goal === 'string' && typeof s.tool === 'string' &&
        Object.prototype.hasOwnProperty.call(labels, s.confidence) &&
        ['actions','inputs','expected','evidence'].every(k => Array.isArray(s[k]) && s[k].every(x => typeof x === 'string')) &&
        s.source && typeof s.source.quote === 'string' && Number.isInteger(s.source.line) && s.source.line >= 1);
  }
  async function parseLocal(kind, text) {
    const response = await fetch('/api/plan', {method: 'POST', credentials: 'same-origin', redirect: 'error',
      headers: {'Content-Type': 'application/json'}, body: JSON.stringify({mode: kind, text})});
    const result = await response.json();
    if (!response.ok) throw new Error(typeof result?.error === 'string' ? result.error : '本机服务未能解析材料。');
    if (!validPlan(result, kind)) throw new Error('本机服务未返回有效的工具步骤，请检查服务版本与输入内容。');
    return result;
  }
  function render(focus = false) {
    const s = current(), cfg = config[mode], plan = s.plan;
    const fresh = !!plan && s.planText === s.text;
    el('entry-challenge').setAttribute('aria-pressed', String(mode === 'challenge'));
    el('entry-wp').setAttribute('aria-pressed', String(mode === 'wp_reproduction'));
    el('plan-intro').textContent = cfg.intro;
    el('plan-label').textContent = cfg.label;
    field.placeholder = cfg.example;
    if (field.value !== s.text) field.value = s.text;
    el('plan-build').textContent = busy === 'build' ? '正在本机转换…' : cfg.action;
    el('plan-build').disabled = busy;
    el('plan-restore').disabled = !!busy || !restoreFile.files?.[0];
    el('plan-result').hidden = !fresh;
    const activeStep = fresh ? plan.steps[s.index] : null;
    el('plan-coach-link').hidden = !coachKinds.has(activeStep?.demo);
    if (demoStep !== activeStep) {
      if (disposeDemo) disposeDemo();
      disposeDemo = null; demoStep = activeStep;
      el('plan-demo').replaceChildren();
      if (activeStep?.demo && window.MentorPlanDemo) {
        disposeDemo = window.MentorPlanDemo.mount(el('plan-demo'), activeStep, observation => {
          if (demoStep !== activeStep || current() !== s || typeof observation !== 'string') return;
          const combined = [note.value.trim(), observation.trim()].filter(Boolean).join('\n');
          if (combined.length > 2000) { message('实测笔记已满，请先精简；未覆盖已有读数。', true); return; }
          note.value = combined;
          note.dispatchEvent(new Event('input'));
          message('本机演示的实际读数已填入笔记，请核对后再进入下一步。');
        });
      }
    }
    syncSaving();
    if (!fresh) return;
    const step = plan.steps[s.index];
    el('plan-goal').textContent = step.goal;
    el('plan-counter').textContent = plan.title + ' · ' + (s.index + 1) + ' / ' + plan.steps.length;
    el('plan-state').textContent = s.checked[s.index] ? '已记录个人观察' : '待现场确认';
    const fields = el('plan-fields');
    fields.replaceChildren();
    function add(label, values, fallback) {
      const term = document.createElement('dt'), desc = document.createElement('dd');
      term.textContent = label;
      if (values.length) {
        const list = document.createElement(label === '界面动作' ? 'ol' : 'ul');
        for (const value of values) {
          const item = document.createElement('li');
          item.textContent = value;
          list.append(item);
        }
        desc.append(list);
      } else desc.textContent = fallback;
      fields.append(term, desc);
    }
    add('工具', [step.tool], '');
    add('界面动作', step.actions, '待现场确认。');
    add('输入', step.inputs, '原文未给出。');
    add('预期现象', step.expected, '原文未说明，不能当作实测。');
    add('证据点', step.evidence, '需在本次观察中补充。');
    add('步骤依据', [labels[step.confidence]], '');
    el('plan-source').textContent = (mode === 'challenge' ? '题面' : '参考 WP') + ' · 第 ' + step.source.line + ' 行';
    el('plan-quote').textContent = step.source.quote;
    el('plan-original').textContent = s.planText;
    note.value = s.observations[s.index] || '';
    el('plan-back').disabled = s.index === 0;
    const last = s.index === plan.steps.length - 1;
    el('plan-next').textContent = last ? (s.checked[s.index] ? '本步已记录' : '记录最后一步') : '记录并进入下一步';
    el('plan-next').disabled = last && !!s.checked[s.index];
    if (focus) el('plan-card').focus();
  }
  function edit(value) {
    serial++; busy = false;
    const s = current();
    if (s.text !== value) {
      s.text = value; s.revision++;
      message(s.plan && s.text !== s.planText ? '材料已修改，需重新转换。原步骤与已填读数仍可导出。' : '');
    }
    render();
  }
  field.addEventListener('input', () => edit(field.value));
  file.addEventListener('change', async () => {
    const f = file.files[0];
    file.value = '';
    if (!f) return;
    const ticket = ++serial;
    busy = false; render();
    try {
      if (!/\.(md|markdown|txt)$/i.test(f.name)) throw new Error('请选择 .md、.markdown 或 .txt 文件。');
      if (f.size > 200000) throw new Error('文件过大，请分段导入（最多 200,000 字节）。');
      const text = new TextDecoder('utf-8', {fatal: true}).decode(await f.arrayBuffer());
      if (ticket !== serial) return;
      textLimits(text);
      if (current().text && current().text !== text && !window.confirm('要用所选文件替换输入区的文字吗？')) return;
      edit(text);
    } catch (err) {
      if (ticket === serial) message(err instanceof TypeError ? '无法按 UTF-8 读取，请检查文件编码。' : err.message, true);
    }
  });
  for (const [id, entry] of [['entry-challenge', 'challenge'], ['entry-wp', 'wp_reproduction']]) {
    el(id).addEventListener('click', () => {
      if (entry === mode || !preparePlanEntrySwitch()) return;
      serial++; busy = false; mode = entry; restoreFile.value = '';
      message(current().plan && current().text !== current().planText ? '材料已修改，请重新转换。' : '');
      render(); field.focus();
    });
  }
  el('plan-example').addEventListener('click', () => {
    if (current().text && !window.confirm('用示例替换输入区的文字吗？')) return;
    edit(config[mode].example); field.focus();
  });
  el('plan-build').addEventListener('click', async () => {
    if (busy) return;
    const s = current(), text = s.text;
    try { textLimits(text); } catch (err) { message(err.message, true); return; }
    if (s.plan && text === s.planText) { message('已显示这份原文的工具步骤。'); render(true); return; }
    if (s.observations.some(x => x.trim()) && !window.confirm('重新转换会替换旧步骤和实测读数。请先导出要保留的笔记。继续吗？')) return;
    const ticket = ++serial;
    busy = 'build'; render(); message('只在本机整理步骤…');
    try {
      const result = await parseLocal(mode, text);
      if (ticket !== serial) return;
      s.plan = result; s.planText = text; s.index = 0; s.observations = []; s.checked = []; s.revision++;
      message('已整理 ' + result.steps.length + ' 步。参考材料和实际读数分开记录。');
      render(true);
    } catch (err) {
      if (ticket === serial) message(err instanceof TypeError || err instanceof SyntaxError ?
        '无法读取本机步骤服务，请检查进程版本后重试。' : err.message, true);
    } finally { if (ticket === serial) { busy = false; render(); } }
  });
  note.addEventListener('input', () => {
    const s = current();
    if (!s.plan || s.text !== s.planText) return;
    s.observations[s.index] = note.value; s.checked[s.index] = false; s.revision++;
    el('plan-state').textContent = '待现场确认';
    el('plan-next').disabled = false;
    if (s.index === s.plan.steps.length - 1) el('plan-next').textContent = '记录最后一步';
    syncSaving(); message('');
  });
  el('plan-back').addEventListener('click', () => {
    const s = current();
    if (s.index > 0) { s.index--; s.revision++; message(''); render(true); }
  });
  el('plan-to-coach').addEventListener('click', () => {
    const s = current();
    const step = s.plan?.steps[s.index];
    if (s.planText === s.text && coachKinds.has(step?.demo)) prepareObservationQuestion(step.demo);
  });
  el('plan-next').addEventListener('click', () => {
    const s = current();
    if (!s.plan || s.text !== s.planText) return;
    if (!(s.observations[s.index] || '').trim()) { message('先记录本次实际看到的读数或差异，再确认这一步。', true); note.focus(); return; }
    s.checked[s.index] = true; s.revision++;
    if (s.index + 1 < s.plan.steps.length) { s.index++; message('上一条观察已记录。请核对当前步骤。'); }
    else message('每一步都有个人核对记录，可导出笔记。这不代表平台已判定解题成功。');
    render(true);
  });
  function download(content, type, name) {
    const url = URL.createObjectURL(new Blob([content], {type})), link = document.createElement('a');
    link.href = url; link.download = name;
    try { link.click(); } finally { setTimeout(() => URL.revokeObjectURL(url), 1000); }
  }
  function markdownReport(s) {
    // Only static labels and validated numbers enter Markdown syntax. Indent each physical
    // line, even after CR or Unicode separators, so imports cannot end a CommonMark code block.
    const lines = ['# 工具核对记录', '', '此记录区分参考材料和个人观察；已确认仅指用户已记录，不代表平台判题。', ''];
    const origin = mode === 'challenge' ? '题面' : '参考 WP';
    function block(label, values) {
      lines.push(label, '');
      for (const value of values) {
        for (const line of value.split(/\r\n|[\r\n\u0085\u2028\u2029]/)) {
          lines.push('    ' + line.replace(/[\x00-\x08\x0b-\x1f\x7f-\x9f\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]/g,
            ch => '\\u' + ch.charCodeAt(0).toString(16).padStart(4, '0')));
        }
      }
      lines.push('');
    }
    block('材料标题', [s.plan.title]);
    for (const [i, step] of s.plan.steps.entries()) {
      lines.push('## 第 ' + (i + 1) + ' 步', '', '核对状态：' + (s.checked[i] ? '已确认个人读数' : '待现场确认'), '');
      block('目标', [step.goal]);
      block('工具', [step.tool]);
      block('界面操作', step.actions.length ? step.actions.map((x, j) => (j + 1) + '. ' + x) : ['待现场确认']);
      block('输入', step.inputs.length ? step.inputs : ['原文未给出']);
      block('原文引文（' + origin + '，第 ' + step.source.line + ' 行）', [step.source.quote]);
      block('参考预期（不是实测）', step.expected.length ? step.expected : ['原文未说明']);
      block('证据点', step.evidence.length ? step.evidence : ['待补充']);
      block('我的现场读数', [s.observations[i]?.trim() || '待现场确认']);
    }
    return lines.join('\n');
  }
  el('plan-report').addEventListener('click', () => {
    const s = current();
    if (!s.plan || s.planText !== s.text) return;
    try {
      download(markdownReport(s), 'text/markdown;charset=utf-8', mode === 'challenge' ? '题目核对记录.md' : 'WP核对记录.md');
      message('已请求下载 Markdown 核对记录。不含草稿、全文备份或截图；要完整保留本入口笔记，请另存 JSON。');
    } catch { message('Markdown 下载失败，笔记仍保留在本页。', true); }
  });
  el('plan-export').addEventListener('click', () => {
    const s = current();
    if (!s.text && !s.plan) return;
    try {
      const data = {version: 1, mode, draft: s.text, sourceText: s.planText, plan: s.plan,
        currentStep: s.plan?.steps[s.index].id ?? null,
        observations: (s.plan?.steps || []).map((step, i) => ({step: step.id, confirmed: !!s.checked[i], text: s.observations[i] || ''}))};
      const json = JSON.stringify(data, null, 2);
      if (new Blob([json]).size > maxBackup) { message('备份超过 8 MiB；请先另存过长的草稿，缩短后再备份。', true); return; }
      download(json, 'application/json;charset=utf-8', mode === 'challenge' ? '题目工具笔记.json' : 'WP复现笔记.json');
      s.offered = s.revision; syncSaving(); message('已请求下载含本入口原文与个人读数的 JSON。请在下载目录核对后确认。');
    } catch { message('下载失败，笔记仍保留在本页。', true); }
  });
  el('plan-saved').addEventListener('click', () => {
    const s = current();
    if (s.revision !== s.offered) return;
    s.saved = s.revision; syncSaving(); message('你已确认保存此入口的当前笔记。');
  });

  // Validate even optional keys: a backup is data, not an alternate plan generator.
  function keysMatch(obj, required, optional = []) {
    return obj !== null && typeof obj === 'object' && !Array.isArray(obj) &&
      required.every(k => Object.hasOwn(obj, k)) &&
      Object.keys(obj).every(k => required.includes(k) || optional.includes(k));
  }
  const scalarKeys = ['id', 'goal', 'tool', 'confidence'];
  const listKeys = ['actions', 'inputs', 'expected', 'evidence'];
  function checkBackup(data) {
    const bad = () => { throw new Error('备份格式或步骤记录无效；请选择本工作台导出的 JSON 备份。'); };
    if (!keysMatch(data, ['version','mode','draft','sourceText','plan','observations'], ['currentStep'])) bad();
    if (data.version !== 1) throw new Error('不支持此备份版本；请使用兼容版本的工作台。');
    if (!Object.hasOwn(config, data.mode) || typeof data.draft !== 'string' ||
        typeof data.sourceText !== 'string' || !Array.isArray(data.observations)) bad();
    if (data.mode !== mode) throw new Error('入口不匹配：请先切换到「' +
      (data.mode === 'challenge' ? '题目解题' : 'WP 复现') + '」，再选择这份备份。');
    if (data.plan === null) {
      if (!data.draft || data.sourceText !== '' || data.observations.length || data.currentStep != null) bad();
      return 0;
    }
    textLimits(data.sourceText);
    const plan = data.plan;
    if (!keysMatch(plan, ['version','mode','title','steps']) || !validPlan(plan, mode) ||
        data.observations.length !== plan.steps.length) bad();
    for (const [i, s] of plan.steps.entries()) {
      const record = data.observations[i];
      if (!keysMatch(s, [...scalarKeys, ...listKeys, 'source'], ['demo']) ||
          s.id !== 'step-' + (i + 1) || (Object.hasOwn(s, 'demo') && !coachKinds.has(s.demo)) ||
          !keysMatch(s.source, ['kind','line','quote']) || s.source.kind !== (mode === 'challenge' ? 'challenge' : 'wp') ||
          !keysMatch(record, ['step','text','confirmed']) || record.step !== s.id ||
          typeof record.text !== 'string' || record.text.length > 2000 || typeof record.confirmed !== 'boolean' ||
          (record.confirmed && !record.text.trim())) bad();
    }
    if (Object.hasOwn(data, 'currentStep')) {
      const index = plan.steps.findIndex(s => s.id === data.currentStep);
      if (index === -1) bad();
      return index;
    }
    // v0.5.0 / v0.5.1 stored confirmations but not the current card.
    const firstOpen = data.observations.findIndex(o => !o.confirmed);
    return firstOpen < 0 ? plan.steps.length - 1 : firstOpen;
  }
  function sameCards(saved, rebuilt) {
    return rebuilt.title === saved.title && rebuilt.steps.length === saved.steps.length && rebuilt.steps.every((s, i) => {
      const old = saved.steps[i];
      return scalarKeys.every(k => s[k] === old[k]) && s.demo === old.demo &&
        ['kind','line','quote'].every(k => s.source[k] === old.source[k]) &&
        listKeys.every(k => s[k].length === old[k].length && s[k].every((value, j) => value === old[k][j]));
    });
  }
  restoreFile.addEventListener('change', () => {
    serial++; busy = false; render();
    restoreMessage(restoreFile.files[0] ? '已选备份；点击恢复后才读取和核对。' : '');
  });
  el('plan-restore').addEventListener('click', async () => {
    const f = restoreFile.files?.[0];
    if (busy || !f) return;
    const s = current(), revision = s.revision, ticket = ++serial;
    function unchanged() {
      if (ticket !== serial) return false;
      if (revision !== s.revision) {
        restoreMessage('恢复期间笔记或步骤已更改，已保留当前进度。若仍要恢复，请再点一次。');
        return false;
      }
      return true;
    }
    try {
      busy = 'restore'; render(); restoreMessage('正在本机核对备份…');
      if (!/\.json$/i.test(f.name) || !f.size || f.size > maxBackup) throw new Error('请选择不超过 8 MiB 的非空 JSON 备份。');
      const bytes = await f.arrayBuffer();
      if (!unchanged()) return;
      if (bytes.byteLength > maxBackup) throw new Error('备份超过 8 MiB。');
      let data;
      try { data = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(bytes)); }
      catch { throw new Error('无法读取 UTF-8 JSON 备份；请检查文件是否完整。'); }
      const index = checkBackup(data);
      // Rebuild only from the source that generated the saved cards (not a newer draft).
      // The backup's actions and demo identifiers are never mounted or handed to a model.
      const plan = data.plan ? await parseLocal(mode, data.sourceText) : null;
      if (!unchanged()) return;
      if (plan && !sameCards(data.plan, plan)) throw new Error('备份中的步骤与本机按原文重建的步骤不一致，未恢复。请检查文件或使用生成备份时的版本。');
      if ((s.text || s.plan) && !window.confirm('恢复将替换本入口现有的原文、步骤和个人读数，其他入口和截图指导不变。继续吗？')) {
        restoreMessage('已取消恢复，当前笔记未变。'); return;
      }
      s.text = data.draft; s.planText = data.sourceText; s.plan = plan; s.index = index;
      s.observations = data.observations.map(o => o.text); s.checked = data.observations.map(o => o.confirmed);
      s.revision++; s.saved = s.revision; s.offered = -1; restoreFile.value = '';
      restoreMessage('已从备份恢复。' + (!plan ? '这份备份只有草稿，尚未生成步骤。' : s.text !== s.planText ?
        '当前草稿与原步骤不同；旧步骤和读数仍保留在 JSON 中。' : '继续第 ' + (index + 1) + ' 步。需要演示时请重新选择本地材料。'));
      render(true);
    } catch (err) {
      if (unchanged()) restoreMessage(err instanceof TypeError || err instanceof SyntaxError ?
        '无法核对本机步骤服务，未覆盖当前笔记。' : err.message, true);
    } finally { if (ticket === serial) { busy = false; render(); } }
  });
  render();
})();
