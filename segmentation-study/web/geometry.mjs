export const clamp = value => Math.max(0, Math.min(1, value));
export function imagePoint(clientX, clientY, rect) {
  if (!(rect.width > 0 && rect.height > 0)) throw Error('Image is not visible.');
  return [clamp((clientX - rect.left) / rect.width), clamp((clientY - rect.top) / rect.height)];
}
export function convexQuad(points) {
  if (points.length !== 4 || points.some(p => p.length !== 2 || p.some(x => !Number.isFinite(x) || x < 0 || x > 1))) return null;
  const sorted = points.map(p => [...p]).sort((a,b) => a[0]-b[0] || a[1]-b[1]);
  const cross = (a,b,c) => (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  const lower = [], upper = [];
  for (const p of sorted) {while (lower.length >= 2 && cross(lower.at(-2),lower.at(-1),p) <= 0) lower.pop();lower.push(p);}
  for (const p of [...sorted].reverse()) {while (upper.length >= 2 && cross(upper.at(-2),upper.at(-1),p) <= 0) upper.pop();upper.push(p);}
  const hull = lower.slice(0,-1).concat(upper.slice(0,-1));
  return hull.length === 4 ? hull : null;
}
