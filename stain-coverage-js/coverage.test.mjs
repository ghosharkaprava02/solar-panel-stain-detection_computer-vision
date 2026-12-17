import test from 'node:test';
import assert from 'node:assert/strict';
import { measureCoverage, maskFromLogits, prepareModelInput } from './coverage.mjs';
import { rectifyRgb } from './rectify.mjs';

test('counts stains only on selected glass and divides by glass area', () => {
  const result = measureCoverage([1, 1, 0, 0, 0], [0, 1, 1, 1, 1], 30);
  assert.equal(result.stainedPixels, 1);
  assert.equal(result.glassPixels, 4);
  assert.equal(result.coveragePct, 25);
  assert.equal(result.cleaningRecommended, false);
});

test('matches the 4 of 32 worked example and uses unrounded decisions', () => {
  assert.equal(measureCoverage([1, 1, 1, 1, ...Array(28).fill(0)], Array(32).fill(1)).coveragePct, 12.5);
  assert.equal(measureCoverage([1, ...Array(6).fill(0)], Array(7).fill(1), 14.286).cleaningRecommended, false);
  assert.equal(measureCoverage([1, ...Array(9).fill(0)], Array(10).fill(1), 10).cleaningRecommended, true);
});

test('rejects empty glass, incompatible masks, invalid values and thresholds', () => {
  assert.throws(() => measureCoverage([1], [0]));
  assert.throws(() => measureCoverage([1], [1, 1]));
  assert.throws(() => measureCoverage([255], [1]));
  assert.throws(() => measureCoverage([1], [1], NaN));
  assert.throws(() => maskFromLogits([NaN]));
});

test('matches RGB ImageNet normalization and binary-logit threshold convention', () => {
  const tensor = prepareModelInput([255, 0, 0, 0, 255, 0]);
  assert.ok(Math.abs(tensor[0] - (1 - 0.485) / 0.229) < 1e-6);
  assert.ok(Math.abs(tensor[3] - (1 - 0.456) / 0.224) < 1e-6);
  assert.deepEqual([...maskFromLogits([-100, 0, 0.001, 100])], [0, 0, 1, 1]);
});

test('identity rectification preserves every source pixel', () => {
  const rgb = Uint8Array.from({ length: 27 }, (_, index) => index * 9);
  assert.deepEqual(rectifyRgb(rgb, 3, 3, [[0, 0], [2, 0], [2, 2], [0, 2]], 3), rgb);
});

test('perspective rectification maps corners and projective interior correctly', () => {
  const rgb = new Uint8Array(5 * 5 * 3);
  for (let row = 0; row < 5; row++) {
    for (let col = 0; col < 5; col++) {
      rgb[(row * 5 + col) * 3] = 30 * col;
      rgb[(row * 5 + col) * 3 + 1] = 30 * row;
    }
  }
  const warped = rectifyRgb(rgb, 5, 5, [[1, 0], [3, 0], [4, 4], [0, 4]], 3);
  assert.deepEqual([...warped.slice(0, 3)], [30, 0, 0]);
  assert.deepEqual([...warped.slice(6, 9)], [90, 0, 0]);
  assert.deepEqual([...warped.slice(12, 15)], [60, 40, 0]);
  assert.deepEqual([...warped.slice(18, 21)], [0, 120, 0]);
  assert.deepEqual([...warped.slice(24, 27)], [120, 120, 0]);
  assert.throws(() => rectifyRgb(rgb, 5, 5, [[0, 0], [4, 4], [4, 0], [0, 4]], 3));
  assert.throws(() => rectifyRgb(rgb, 5, 5, [[-1, 0], [4, 0], [4, 4], [0, 4]], 3));
});
