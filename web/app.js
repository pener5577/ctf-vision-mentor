'use strict';

const element = (id) => document.getElementById(id);
const form = element('coach-form');
const dropzone = element('dropzone');
const picker = element('image-file');
const preview = element('preview');
const video = element('window-preview');
const chooseWindow = element('choose-window');
const stopWindow = element('stop-window');
const canShare = Boolean(navigator.mediaDevices?.getDisplayMedia);
const question = element('question');
const tool = element('tool');
const submit = element('submit');
const reset = element('reset');
const exportWp = element('export-wp');
const wpRounds = [];
const confirmSaved = element('confirm-wp-saved');
// A download request cannot tell us whether the user actually saved the ZIP.
let offeredRounds = 0;
let savedRounds = 0;
const errorBox = element('error');
const acceptedTypes = new Set(['image/png', 'image/jpeg', 'image/webp']);
const maxImageBytes = 6 * 1024 * 1024;
const modeManual = element('mode-manual');
const modeAuto = element('mode-auto');
const inspector = new ImageInspector(element('inspector-canvas'), element('inspector-state'));
const viewButtons = Array.from(document.querySelectorAll('[data-action]'));
let autoMode = false;
let screenshot = '';
let history = [];
let turns = 0;
let version = 0;
let reading = false;
let sending = false;
let configured = null;
const profileSelect = element('profile');
let profiles = [];
let activeProfile = null;
let stream = null;
let selectingWindow = false;
let uploadedImage = null;
const sendAgain = element('capture-send-again');
let lastCropKey = null, repeatOffered = false;
const layoutCrop = window.MentorLayoutCrop.mount(document, () => {
  repeatOffered = false;
  updateControls();
});

function syncCaptureSource() {
  const live = !autoMode && liveFrameReady();
  const source = autoMode ? null : live ? video : uploadedImage;
  const width = live ? video.videoWidth : source?.naturalWidth || 0;
  const height = live ? video.videoHeight : source?.naturalHeight || 0;
  layoutCrop.sync({tool: tool.value, source, width, height, sourceId: version,
    busy: sending || reading || selectingWindow, manual: !autoMode});
  return {source, width, height};
}

function liveFrameReady() {
  const track = stream?.getVideoTracks()[0];
  return Boolean(track && track.readyState === 'live' && track.enabled && !track.muted && !video.paused && video.readyState >= 2 && video.videoWidth && video.videoHeight);
}

function displayError(message = '') {
  errorBox.textContent = message;
  errorBox.hidden = !message;
}

function warnBeforeUnload(event) {
  event.preventDefault();
  event.returnValue = true;
}

function updateWpStatus() {
  const total = wpRounds.length;
  const pending = total - savedRounds;
  const awaitingCheck = pending > 0 && offeredRounds === total;
  element('wp-notice').hidden = !total;
  confirmSaved.hidden = !awaitingCheck;
  element('wp-status').textContent = !total ? '' : awaitingCheck
    ? `已请求下载含 ${total} 轮记录的 ZIP。请在下载目录中确认文件已保存。`
    : pending ? `有 ${pending} 轮记录尚未确认保存。离开前请导出 WP。`
    : `你已确认保存全部 ${total} 轮记录。`;
  if (pending) window.addEventListener('beforeunload', warnBeforeUnload);
  else window.removeEventListener('beforeunload', warnBeforeUnload);
}

