import { validateCorners } from '../stain-coverage-js/rectify.mjs';
export function insideQuad(x, y, corners) {
  return corners.every((a, i) => { const b = corners[(i + 1) % 4]; return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= -1e-6; });
}
export function validateAnnotation(input, record) {
  if (!input || !['draft', 'reviewed'].includes(input.status)) throw new Error('Choose draft or reviewed status.');
  if (typeof input.maskBase64 !== 'string' || !/^[A-Za-z0-9+/]*={0,2}$/.test(input.maskBase64)) throw new Error('Invalid mask encoding.');
  const mask = Buffer.from(input.maskBase64, 'base64');
  if (mask.length !== record.width * record.height || mask.some(v => ![0, 1, 255].includes(v))) throw new Error('Mask must match the image, with values 0 (clean), 1 (stain), 255 (ignore).');
  const corners = input.corners;
  if (corners?.length) validateCorners(corners, record.width, record.height);
  else if (input.status === 'reviewed') throw new Error('Reviewed masks require four valid surface corners.');
  if (corners?.length === 4) {
    for (let y = 0; y < record.height; y++) for (let x = 0; x < record.width; x++) {
      if (!insideQuad(x, y, corners) && mask[y * record.width + x] !== 255) throw new Error('Pixels outside the surface must be ignored. Reapply the boundary.');
    }
  } else if (mask.some(v => v !== 255)) throw new Error('Apply a surface boundary before labelling.');
  const physicalPanelGroup = String(input.physicalPanelGroup || '').trim();
  const reviewer = String(input.reviewer || '').trim();
  const notes = String(input.notes || '').trim();
  if (physicalPanelGroup.length > 100 || reviewer.length > 100 || notes.length > 4000) throw new Error('Text exceeds the permitted length.');
  const targetScope = input.targetScope;
  if (!['complete_panel', 'visible_region'].includes(targetScope)) throw new Error('Select complete panel or visible region.');
  if (input.status === 'reviewed' && (input.boundaryReviewed !== true || input.maskReviewed !== true || !physicalPanelGroup || /^(unknown|unresolved)/i.test(physicalPanelGroup) || !reviewer || !mask.some(v => v === 0 || v === 1))) {
    throw new Error('Review requires your name, a reviewed physical-panel group, and both review confirmations.');
  }
  return { mask, metadata: { status: input.status, corners: corners || [], physicalPanelGroup, reviewer, notes, targetScope,
    boundaryReviewed: input.boundaryReviewed === true, maskReviewed: input.maskReviewed === true,
    annotationMethod: 'Manual painting without model-mask initialization',
    labelValues: { clean: 0, stain: 1, ignore: 255 },
    coverageStatus: 'Not yet an evaluated model result. A complete-panel area claim requires a complete planar rectangular glass boundary and reviewed geometry.' } };
}
