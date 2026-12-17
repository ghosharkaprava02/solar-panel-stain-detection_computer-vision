import test from 'node:test';
import assert from 'node:assert/strict';
import {imagePoint,convexQuad} from './web/geometry.mjs';
test('pointer coordinates are normalized using the visible image rectangle',()=>{
  assert.deepEqual(imagePoint(350,250,{left:100,top:100,width:500,height:300}),[.5,.5]);
});
test('dragging outside the image clamps to its edge',()=>{
  assert.deepEqual(imagePoint(0,800,{left:100,top:100,width:500,height:300}),[0,1]);
});
test('four corners may be clicked in any order',()=>{
  const expected=convexQuad([[0,0],[1,0],[1,1],[0,1]]);
  assert.deepEqual(convexQuad([[1,1],[0,0],[0,1],[1,0]]),expected);
});
test('an interior point and degenerate boundaries are rejected',()=>{
  assert.equal(convexQuad([[0,0],[1,0],[1,1],[.7,.4]]),null);
  assert.equal(convexQuad([[0,0],[.3,0],[.6,0],[1,0]]),null);
  assert.equal(convexQuad([[0,0],[1,0],[1,1],[NaN,1]]),null);
});