function updateControls() {
  syncCaptureSource();
  exportWp.disabled = sending || !wpRounds.length;
  const ready = autoMode ? Boolean(inspector.image) : Boolean(screenshot || liveFrameReady());
  submit.disabled = !ready || sending || reading || selectingWindow || configured !== true ||
    (!autoMode && !layoutCrop.allowSend());
  if (!sending && (submit.disabled || question.value.trim() || autoMode)) repeatOffered = false;
  sendAgain.hidden = element('capture-repeat-note').hidden = !repeatOffered || sending;
  sendAgain.disabled = !repeatOffered || submit.disabled;
  profileSelect.disabled = sending || !profiles.some(p => p.configured && p.id !== activeProfile?.id);
  reset.disabled = sending || (!turns && !screenshot && !stream && !selectingWindow && !reading && !question.value && !tool.value);
  for (const control of [tool, question, picker, element('choose-image'), element('remove-image')]) {
    control.disabled = sending;
  }
  chooseWindow.disabled = sending || selectingWindow || !canShare;
  chooseWindow.hidden = autoMode;
  tool.closest('.field').hidden = autoMode;
  modeManual.disabled = modeAuto.disabled = sending;
  modeManual.setAttribute('aria-pressed', String(!autoMode));
  modeAuto.setAttribute('aria-pressed', String(autoMode));
  element('choose-image').textContent = autoMode ? '选择练习图片' : '上传截图';
  element('inspector-controls').hidden = !autoMode || !inspector.image;
  const allowed = inspector.allowedActions();
  for (const button of viewButtons) button.disabled = sending || !allowed.includes(button.dataset.action);
  chooseWindow.textContent = selectingWindow ? '正在选择窗口…' : stream ? '更换窗口' : '选择工具窗口';
  stopWindow.hidden = !stream;
  element('submit-label').textContent = sending ? '导师正在看图…' : '下一步';
}

function targetName(profile) {
  if (!profile) return '';
  return [profile.label, profile.model !== profile.label ? profile.model : '', profile.destination].filter(Boolean).join(' · ');
}

function showProfile(profile) {
  activeProfile = profile;
  configured = profile?.configured === true;
  profileSelect.value = profile?.id || '';
  const status = element('status');
  status.classList.toggle('ready', configured);
  status.lastElementChild.textContent = configured ? '已配置' : '离线可用';
  const protocol = profile?.transport === 'pi' ? 'Pi AI' : '兼容 API';
  const provider = profile?.provider && profile.provider !== 'openai-compatible' ? profile.provider : '';
  element('profile-detail').textContent = configured
    ? [protocol, provider, profile.destination, '仅点击「下一步」时请求'].filter(Boolean).join(' · ')
    : profile?.issue || '未配置可用的视觉模型；仍可浏览和搜索练习。';
  element('send-note').textContent = configured
    ? `发送至：${targetName(profile)}。点击「下一步」才会发送本帧、问题和近期文字对话。`
    : '离线浏览不会发送图片。请先在服务端配置模型，再进行截图问答。';
  updateControls();
}

function loadProfiles(data) {
  if (typeof data?.configured !== 'boolean') throw new Error();
  // An older server only exposes configured/model and expects no profile ID.
  profiles = Array.isArray(data.profiles)
    ? data.profiles.filter(p => p && typeof p.id === 'string' && p.id && typeof p.label === 'string' && typeof p.configured === 'boolean')
    : [{ id: '', label: '默认模型', model: data.model, configured: data.configured, transport: 'compatible' }];
  const initial = profiles.find(p => p.id === data.default_profile) || profiles.find(p => p.configured) || profiles[0] || null;
  const options = profiles.map(p => {
    const option = document.createElement('option');
    option.value = p.id;
    option.disabled = !p.configured;
    option.textContent = [p.label, p.model !== p.label ? p.model : '', !p.configured ? '不可用' : ''].filter(Boolean).join(' · ');
    return option;
  });
  if (!options.length) {
    const placeholder = document.createElement('option');
    placeholder.value = '';
    placeholder.textContent = '暂无模型配置';
    options.push(placeholder);
  }
  profileSelect.replaceChildren(...options);
  showProfile(initial);
}

async function checkStatus() {
  try {
    const res = await fetch('/api/status');
    if (!res.ok) throw new Error();
    loadProfiles(await res.json());
  } catch {
    loadProfiles({configured: false, profiles: []});
    element('status').lastElementChild.textContent = '状态未知';
    element('profile-detail').textContent = '无法读取本机服务状态；请检查进程并刷新页面。';
  }
  updateControls();
}

profileSelect.addEventListener('change', () => {
  const next = profiles.find(p => p.configured && p.id === profileSelect.value);
  if (sending || !next || next.id === activeProfile?.id) {
    profileSelect.value = activeProfile?.id || '';
    return;
  }
  const hasWork = turns || history.length || screenshot || stream || selectingWindow || reading || question.value || tool.value;
  if (hasWork) {
    const pending = wpRounds.length - savedRounds;
    const warning = pending ? `还有 ${pending} 轮记录尚未确认保存；请先导出 WP。\n` : '';
    if (!window.confirm(`${warning}切换至「${targetName(next)}」将新建练习并清空当前截图、问题和对话，不会向新模型转发旧内容。继续吗？`)) {
      profileSelect.value = activeProfile?.id || '';
      return;
    }
    clearExercise(autoMode);
  }
  showProfile(next);
  profileSelect.focus();
  element('announcement').textContent = `本轮连接已切换为 ${targetName(next)}。`;
});

