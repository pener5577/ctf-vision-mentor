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
