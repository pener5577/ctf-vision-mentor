'use strict';

const element = (id) => document.getElementById(id);
const form = element('coach-form');
const dropzone = element('dropzone');
const picker = element('image-file');
const preview = element('preview');
const question = element('question');
const tool = element('tool');
const submit = element('submit');
const reset = element('reset');
const exportWp = element('export-wp');
const wpRounds = [];
const errorBox = element('error');
const acceptedTypes = new Set(['image/png', 'image/jpeg', 'image/webp']);
const maxImageBytes = 6 * 1024 * 1024;
let screenshot = '';
let history = [];
let turns = 0;
let version = 0;
let reading = false;
let sending = false;
let configured = null;

function displayError(message = '') {
  errorBox.textContent = message;
  errorBox.hidden = !message;
}

function updateControls() {
  exportWp.disabled = sending || !wpRounds.length;
  submit.disabled = !screenshot || sending || reading || configured === false;
  reset.disabled = sending || (!turns && !screenshot && !question.value && !tool.value);
  for (const control of [tool, question, picker, element('choose-image'), element('replace-image'), element('remove-image')]) {
    control.disabled = sending;
  }
  element('submit-label').textContent = sending ? '导师正在看图…' : turns ? '继续请导师指点' : '请导师指点下一步';
}

async function checkStatus() {
  const status = element('status');
  try {
    const res = await fetch('/api/status');
    if (!res.ok) throw new Error();
    const data = await res.json();
    if (typeof data.configured !== 'boolean') throw new Error();
    configured = data.configured;
    status.classList.toggle('ready', configured);
    status.lastElementChild.textContent = configured ? `模型已配置${data.model ? ' · ' + data.model : ''}` : '模型待配置 · 请查看 README';
  } catch {
    status.lastElementChild.textContent = '模型配置状态未知';
  }
  updateControls();
}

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
  const selection = ++version;
  reading = false;
  displayError();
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
    preview.src = data;
    preview.hidden = false;
    dropzone.classList.add('has-image');
    element('empty-image').hidden = true;
    element('image-actions').hidden = false;
    element('file-name').textContent = file.name || '粘贴的截图';
    element('image-info').textContent = `${image.naturalWidth} × ${image.naturalHeight} · ${Math.ceil(file.size / 1024)} KiB`;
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
  reading = false;
  screenshot = '';
  preview.removeAttribute('src');
  preview.hidden = true;
  dropzone.classList.remove('has-image');
  element('empty-image').hidden = false;
  element('image-actions').hidden = true;
  element('file-name').textContent = '';
  element('image-info').textContent = '';
  picker.value = '';
  displayError();
  updateControls();
}

for (const id of ['choose-image', 'replace-image']) {
  element(id).addEventListener('click', () => picker.click());
}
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
  turns += 1;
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

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (submit.disabled || sending) return;
  displayError();
  const currentQuestion = question.value.trim();
  const image = screenshot;
  const context = [tool.value, currentQuestion || '请看当前截图，指点下一步。'].filter(Boolean).join(' · ');
  sending = true;
  updateControls();
  try {
    const response = await fetch('/api/coach', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ image, question: currentQuestion, tool: tool.value, history }),
    });
    const result = await response.json();
    if (!response.ok || typeof result.reply !== 'string' || !result.reply.trim()) {
      throw new Error(typeof result.error === 'string' ? result.error : '没有收到导师反馈，请再试一次。');
    }
    appendTurn(context, result.reply, image);
    history = [...history, { role: 'user', content: context }, { role: 'assistant', content: result.reply.slice(0, 6000) }].slice(-12);
    question.value = '';
  } catch (error) {
    displayError(error instanceof TypeError || error instanceof SyntaxError ? '服务连接失败，请检查本地导师进程后重试。' : error.message);
  } finally {
    sending = false;
    updateControls();
  }
});

exportWp.addEventListener('click', () => {
  try {
    downloadWriteUp(wpRounds);
  } catch (error) {
    displayError(error.message);
  }
});
reset.addEventListener('click', () => {
  if (sending) return;
  turns = 0;
  wpRounds.length = 0;
  history = [];
  question.value = '';
  tool.value = '';
  tool.dispatchEvent(new Event('change'));
  removeImage();
  element('conversation').replaceChildren();
  element('conversation').hidden = true;
  element('coach-empty').hidden = false;
  element('announcement').textContent = '新练习已开始。';
  element('choose-image').focus();
});

checkStatus();
