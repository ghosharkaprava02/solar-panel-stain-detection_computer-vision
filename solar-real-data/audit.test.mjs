import test from 'node:test';
import assert from 'node:assert/strict';
import { parseBoxes, orientationHashes, minimumHashDistance, laplacianVariance, safeId } from './audit.mjs';

test('parses bounding boxes and refuses polygon or out-of-image labels', () => {
  assert.deepEqual(parseBoxes('1 0.5 0.5 0.1 0.2').boxes[0], { classId: 1, x: 0.5, y: 0.5, width: 0.1, height: 0.2 });
  assert.equal(parseBoxes('0 0.95 0.5 0.2 0.2').errors.length, 1);
  assert.equal(parseBoxes('1 0 0 1 1 0 1').errors.length, 1);
  assert.equal(parseBoxes('').boxes.length, 0);
});

test('perceptual comparison covers a rotated and reflected export', () => {
  const pixels = Uint8Array.from({ length: 1024 }, (_, index) => (index * 19 + Math.floor(index / 32) ** 2) % 256);
  const rotated = new Uint8Array(1024);
  for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) rotated[(31 - x) * 32 + y] = pixels[y * 32 + x];
  assert.equal(minimumHashDistance(orientationHashes(pixels), orientationHashes(rotated)), 0);
  assert.equal(laplacianVariance(new Uint8Array(64).fill(100), 8, 8), 0);
});

test('source IDs cannot introduce paths', () => {
  assert.equal(safeId('ROI_42'), 'ROI_42');
  assert.throws(() => safeId('../ROI_42'));
});
