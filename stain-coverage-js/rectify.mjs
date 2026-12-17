function solve(matrix) {
  const size = matrix.length;
  for (let column = 0; column < size; column++) {
    let pivot = column;
    for (let row = column + 1; row < size; row++) {
      if (Math.abs(matrix[row][column]) > Math.abs(matrix[pivot][column])) pivot = row;
    }
    if (Math.abs(matrix[pivot][column]) < 1e-10) throw new Error('Panel corners are degenerate.');
    [matrix[column], matrix[pivot]] = [matrix[pivot], matrix[column]];
    const scale = matrix[column][column];
    for (let j = column; j <= size; j++) matrix[column][j] /= scale;
    for (let row = 0; row < size; row++) {
      if (row === column) continue;
      const factor = matrix[row][column];
      for (let j = column; j <= size; j++) matrix[row][j] -= factor * matrix[column][j];
    }
  }
  return matrix.map(row => row[size]);
}

export function validateCorners(corners, width, height) {
  if (!Array.isArray(corners) || corners.length !== 4) {
    throw new Error('Provide four glass corners in TL, TR, BR, BL order.');
  }
  for (const point of corners) {
    if (!Array.isArray(point) || point.length !== 2 || !point.every(Number.isFinite)) {
      throw new Error('Each corner must contain finite x and y coordinates.');
    }
    const [x, y] = point;
    if (x < 0 || x > width - 1 || y < 0 || y > height - 1) {
      throw new Error('Glass corners must be inside the fully visible source image.');
    }
  }
  for (let i = 0; i < 4; i++) {
    const a = corners[i];
    const b = corners[(i + 1) % 4];
    const d = corners[(i + 2) % 4];
    const cross = (b[0] - a[0]) * (d[1] - b[1]) - (b[1] - a[1]) * (d[0] - b[0]);
    if (cross <= 1e-6) throw new Error('Corners must form a convex quadrilateral in TL, TR, BR, BL order.');
  }
}

/** Sample a panel quadrilateral onto a uniform 512 x 512 surface grid. */
export function rectifyRgb(rgb, width, height, corners, size = 512) {
  if (rgb.length !== width * height * 3 || width < 2 || height < 2) {
    throw new Error('Expected RGB data matching source width and height.');
  }
  if (!Number.isInteger(size) || size < 2) throw new Error('Rectified size must be at least two.');
  validateCorners(corners, width, height);
  const unit = [[0, 0], [1, 0], [1, 1], [0, 1]];
  const equations = [];
  for (let i = 0; i < 4; i++) {
    const [u, v] = unit[i];
    const [x, y] = corners[i];
    equations.push([u, v, 1, 0, 0, 0, -x * u, -x * v, x]);
    equations.push([0, 0, 0, u, v, 1, -y * u, -y * v, y]);
  }
  const h = solve(equations);
  const output = new Uint8Array(size * size * 3);
  for (let row = 0; row < size; row++) {
    for (let column = 0; column < size; column++) {
      const u = column / (size - 1);
      const v = row / (size - 1);
      const divisor = h[6] * u + h[7] * v + 1;
      const x = Math.max(0, Math.min(width - 1, (h[0] * u + h[1] * v + h[2]) / divisor));
      const y = Math.max(0, Math.min(height - 1, (h[3] * u + h[4] * v + h[5]) / divisor));
      const x0 = Math.floor(x);
      const y0 = Math.floor(y);
      const x1 = Math.min(x0 + 1, width - 1);
      const y1 = Math.min(y0 + 1, height - 1);
      const dx = x - x0;
      const dy = y - y0;
      for (let channel = 0; channel < 3; channel++) {
        const top = rgb[(y0 * width + x0) * 3 + channel] * (1 - dx) + rgb[(y0 * width + x1) * 3 + channel] * dx;
        const bottom = rgb[(y1 * width + x0) * 3 + channel] * (1 - dx) + rgb[(y1 * width + x1) * 3 + channel] * dx;
        output[(row * size + column) * 3 + channel] = Math.round(top * (1 - dy) + bottom * dy);
      }
    }
  }
  return output;
}
