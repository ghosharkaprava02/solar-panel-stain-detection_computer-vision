export function parseBoxes(text) {
  const boxes = [];
  const errors = [];
  for (const [lineIndex, line] of text.split(/\r?\n/).entries()) {
    if (!line.trim()) continue;
    const values = line.trim().split(/\s+/).map(Number);
    const [classId, x, y, width, height] = values;
    if (values.length !== 5 || !values.every(Number.isFinite) || ![0, 1].includes(classId) ||
      width <= 0 || height <= 0 || x - width / 2 < -0.00001 || y - height / 2 < -0.00001 ||
      x + width / 2 > 1.00001 || y + height / 2 > 1.00001) {
      errors.push(`Invalid box on line ${lineIndex + 1}`);
    } else boxes.push({ classId, x, y, width, height });
  }
  return { boxes, errors };
}

const cosine = Array.from({ length: 8 }, (_, frequency) =>
  Array.from({ length: 32 }, (_, position) => Math.cos(Math.PI * (2 * position + 1) * frequency / 64)));

function perceptualHash(gray) {
  const horizontal = new Float64Array(32 * 8);
  for (let y = 0; y < 32; y++) {
    for (let u = 0; u < 8; u++) {
      for (let x = 0; x < 32; x++) horizontal[y * 8 + u] += gray[y * 32 + x] * cosine[u][x];
    }
  }
  const low = [];
  for (let v = 0; v < 8; v++) {
    for (let u = 0; u < 8; u++) {
      if (u === 0 && v === 0) continue;
      let value = 0;
      for (let y = 0; y < 32; y++) value += horizontal[y * 8 + u] * cosine[v][y];
      low.push(value);
    }
  }
  const median = [...low].sort((a, b) => a - b)[31];
  let hash = 0n;
  for (const value of low) hash = (hash << 1n) | BigInt(value > median);
  return hash.toString(16).padStart(16, '0');
}

export function orientationHashes(gray) {
  if (gray.length !== 1024) throw new Error('Expected a 32 x 32 grayscale image.');
  const hashes = [];
  for (const mirror of [false, true]) {
    for (let rotations = 0; rotations < 4; rotations++) {
      const transformed = new Uint8Array(1024);
      for (let y = 0; y < 32; y++) {
        for (let x = 0; x < 32; x++) {
          let tx = mirror ? 31 - x : x;
          let ty = y;
          for (let rotation = 0; rotation < rotations; rotation++) [tx, ty] = [31 - ty, tx];
          transformed[ty * 32 + tx] = gray[y * 32 + x];
        }
      }
      hashes.push(perceptualHash(transformed));
    }
  }
  return hashes;
}

export function hamming(a, b) {
  let value = BigInt(`0x${a}`) ^ BigInt(`0x${b}`);
  let count = 0;
  while (value) { value &= value - 1n; count++; }
  return count;
}

export function minimumHashDistance(a, b) {
  let minimum = 63;
  for (const left of a) {
    for (const right of b) {
      minimum = Math.min(minimum, hamming(left, right));
      if (minimum === 0) return 0;
    }
  }
  return minimum;
}

export function laplacianVariance(gray, width, height) {
  let sum = 0;
  let squareSum = 0;
  let count = 0;
  for (let y = 1; y < height - 1; y++) {
    for (let x = 1; x < width - 1; x++) {
      const index = y * width + x;
      const value = gray[index - 1] + gray[index + 1] + gray[index - width] + gray[index + width] - 4 * gray[index];
      sum += value; squareSum += value * value; count++;
    }
  }
  return count ? squareSum / count - (sum / count) ** 2 : 0;
}

export function safeId(value) {
  if (!/^ROI_\d+$/.test(value)) throw new Error('Unknown source image identifier.');
  return value;
}