function readImage(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error('无法读取文件，请重新选择截图。'));
    reader.readAsDataURL(file);
  });
}

async function selectImage(file) {
  if (sending || !file) return;
  removeImage();
  const selection = version;
  if (!acceptedTypes.has(file.type) || !file.size || file.size > maxImageBytes) {
    displayError('请选择不超过 6 MiB 的 PNG、JPEG 或 WebP 图片。');
    updateControls();
    return;
  }
  reading = true;
  updateControls();
  try {
    const data = await readImage(file);
    const image = new Image();
    image.src = data;
    await image.decode();
    if (selection !== version) return;
    screenshot = data;
    if (autoMode) {
      inspector.load(image);
    } else {
      uploadedImage = image;
      preview.src = data;
      preview.hidden = false;
    }
    dropzone.classList.add('has-image');
    element('empty-image').hidden = true;
    element('image-actions').hidden = false;
    element('file-name').textContent = file.name || '粘贴的截图';
    element('image-info').textContent = `${image.naturalWidth} × ${image.naturalHeight} · ${Math.ceil(file.size / 1024)} KiB`;
    element('source-note').textContent = autoMode ? '点击「下一步」时，导师会根据当前视图演示一次图片查看操作。' : '本轮使用已选图片。画面改变后，请上传或粘贴新截图。';
    element('announcement').textContent = '已选好本轮截图。';
  } catch {
    if (selection === version) displayError('图片无法读取，请换一张有效的截图。');
  } finally {
    if (selection === version) {
      reading = false;
      updateControls();
    }
  }
}

function removeImage() {
  ++version;
  lastCropKey = null;
  repeatOffered = false;
  reading = false;
  selectingWindow = false;
  if (stream) stream.getTracks().forEach((track) => track.stop());
  stream = null;
  uploadedImage = null;
  video.srcObject = null;
  video.hidden = true;
  screenshot = '';
  inspector.clear();
  preview.removeAttribute('src');
  preview.hidden = true;
  dropzone.classList.remove('has-image');
  element('empty-image').hidden = false;
  element('image-actions').hidden = true;
  element('file-name').textContent = '';
  element('image-info').textContent = '';
  picker.value = '';
  element('drop-heading').textContent = autoMode ? '选择要分析的本地图片' : '选择你正在操作的工具窗口';
  element('drop-hint').textContent = autoMode ? '从原图开始，每次观察一次变化。' : '每次点击「下一步」时，导师都会看一张新截图。';
  element('source-note').textContent = autoMode || canShare ? '也可以拖入或粘贴图片。支持 PNG、JPEG、WebP，最大 6 MiB。' : '当前浏览器无法共享窗口。可上传或粘贴 PNG、JPEG、WebP 截图，最大 6 MiB。';
  displayError();
  updateControls();
}

function showStreamState() {
  if (stream) {
    element('source-note').textContent = liveFrameReady() ? '窗口正在本地预览。点击「下一步」将截取此刻的画面。' : '正在等待窗口画面。请检查共享窗口是否可见。';
  }
  updateControls();
}

