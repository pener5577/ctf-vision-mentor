'use strict';

// This viewer only changes how a local, user-selected image is drawn on its canvas.
class ImageInspector {
  constructor(canvas, status) {
    this.canvas = canvas;
    this.status = status;
    this.levels = [1, 1.5, 2, 3, 4, 6, 8];
    this.channels = { rgb: '原色', red: '红通道', green: '绿通道', blue: '蓝通道', bit0: '各通道最低位' };
    this.clear();
  }

  clear() {
    this.image = null;
    this.level = 0;
    this.channel = 'rgb';
    this.canvas.width = this.canvas.height = 1;
    this.canvas.hidden = true;
    this.status.textContent = '';
  }

  load(image) {
    this.clear();
    this.image = image;
    const scale = Math.min(1, 1600 / image.naturalWidth, 1200 / image.naturalHeight);
    this.canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
    this.canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
    this.render();
    this.canvas.hidden = false;
  }

  get view() { return { channel: this.channel, zoom: this.levels[this.level] }; }

  allowedActions() {
    if (!this.image) return ['none'];
    const allowed = Object.keys(this.channels).filter((channel) => channel !== this.channel);
    if (this.level < this.levels.length - 1) allowed.push('zoom_in');
    if (this.level > 0) allowed.push('zoom_out');
    if (this.level !== 0 || this.channel !== 'rgb') allowed.push('reset');
    return [...allowed, 'none'];
  }

  apply(action) {
    if (action === 'none') return '保持当前视图';
    if (!this.allowedActions().includes(action)) return '未应用无效或不可用的操作';
    if (action === 'zoom_in') this.level++;
    else if (action === 'zoom_out') this.level--;
    else if (action === 'reset') { this.level = 0; this.channel = 'rgb'; }
    else this.channel = action;
    this.render();
    if (action === 'reset') return '已重置为原色和 1× 缩放';
    if (action === 'zoom_in' || action === 'zoom_out') return `已${action === 'zoom_in' ? '放大' : '缩小'}至 ${this.view.zoom}×`;
    return `已切换至${this.channels[this.channel]}`;
  }

  render() {
    const { width, height } = this.canvas;
    const ctx = this.canvas.getContext('2d', {willReadFrequently: true});
    const w = this.image.naturalWidth, h = this.image.naturalHeight;
    const cropWidth = w / this.view.zoom, cropHeight = h / this.view.zoom;
    ctx.clearRect(0, 0, width, height);
    // Sample source pixels without interpolation so their low bits remain meaningful.
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(this.image, (w - cropWidth) / 2, (h - cropHeight) / 2, cropWidth, cropHeight, 0, 0, width, height);
    if (this.channel !== 'rgb') {
      const frame = ctx.getImageData(0, 0, width, height);
      const pixels = frame.data;
      const component = {red: 0, green: 1, blue: 2}[this.channel];
      for (let i = 0; i < pixels.length; i += 4) {
        if (this.channel === 'bit0') {
          for (let j = 0; j < 3; j++) pixels[i + j] = (pixels[i + j] & 1) * 255;
        } else {
          const value = pixels[i + component];
          pixels[i] = pixels[i + 1] = pixels[i + 2] = value;
        }
      }
      ctx.putImageData(frame, 0, 0);
    }
    this.status.textContent = `${this.channels[this.channel]} · ${this.view.zoom}×`;
  }
}
