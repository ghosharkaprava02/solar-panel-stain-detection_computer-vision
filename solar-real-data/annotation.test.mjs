import test from 'node:test';
import assert from 'node:assert/strict';
import { insideQuad, validateAnnotation } from './annotation.mjs';
const record = { width: 4, height: 4 };
function sample() { return { status: 'draft', targetScope: 'visible_region', corners: [[1, 1], [3, 1], [3, 3], [1, 3]], maskBase64: Buffer.from([255,255,255,255,255,0,0,0,255,0,1,0,255,0,0,0]).toString('base64') }; }
test('outside pixels and unknown pixels cannot silently become clean ground truth', () => {
  assert.equal(insideQuad(0,0,sample().corners), false);
  assert.equal(validateAnnotation(sample(),record).mask[10],1);
  const bad = sample(); const bytes = Buffer.from(bad.maskBase64,'base64'); bytes[0]=0; bad.maskBase64=bytes.toString('base64');
  assert.throws(()=>validateAnnotation(bad,record),/outside/);
});
test('reviewed ground truth needs explicit human review and panel identity', () => {
  const input = { ...sample(), status:'reviewed' };
  assert.throws(()=>validateAnnotation(input,record),/Review requires/);
  Object.assign(input,{reviewer:'Test reviewer',physicalPanelGroup:'panel-A',boundaryReviewed:true,maskReviewed:true});
  assert.equal(validateAnnotation(input,record).metadata.status,'reviewed');
  assert.throws(()=>validateAnnotation({...input,maskReviewed:'false'},record),/Review requires/);
});
test('invalid labels and inconsistent dimensions are rejected', () => {
  assert.throws(()=>validateAnnotation({...sample(), maskBase64:Buffer.from([0,2]).toString('base64')},record),/Mask must/);
});