chooseWindow.addEventListener('click', async () => {
  if (autoMode || sending || selectingWindow || !canShare) return;
  removeImage();
  const selection = version;
  selectingWindow = true;
  updateControls();
  let chosen = null;
  try {
    chosen = await navigator.mediaDevices.getDisplayMedia({video: {displaySurface: 'window'}, audio: false, monitorTypeSurfaces: 'exclude', surfaceSwitching: 'exclude'});
    if (selection !== version) {
      chosen.getTracks().forEach((track) => track.stop());
      return;
    }
    const track = chosen.getVideoTracks()[0];
    if (!track || track.readyState !== 'live' || track.getSettings().displaySurface === 'monitor') throw new Error('请选择单个工具窗口或工具标签页。');
    stream = chosen;
    track.addEventListener('ended', () => {
      if (stream !== chosen) return;
      removeImage();
      element('source-note').textContent = '窗口共享已结束，请重新选窗口或上传截图。';
    });
    track.addEventListener('mute', showStreamState);
    track.addEventListener('unmute', showStreamState);
    video.srcObject = stream;
    video.hidden = false;
    element('empty-image').hidden = true;
    dropzone.classList.add('has-image');
    element('image-info').textContent = '窗口实时预览';
    await video.play();
  } catch (err) {
    if (chosen) chosen.getTracks().forEach((track) => track.stop());
    if (selection !== version) return;
    removeImage();
    displayError(err.name === 'NotAllowedError' || err.name === 'AbortError' ? '没有选择可共享的窗口。可重新选择或上传截图。' : err.name === 'Error' ? err.message : '无法读取窗口画面。请重新选择或上传截图。');
  } finally {
    if (selection === version) selectingWindow = false;
    showStreamState();
  }
});

for (const event of ['loadeddata', 'playing', 'resize', 'pause', 'emptied']) video.addEventListener(event, showStreamState);
stopWindow.addEventListener('click', () => {
  removeImage();
  element('source-note').textContent = '窗口共享已停止。';
});
window.addEventListener('pagehide', removeImage);
element('choose-image').addEventListener('click', () => picker.click());
picker.addEventListener('change', () => {
  const file = picker.files[0];
  picker.value = '';
  selectImage(file);
});
element('remove-image').addEventListener('click', removeImage);
question.addEventListener('input', updateControls);
tool.addEventListener('change', updateControls);
document.addEventListener('paste', (event) => {
  if (sending) return;
  const item = Array.from(event.clipboardData?.items || []).find((candidate) => candidate.type.startsWith('image/'));
  if (item) {
    event.preventDefault();
    selectImage(item.getAsFile());
  }
});
for (const type of ['dragover', 'drop']) {
  window.addEventListener(type, (event) => {
    if (Array.from(event.dataTransfer?.types || []).includes('Files')) event.preventDefault();
  });
}
dropzone.addEventListener('dragover', (event) => {
  event.preventDefault();
  if (!sending) dropzone.classList.add('dragging');
});
dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragging'));
dropzone.addEventListener('drop', (event) => {
  event.preventDefault();
  dropzone.classList.remove('dragging');
  selectImage(event.dataTransfer.files[0]);
});

function appendTurn(context, reply, image) {
  wpRounds.push({ context, reply, image });
  updateWpStatus();
  turns += 1;
  element('round-count').textContent = `${turns} 轮`;
  const entry = document.createElement('article');
  entry.className = 'turn';
  const heading = document.createElement('h3');
  heading.textContent = `第 ${turns} 轮`;
  const asked = document.createElement('p');
  asked.className = 'turn-question';
  asked.textContent = context;
  const answer = document.createElement('p');
  answer.className = 'turn-reply';
  answer.textContent = reply;
  entry.append(heading, asked, answer);
  element('coach-empty').hidden = true;
  element('conversation').hidden = false;
  element('conversation').append(entry);
  element('announcement').textContent = `第 ${turns} 轮导师反馈已就绪。`;
  if (window.matchMedia('(max-width: 760px)').matches) entry.scrollIntoView({ block: 'start' });
}

for (const button of viewButtons) {
  button.addEventListener('click', () => {
    if (!autoMode || sending || !inspector.image) return;
    element('announcement').textContent = inspector.apply(button.dataset.action);
    updateControls();
  });
}

function encodeCanvas(canvas) {
  const maxLength = 4 * Math.ceil(maxImageBytes / 3);
  for (const [format, quality] of [['image/png'], ['image/jpeg', .9], ['image/jpeg', .68]]) {
    const data = canvas.toDataURL(format, quality);
    if (data.startsWith('data:image/') && data.length - data.indexOf(',') - 1 <= maxLength) return data;
  }
  throw new Error('当前画面较大，请缩小窗口或选择精简截图再试。');
}

