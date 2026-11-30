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

  const EDGE_LIMIT = 3840, PIXEL_LIMIT = 8294400, SEPARATOR = 4;

  function boundedPixels(w, h) {
    const scale = Math.min(1, EDGE_LIMIT / Math.max(w, h), Math.sqrt(PIXEL_LIMIT / (w * h)));
    return Math.max(1, Math.floor(w * scale)) * Math.max(1, Math.floor(h * scale));
  }

  function pairPlan(width, height, rects) {
    if (![width, height, width * height].every(n => Number.isSafeInteger(n) && n > 0))
      throw new RangeError('无法确认原图尺寸，请重新选图。');
    if (!Array.isArray(rects) || rects.length !== 2)
      throw new RangeError('请先选择两个区域。');
    const regions = Array.from(rects, r => {
      if (!r || ![r.x, r.y, r.width, r.height].every(Number.isSafeInteger) || r.x < 0 || r.y < 0 ||
          r.width <= 0 || r.height <= 0 || r.x > width - r.width || r.y > height - r.height)
        throw new RangeError('两个选区都必须使用原图内的整数坐标和正宽高。');
      return {x: r.x, y: r.y, width: r.width, height: r.height};
    });
    const [a, b] = regions;
    if (a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height)
      throw new RangeError('两个选区不能重叠，请移动或缩小第二个区域。');
    const boxW = Math.max(a.x + a.width, b.x + b.width) - Math.min(a.x, b.x);
    const boxH = Math.max(a.y + a.height, b.y + b.height) - Math.min(a.y, b.y);
    // Do not spend more pixels on a montage than either existing single-image option.
    const budget = Math.min(PIXEL_LIMIT, boundedPixels(width, height), boundedPixels(boxW, boxH));
    function arrange(horizontal, scale) {
      const parts = regions.map(r => ({...r, dx: 0, dy: 0,
        dw: Math.max(1, Math.floor(r.width * scale)), dh: Math.max(1, Math.floor(r.height * scale))}));
      const [first, second] = parts;
      if (horizontal) second.dx = first.dw + SEPARATOR; else second.dy = first.dh + SEPARATOR;
      return {outWidth: Math.max(first.dw, second.dx + second.dw),
        outHeight: Math.max(first.dh, second.dy + second.dh), direction: horizontal ? 'horizontal' : 'vertical', parts};
    }
    const area = p => p.outWidth * p.outHeight;
    const edge = p => Math.max(p.outWidth, p.outHeight);
    const fits = p => area(p) <= budget && edge(p) <= EDGE_LIMIT;
    const candidates = [];
    for (const horizontal of [false, true]) {
      const native = arrange(horizontal, 1);
      if (area(native) >= boxW * boxH) continue;
      let scale = 1, packed = native;
      if (!fits(native)) {
        // Same scale for both panels. Find the largest scale that fits even after integer
        // rounding, the fixed separator and the one-pixel minimum for thin selections.
        let lo = 0, hi = Math.min(1, EDGE_LIMIT / Math.max(a.width, b.width, a.height, b.height));
        if (!fits(arrange(horizontal, lo))) continue;
        for (let n = 0; n < 48; n++) {
          const mid = (lo + hi) / 2;
          if (fits(arrange(horizontal, mid))) lo = mid; else hi = mid;
        }
        scale = fits(arrange(horizontal, hi)) ? hi : lo;
        packed = arrange(horizontal, scale);
      }
      candidates.push({scale, packed});
    }
    if (!candidates.length)
      throw new RangeError('双区拼图不比一个选区省像素。请缩小两块，或用单区框住两处。');
    // Keep native text where possible, then prefer less blank padding and a shorter long edge.
    candidates.sort((a, b) => b.scale - a.scale || area(a.packed) - area(b.packed) || edge(a.packed) - edge(b.packed));
    return candidates[0].packed;
  }

  function targetCanvas(source, spec, doc) {
    if (!source || !spec || typeof spec !== 'object') throw new TypeError('source and plan are required');
    doc = doc || (typeof globalThis === 'object' ? globalThis.document : undefined);
    if (!doc || typeof doc.createElement !== 'function') throw new Error('a document is required to render');
    const canvas = doc.createElement('canvas');
    canvas.width = spec.outWidth;
    canvas.height = spec.outHeight;
    const context = canvas.getContext('2d');
    if (!context || typeof context.drawImage !== 'function') throw new Error('canvas 2D context is unavailable');
    return {canvas, context};
  }

  function renderCanvas(source, spec, doc) {
    const {canvas, context} = targetCanvas(source, spec, doc);
    context.drawImage(source, spec.x, spec.y, spec.width, spec.height, 0, 0, spec.outWidth, spec.outHeight);
    return canvas;
  }

  // Shared with the bounded on-screen preview; callers may scale their context first.
  function drawPair(context, source, spec) {
    context.fillStyle = '#404040';
    context.fillRect(0, 0, spec.outWidth, spec.outHeight);
    // Even scaled edges must not pick up neighboring pixels outside the two selected regions.
    context.imageSmoothingEnabled = false;
    for (const p of spec.parts)
      context.drawImage(source, p.x, p.y, p.width, p.height, p.dx, p.dy, p.dw, p.dh);
  }

  function renderPairCanvas(source, spec, doc) {
    const {canvas, context} = targetCanvas(source, spec, doc);
    drawPair(context, source, spec);
    return canvas;
  }

  function render(source, spec, doc) {
    return renderCanvas(source, spec, doc).toDataURL('image/png');
  }

  return { plan, render, renderCanvas, pairPlan, drawPair, renderPairCanvas };
});
