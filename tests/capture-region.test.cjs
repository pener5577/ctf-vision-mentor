'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const capture = require('../web/capture-region.js');

test('plans full image and an in-bounds region', () => {
  assert.deepEqual(capture.plan(1920, 1080, null, 1600), {
    x: 0, y: 0, width: 1920, height: 1080, outWidth: 1600, outHeight: 900,
  });
  assert.deepEqual(capture.plan(1920, 1080, { x: 100, y: 50, width: 800, height: 400 }, 400), {
    x: 100, y: 50, width: 800, height: 400, outWidth: 400, outHeight: 200,
  });
});

test('does not upscale and preserves one-pixel minimum', () => {
  assert.deepEqual(capture.plan(20, 10, { x: 0, y: 0, width: 2, height: 1 }, 100), {
    x: 0, y: 0, width: 2, height: 1, outWidth: 2, outHeight: 1,
  });
  assert.deepEqual(capture.plan(20, 10, { x: 0, y: 0, width: 20, height: 10 }, 1), {
    x: 0, y: 0, width: 20, height: 10, outWidth: 1, outHeight: 1,
  });
});

test('rejects invalid or out-of-bounds regions', () => {
  for (const rect of [{ x: -1, y: 0, width: 2, height: 2 }, { x: 9, y: 0, width: 2, height: 2 },
    { x: 0, y: 0, width: 0, height: 2 }, { x: 0.5, y: 0, width: 2, height: 2 }]) {
    assert.throws(() => capture.plan(10, 10, rect));
  }
  assert.throws(() => capture.plan(10, 10, null, -1));
});

test('renders only the planned source rectangle into a PNG data URL', () => {
  const calls = [];
  const canvas = { getContext: () => ({ drawImage: (...args) => calls.push(args) }),
    toDataURL: type => `data:${type};synthetic` };
  const doc = { createElement: tag => { assert.equal(tag, 'canvas'); return canvas; } };
  const spec = capture.plan(100, 80, { x: 10, y: 20, width: 40, height: 20 }, 20);
  assert.equal(capture.render({}, spec, doc), 'data:image/png;synthetic');
  assert.deepEqual(calls, [[{}, 10, 20, 40, 20, 0, 0, 20, 10]]);
  assert.equal(canvas.width, 20);
  assert.equal(canvas.height, 10);
});

test('exposes a canvas for the caller to choose JPEG when that is smaller', () => {
  const canvas = { getContext: () => ({ drawImage() {} }), toDataURL: () => 'unused' };
  const doc = { createElement: () => canvas };
  const spec = capture.plan(100, 80, { x: 10, y: 20, width: 40, height: 20 }, 20);
  assert.equal(capture.renderCanvas({}, spec, doc), canvas);
});

const rect = (x, y, width, height) => ({x, y, width, height});

test('packs two remote readings at 1:1, chooses compact orientation, preserves selection order', () => {
  const a = rect(640, 500, 80, 15), b = rect(20, 10, 100, 15);
  assert.deepEqual(capture.pairPlan(800, 600, [a, b]), {
    outWidth: 184, outHeight: 15, direction: 'horizontal', parts: [
      {...a, dx: 0, dy: 0, dw: 80, dh: 15}, {...b, dx: 84, dy: 0, dw: 100, dh: 15},
    ]
  });
  const vertical = capture.pairPlan(800, 600, [rect(300, 500, 17, 60), rect(5, 10, 17, 48)]);
  assert.deepEqual([vertical.direction, vertical.outWidth, vertical.outHeight, vertical.parts[1].dy],
    ['vertical', 17, 112, 64]);
});

test('requires exactly two distinct safe, in-bounds rectangles; rejects a montage that does not save pixels', () => {
  const r = rect(1, 1, 10, 10);
  for (const rectangles of [null, [], [r], [r, r], [r, r, r], [null, r], new Array(2),
    [r, rect(10, 10, 10, 10)], [r, rect(20.5, 1, 5, 5)], [r, rect(20, 1, 0, 1)],
    [r, rect(-1, 5, 1, 2)], [r, rect(99, 99, 2, 2)]]) {
    assert.throws(() => capture.pairPlan(100, 100, rectangles), RangeError);
  }
  assert.throws(() => capture.pairPlan(100, 100, [r, rect(11, 1, 10, 10)]), /单区/);
  assert.throws(() => capture.pairPlan(2 ** 53, 2, [r, r]), RangeError);
});

test('chooses the orientation retaining native text before a long thin orientation needing shrink', () => {
  const r = capture.pairPlan(6000, 2000, [rect(20, 20, 2000, 100), rect(3900, 1200, 2000, 100)]);
  assert.deepEqual([r.direction, r.outWidth, r.outHeight], ['vertical', 2000, 204]);
  assert.deepEqual(r.parts.map(p => [p.dw, p.dh]), [[2000, 100], [2000, 100]]);
});

test('caps extreme desktops without enlarging thin panels or exceeding the single-image budget', () => {
  for (const [w, h, rectangles] of [
    [10000, 6000, [rect(0, 0, 4800, 2500), rect(5200, 3500, 4800, 2500)]],
    [24000, 1024, [rect(0, 0, 4200, 1), rect(19000, 750, 4100, 274)]],
    [1920, 1080, [rect(0, 0, 1, 1), rect(1919, 1079, 1, 1)]],
  ]) {
    const p = capture.pairPlan(w, h, rectangles);
    const fullScale = Math.min(1, 3840 / Math.max(w, h), Math.sqrt(8294400 / (w * h)));
    assert.ok(Math.max(p.outWidth, p.outHeight) <= 3840);
    assert.ok(p.outWidth * p.outHeight <= Math.floor(w * fullScale) * Math.floor(h * fullScale));
    assert.ok(p.outWidth * p.outHeight <= 8294400);
    for (const part of p.parts) {
      assert.ok(part.dw >= 1 && part.dh >= 1 && part.dw <= part.width && part.dh <= part.height);
      assert.ok(part.dx + part.dw <= p.outWidth && part.dy + part.dh <= p.outHeight);
    }
  }
});

test('fills only the neutral background and samples exactly two approved rectangles; no other source pixels', () => {
  const calls = [], source = {};
  const ctx = {fillRect(...args) { calls.push([this.fillStyle, ...args]); },
    drawImage(...args) {calls.push(args);}};
  const canvas = {getContext: () => ctx};
  const p = capture.pairPlan(1260, 800, [rect(632, 78, 626, 92), rect(632, 465, 626, 92)]);
  assert.equal(capture.renderPairCanvas(source, p, {createElement: () => canvas}), canvas);
  assert.deepEqual([canvas.width, canvas.height], [1256, 92]);
  assert.equal(ctx.imageSmoothingEnabled, false);
  assert.deepEqual(calls, [['#404040', 0, 0, 1256, 92],
    [source, 632, 78, 626, 92, 0, 0, 626, 92],
    [source, 632, 465, 626, 92, 630, 0, 626, 92]]);
});