function captureWindow() {
  if (!liveFrameReady()) throw new Error('窗口尚无可用画面，请重新选择工具窗口。');
  const canvas = document.createElement('canvas');
  const scale = Math.min(1, 3840 / Math.max(video.videoWidth, video.videoHeight), Math.sqrt(8294400 / (video.videoWidth * video.videoHeight)));
  canvas.width = Math.max(1, Math.round(video.videoWidth * scale));
  canvas.height = Math.max(1, Math.round(video.videoHeight * scale));
  canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
  return encodeCanvas(canvas);
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (submit.disabled || sending || configured !== true) return;
  displayError();
  const currentQuestion = question.value.trim();
  const currentTool = autoMode ? '内置图片查看器' : tool.value;
  const forceRepeat = repeatOffered && event.submitter === sendAgain;
  repeatOffered = false;
  sending = true;
  updateControls();
  try {
    // A resize event can still be queued. Read the source dimensions again *before* taking the frame.
    const {source, width, height} = syncCaptureSource();
    const region = autoMode ? null : layoutCrop.captureSpec();
    const image = region?.pair ? encodeCanvas(window.MentorCaptureRegion.renderPairCanvas(source, region.pair, document))
      : region ? encodeCanvas(window.MentorCaptureRegion.renderCanvas(source, region.plan, document))
      : autoMode ? encodeCanvas(inspector.canvas) : stream ? captureWindow() : screenshot;
    if (!image) throw new Error('请先选择工具窗口或截图。');
    const cropKey = region && JSON.stringify([version, currentTool, width, height, region.layout || '', region.labels || region.label, region.pair || region.plan]);
    // Compare only the just-encoded ROI with the immediately preceding successful frame.
    // No fuzzy matching (small changes can be the result); no additional stored copy of the image.
    if (cropKey && cropKey === lastCropKey && !currentQuestion && !forceRepeat &&
        image === wpRounds[wpRounds.length - 1]?.image) {
      repeatOffered = true;
      return;
    }
    const payload = { image, question: currentQuestion, tool: currentTool, history };
    if (region?.pair) {
      const horizontal = region.pair.direction === 'horizontal';
      const parts = region.pair.parts.map((p, i) => {
        const side = horizontal ? ['左', '右'][i] : ['上', '下'][i];
        return `${side}：${region.labels[i]}（源坐标 ${p.x},${p.y}；${p.width}×${p.height}）`;
      });
      payload.frame_context = [region.layout, `原图 ${width}×${height}，两块独立选区拼图，并非原图中的相邻区域。${parts.join('；')}`].filter(Boolean).join('；');
    } else if (region) {
      const p = region.plan;
      payload.frame_context = `${region.label}；原图 ${width}×${height}，选区 (${p.x},${p.y}) ${p.width}×${p.height}`;
    }
    const turnText = [currentTool, currentQuestion || '请看当前画面，指点下一步。'].filter(Boolean).join(' · ');
    const context = region ? `${turnText} · 局部：${payload.frame_context}` : turnText;
    if (activeProfile?.id) payload.profile = activeProfile.id;
    if (autoMode) {
      payload.view = inspector.view;
      payload.allowed_actions = inspector.allowedActions();
    }
    const response = await fetch(autoMode ? '/api/inspect' : '/api/coach', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok || typeof result.reply !== 'string' || !result.reply.trim()) {
      throw new Error(typeof result.error === 'string' ? result.error : '没有收到导师反馈，请再试一次。');
    }
    const reply = autoMode ? result.reply + '\n\n' + inspector.apply(result.action) : result.reply;
    appendTurn(context, reply, image);
    lastCropKey = cropKey;
    // WP keeps exact geometry. Later turns need the region's name, not past coordinates or pixels.
    const historyText = region ? `${turnText} · 局部：${region.label}` : turnText;
    history = [...history, { role: 'user', content: historyText }, { role: 'assistant', content: reply.slice(0, 6000) }].slice(-12);
    question.value = '';
  } catch (error) {
    lastCropKey = null;  // A failed attempt must be retryable.
    displayError(error instanceof TypeError || error instanceof SyntaxError ? '服务连接失败，请检查本地导师进程后重试。' : error.message);
  } finally {
    sending = false;
    updateControls();
  }
});

