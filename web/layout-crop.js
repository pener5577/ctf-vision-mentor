'use strict';

// All layout selection is local. The only transport-facing method is captureSpec().
(function () {
  const STORE = 'mentor.fixed-regions.v1';
  const LIMIT = 100;
  const keys = ['x', 'y', 'width', 'height'];
  // Measured on web/practice/evidence/cyberchef-to-hex.png, not a universal layout.
  const referenceRegions = [
    {name: 'Input 开头', rect: {x: 632, y: 78, width: 626, height: 92}},
    {name: 'Output 开头', rect: {x: 632, y: 465, width: 626, height: 92}},
  ].map(r => ({...r, tool: 'CyberChef', layout: '示例 · 三栏布局', width: 1260, height: 800}));
  const clean = text => String(text || '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, 48);

  function mount(doc, onChanged) {
    const get = id => doc.getElementById('capture-' + id);
    const box = get('controls'), toggle = get('region-toggle'), editor = get('editor');
    const layout = get('layout'), name = get('name'), presets = get('preset'), saved = get('saved');
    const knownLayouts = get('known-layouts');
    const canvas = get('region-preview'), size = get('region-size'), status = get('region-status');
    const confirm = get('region-save'), remember = get('region-remember'), refresh = get('refresh');
    const coords = keys.map(get);
    const planner = window.MentorCaptureRegion.plan;
    let ctx = {manual: true, busy: false, source: null, tool: '', width: 0, height: 0, sourceId: null};
    let confirmed = '', note = '', records = [], matches = [], matchKey, snapshot = null, drag = null;
    let draftWidth = 0, draftHeight = 0;

    // Store only explicit names, source dimensions and rectangles. No image data or source identifiers.
    try {
      const raw = window.localStorage.getItem(STORE);
      const list = raw && raw.length <= 128000 ? JSON.parse(raw) : [];
      if (Array.isArray(list)) records = list.slice(-LIMIT).filter(r => {
        if (!r || ![r.tool, r.layout, r.name].every(s => typeof s === 'string' && s && clean(s) === s) || !r.rect) return false;
        try { planner(r.width, r.height, r.rect); return true; } catch { return false; }
      }).map(({tool, layout, name, width, height, rect}) => ({
        tool, layout, name, width, height, rect: Object.fromEntries(keys.map(k => [k, rect[k]]))
      }));
    } catch { /* A storage-restricted browser still supports this session. */ }

    const hasSource = () => Boolean(ctx.source && ctx.width > 0 && ctx.height > 0);
    const active = () => ctx.manual && toggle.checked;
    const canEdit = () => active() && hasSource() && !ctx.busy;
    function nativeSizeMatches() {
      if (!hasSource()) return false;
      const s = ctx.source;
      return (s.videoWidth ?? s.naturalWidth ?? s.width) === ctx.width &&
        (s.videoHeight ?? s.naturalHeight ?? s.height) === ctx.height;
    }
    function currentPlan() {
      const rect = Object.fromEntries(keys.map((k, i) => [k, coords[i].valueAsNumber]));
      try {
        // Match the normal window path's upper bounds, but never upscale a small ROI.
        const edge = Math.max(rect.width, rect.height);
        const limit = Math.max(1, Math.floor(Math.min(3840, edge * Math.min(1, Math.sqrt(8294400 / (rect.width * rect.height))))));
        return planner(ctx.width, ctx.height, rect, limit);
      } catch { return null; }
    }
    function mark(p) {
      return JSON.stringify([ctx.tool, ctx.sourceId, ctx.width, ctx.height, clean(layout.value), clean(name.value), ...keys.map(k => p[k])]);
    }
    function assignRect(p) { keys.forEach((k, i) => { coords[i].value = p ? p[k] : ''; }); }
    function forgetConfirmation() { confirmed = ''; note = ''; }
    function updateSaved(force) {
      const group = [ctx.tool, clean(layout.value), ctx.width, ctx.height];
      const key = JSON.stringify(group);
      if (!force && key === matchKey) return;
      matchKey = key;
      const family = new Map();
      for (const r of [...referenceRegions, ...records]) {
        if (r.tool === ctx.tool && r.width === ctx.width && r.height === ctx.height)
          family.set(JSON.stringify([r.layout, r.name]), r); // A user's calibrated region wins.
      }
      matches = Array.from(family.values()).filter(r => !group[1] || r.layout === group[1]);
      const option = (value, label) => {
        const opt = doc.createElement('option'); opt.value = value; opt.textContent = label; return opt;
      };
      const names = new Set(Array.from(family.values(), r => r.layout));
      knownLayouts.replaceChildren(...Array.from(names, v => option(v, v)));
      saved.replaceChildren(option('', matches.length ? '选择匹配的区域…' : '没有匹配的区域'));
      matches.forEach((r, i) => saved.append(option(String(i), group[1] ? r.name : r.layout + ' / ' + r.name)));
    }
    function grabPreview() {
      snapshot = null;
      if (!active() || !nativeSizeMatches()) return;
      try {
        const scale = Math.min(1, 640 / ctx.width, 260 / ctx.height);
        const thumb = doc.createElement('canvas');
        thumb.width = Math.max(1, Math.round(ctx.width * scale));
        thumb.height = Math.max(1, Math.round(ctx.height * scale));
        thumb.getContext('2d').drawImage(ctx.source, 0, 0, thumb.width, thumb.height);
        snapshot = thumb;
      } catch { /* No whole-image fallback when the source is unavailable. */ }
    }
    function paint() {
      canvas.hidden = !snapshot;
      if (!snapshot) { canvas.width = canvas.height = 1; return; }
      if (canvas.width !== snapshot.width) canvas.width = snapshot.width;
      if (canvas.height !== snapshot.height) canvas.height = snapshot.height;
      const c = canvas.getContext('2d'), w = canvas.width, h = canvas.height;
      c.clearRect(0, 0, w, h);
      c.drawImage(snapshot, 0, 0);
      const p = currentPlan();
      if (!p) return;
      const x = p.x * w / ctx.width, y = p.y * h / ctx.height;
      const rw = p.width * w / ctx.width, rh = p.height * h / ctx.height;
      c.fillStyle = 'rgba(0,0,0,.58)';
      for (const band of [[0, 0, w, y], [0, y + rh, w, h - y - rh], [0, y, x, rh], [x + rw, y, w - x - rw, rh]]) c.fillRect(...band);
      c.strokeStyle = '#94ffdf'; c.lineWidth = 2; c.strokeRect(x, y, rw, rh);
    }
    function display() {
      const opened = active(), editable = canEdit(), p = opened && currentPlan();
      box.hidden = !ctx.manual || (!hasSource() && !toggle.checked);
      editor.hidden = !opened;
      toggle.disabled = ctx.busy || !ctx.manual;
      for (const input of [layout, name, presets, ...coords, refresh]) input.disabled = !editable;
      updateSaved();
      saved.disabled = !editable || !matches.length;
      const valid = Boolean(p && snapshot && nativeSizeMatches());
      const fixed = Boolean(valid && mark(p) === confirmed);
      confirm.disabled = !editable || !valid;
      remember.disabled = !editable || !fixed || !ctx.tool || !clean(layout.value) || !clean(name.value);
      size.textContent = hasSource() ? '窗口 ' + ctx.width + '×' + ctx.height : '';
      let message = '当前发送整张画面。';
      if (opened && !hasSource()) message = '等待窗口或截图；恢复后须重新确认，不会发送整图。';
      else if (opened && !snapshot) message = '尚无可核对的本地预览，请刷新预览。';
      else if (opened && !p) message = '请拖选区域、选择预设或输入窗口内的整数坐标，再确认发送范围。';
      else if (opened) {
        const pct = (100 * p.width * p.height / (ctx.width * ctx.height)).toFixed(1);
        message = (fixed ? '已确认' : '待确认，不能发送') + '：仅发送 ' + p.outWidth + '×' + p.outHeight +
          '；选区占原图 ' + pct + '% 像素（不是 token 比例）。';
      }
      if (note) message += ' ' + note;
      if (status.textContent !== message) status.textContent = message;
    }
    function notify(redraw = false) {
      if (redraw) paint();
      display();
      onChanged();
    }
    function sync(next) {
      const changed = ['source', 'sourceId', 'width', 'height', 'tool', 'manual'].some(k => next[k] !== ctx[k]);
      ctx = {...next};
      if (changed) {
        drag = null; forgetConfirmation(); presets.value = ''; saved.value = '';
        // Draft coordinates may remain between same-sized sources; confirmation never does.
        if (hasSource()) {
          if (ctx.width !== draftWidth || ctx.height !== draftHeight) assignRect(null);
          draftWidth = ctx.width; draftHeight = ctx.height;
        }
        grabPreview(); paint();
      }
      display();
    }
    function captureSpec() {
      if (!active()) return null;
      const p = currentPlan();
      if (!p || !snapshot || !nativeSizeMatches() || confirmed !== mark(p)) throw new Error('固定区域未核对或画面已变化，请重新确认发送范围。');
      return {plan: p, label: [clean(layout.value), clean(name.value)].filter(Boolean).join(' / ') || '手选区域'};
    }
    function allowSend() {
      try { captureSpec(); return true; } catch { return false; }
    }
    function reset() {
      toggle.checked = false; drag = null; forgetConfirmation();
      draftWidth = draftHeight = 0;
      layout.value = name.value = presets.value = saved.value = ''; assignRect(null);
      snapshot = null; paint(); display();
    }

    toggle.addEventListener('change', () => { drag = null; forgetConfirmation(); grabPreview(); notify(true); });
    [layout, name, ...coords].forEach(input => input.addEventListener('input', () => {
      forgetConfirmation(); saved.value = '';
      if (coords.includes(input)) presets.value = '';
      notify(coords.includes(input));
    }));
    refresh.addEventListener('click', () => { if (canEdit()) { forgetConfirmation(); grabPreview(); notify(true); } });
    presets.addEventListener('change', () => {
      if (!canEdit()) return;
      const w = ctx.width, h = ctx.height, mx = Math.floor(w / 2), my = Math.floor(h / 2);
      const l = Math.floor(w / 4), t = Math.floor(h / 4);
      const choices = {left: [0, 0, Math.max(1, mx), h], right: [mx, 0, w - mx, h],
        bottom: [0, my, w, h - my], center: [l, t, w - 2 * l, h - 2 * t]};
      const choice = choices[presets.value];
      forgetConfirmation(); saved.value = '';
      assignRect(choice && Object.fromEntries(keys.map((k, i) => [k, choice[i]])));
      notify(true);
    });
    saved.addEventListener('change', () => {
      if (!canEdit() || saved.value === '') return;
      const r = matches[Number(saved.value)];
      if (!r) return;
      layout.value = r.layout; name.value = r.name; assignRect(r.rect); presets.value = ''; forgetConfirmation();
      grabPreview(); notify(true);
    });
    confirm.addEventListener('click', () => {
      if (!canEdit() || !nativeSizeMatches() || !snapshot) return;
      const p = currentPlan();
      if (p) { confirmed = mark(p); note = ''; notify(); }
    });
    remember.addEventListener('click', () => {
      if (remember.disabled || !allowSend()) return;
      const r = {tool: ctx.tool, layout: clean(layout.value), name: clean(name.value), width: ctx.width, height: ctx.height,
        rect: Object.fromEntries(keys.map((k, i) => [k, coords[i].valueAsNumber]))};
      records = records.filter(old => !['tool', 'layout', 'name', 'width', 'height'].every(k => old[k] === r[k])).concat(r).slice(-LIMIT);
      try { window.localStorage.setItem(STORE, JSON.stringify(records)); note = '已在本浏览器记住选区。'; }
      catch { note = '浏览器存储不可用，此区域仅在本次打开期间可复用。'; }
      updateSaved(true); notify();
    });
    function point(event) {
      const b = canvas.getBoundingClientRect();
      const edge = (v, max) => Math.max(0, Math.min(max, Math.round(v)));
      return {x: edge((event.clientX - b.left) * ctx.width / b.width, ctx.width),
        y: edge((event.clientY - b.top) * ctx.height / b.height, ctx.height)};
    }
    function dragTo(event) {
      if (!drag || drag.id !== event.pointerId || !canEdit()) return;
      const b = point(event), x = Math.min(drag.x, b.x), y = Math.min(drag.y, b.y);
      const width = Math.abs(drag.x - b.x), height = Math.abs(drag.y - b.y);
      assignRect(width && height ? {x, y, width, height} : null);
      paint(); display();
    }
    canvas.addEventListener('pointerdown', event => {
      if (!canEdit() || !snapshot || event.button !== 0 || drag) return;
      canvas.setPointerCapture(event.pointerId);
      drag = {...point(event), id: event.pointerId}; forgetConfirmation();
      assignRect(null); presets.value = saved.value = ''; notify(true);
    });
    canvas.addEventListener('pointermove', dragTo);
    canvas.addEventListener('pointerup', event => {
      if (drag && drag.id === event.pointerId) { dragTo(event); drag = null; notify(); }
    });
    function cancelDrag(event) {
      if (!drag || drag.id !== event.pointerId) return;
      drag = null; forgetConfirmation(); assignRect(null); notify(true);
    }
    canvas.addEventListener('pointercancel', cancelDrag);
    canvas.addEventListener('lostpointercapture', cancelDrag);
    return {sync, captureSpec, allowSend, reset};
  }
  window.MentorLayoutCrop = Object.freeze({mount});
})();
