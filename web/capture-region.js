'use strict';

// Prepare pixels locally. Only the caller decides whether to transmit or export them.
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.MentorCaptureRegion = Object.freeze(api);
})(typeof globalThis === 'object' ? globalThis : this, function () {
  function integer(value, name) {
    if (!Number.isInteger(value) || value <= 0) throw new RangeError(name + ' must be a positive integer');
  }

  function plan(width, height, rect, maxEdge = 0) {
    integer(width, 'width');
    integer(height, 'height');
    if (!Number.isInteger(maxEdge) || maxEdge < 0) throw new RangeError('maxEdge must be a non-negative integer');
    let x = 0, y = 0, w = width, h = height;
    if (rect !== null && rect !== undefined) {
      if (!rect || typeof rect !== 'object') throw new TypeError('rect must be an object or null');
      ({ x, y, width: w, height: h } = rect);
      if (![x, y, w, h].every(Number.isInteger) || x < 0 || y < 0 || w <= 0 || h <= 0 ||
          x + w > width || y + h > height) throw new RangeError('rect must be an integer region inside the source');
    }
    const limit = maxEdge === 0 ? Math.max(w, h) : Math.min(maxEdge, Math.max(w, h));
    const scale = Math.min(1, limit / Math.max(w, h));
    const outWidth = Math.max(1, Math.floor(w * scale));
    const outHeight = Math.max(1, Math.floor(h * scale));
    return { x, y, width: w, height: h, outWidth, outHeight };
  }

  function renderCanvas(source, spec, doc) {
    if (!source || !spec || typeof spec !== 'object') throw new TypeError('source and plan are required');
    doc = doc || (typeof globalThis === 'object' ? globalThis.document : undefined);
    if (!doc || typeof doc.createElement !== 'function') throw new Error('a document is required to render');
    const canvas = doc.createElement('canvas');
    canvas.width = spec.outWidth;
    canvas.height = spec.outHeight;
    const context = canvas.getContext('2d');
    if (!context || typeof context.drawImage !== 'function') throw new Error('canvas 2D context is unavailable');
    context.drawImage(source, spec.x, spec.y, spec.width, spec.height, 0, 0, spec.outWidth, spec.outHeight);
    return canvas;
  }

  function render(source, spec, doc) {
    return renderCanvas(source, spec, doc).toDataURL('image/png');
  }

  return { plan, render, renderCanvas };
});