function newExercise(target = autoMode) {
  if (sending) return;
  const pending = wpRounds.length - savedRounds;
  const switchingMode = target !== autoMode;
  const action = switchingMode ? '切换模式' : '新建练习';
  if (pending && !window.confirm(`还有 ${pending} 轮记录尚未确认保存。${action}将清空当前练习。仍要继续吗？\n选择“取消”可返回导出 WP 或核对下载文件。`)) return;
  clearExercise(target);
}

// Plan entry points share the visual workspace, never a previous entry's screenshot or history.
function preparePlanEntrySwitch() {
  if (sending) return false;
  if (!(turns || screenshot || reading || selectingWindow || stream || question.value || tool.value)) return true;
  const pending = wpRounds.length - savedRounds;
  const warning = pending ? `还有 ${pending} 轮截图记录尚未确认保存，请先导出 WP。\n` : '';
  if (!window.confirm(warning + '切换入口将清空当前画面、问题和导师对话。两种入口的本地步骤笔记仍各自保留。继续吗？')) return false;
  clearExercise(autoMode);
  return true;
}

function prepareObservationQuestion(demo) {
  // A local plan cannot supply arbitrary model instructions or change its destination.
  const prompts = new Map([
    ['png_dimensions', '请看当前截图，指出 PNG 文件头中可以核对宽度和高度的位置，并告诉我下一处要观察的字段。'],
    ['base64_text', '请看当前截图，指出 Base64 输入区和解码结果区，并说明如何核对两处可见文本。'],
    ['sha256', '请看当前截图，指出 SHA-256 摘要的显示位置，以及和参考摘要进行比对时应核对的内容。'],
  ]);
  const prompt = prompts.get(demo);
  if (sending || !prompt) return false;
  if (question.value.trim() && question.value !== prompt && !window.confirm('问题框已有草稿。用本步骤的固定观察问题替换它吗？')) return false;
  question.value = prompt;
  question.dispatchEvent(new Event('input'));
  form.scrollIntoView?.({block: 'start'});
  question.focus();
  return true;
}

function clearExercise(target) {
  layoutCrop.reset();
  autoMode = target;
  turns = 0;
  element('round-count').textContent = '0 轮';
  wpRounds.length = 0;
  offeredRounds = savedRounds = 0;
  updateWpStatus();
  history = [];
  question.value = '';
  tool.value = '';
  tool.dispatchEvent(new Event('change'));
  removeImage();
  element('conversation').replaceChildren();
  element('conversation').hidden = true;
  element('coach-empty').hidden = false;
  element('coach-empty').querySelector('p').textContent = autoMode
    ? '选择练习图片后点击「下一步」，导师会在这里解释本次视图变化。'
    : '导师会指出一个画面线索和一个手动步骤。操作完成后，点击「下一步」继续。';
  element('announcement').textContent = '新练习已开始。';
  (canShare && !autoMode ? chooseWindow : element('choose-image')).focus();
}

exportWp.addEventListener('click', () => {
  if (sending || !wpRounds.length) return;
  try {
    downloadWriteUp(wpRounds);
    offeredRounds = wpRounds.length;
    updateWpStatus();
  } catch (error) {
    displayError(error.message);
  }
});
confirmSaved.addEventListener('click', () => {
  if (!wpRounds.length || offeredRounds !== wpRounds.length) return;
  savedRounds = offeredRounds;
  updateWpStatus();
  exportWp.focus();
});
reset.addEventListener('click', () => newExercise());
for (const [button, target] of [[modeManual, false], [modeAuto, true]]) {
  button.addEventListener('click', () => {
    if (sending || autoMode === target) return;
    newExercise(target);
  });
}

const navLinks = Array.from(document.querySelectorAll('.rail nav a'));
function highlightSection() {
  const anchor = window.location?.hash || '#workspace';
  for (const link of navLinks) {
    if (link.hash === anchor) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
  if (anchor === '#practice-library') element('practice-library').open = true;
}
element('nav-library').addEventListener('click', () => { element('practice-library').open = true; });
for (const sample of document.querySelectorAll('[data-search]')) {
  sample.addEventListener('click', () => {
    element('practice-library').open = true;
    const search = element('practice-search');
    search.value = sample.dataset.search;
    search.dispatchEvent(new Event('input'));
    search.focus();
  });
}
window.addEventListener('hashchange', highlightSection);
highlightSection();

removeImage();
checkStatus();
