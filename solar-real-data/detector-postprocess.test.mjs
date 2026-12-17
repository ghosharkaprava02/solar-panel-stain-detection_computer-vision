import test from 'node:test';import assert from 'node:assert/strict';import {nmsAndClip} from './detector-postprocess.mjs';
test('NMS precedes clipping so edge boxes match Python inference',()=>{
 const predictions=[{x1:-100,y1:0,x2:100,y2:100,score:.9,classId:0},{x1:0,y1:0,x2:100,y2:100,score:.8,classId:0}];
 const kept=nmsAndClip(predictions,100,100);assert.equal(kept.length,2);assert.equal(kept[0].x1,0);
});
test('duplicate suppression is class-aware and invalid or empty boxes are excluded',()=>{
 const a={x1:1,y1:1,x2:20,y2:20,score:.9,classId:0};
 const kept=nmsAndClip([a,{...a,score:.8},{...a,classId:1},{...a,score:NaN},{...a,x1:150,x2:170}],100,100);
 assert.equal(kept.length,2);assert.deepEqual(kept.map(b=>b.classId),[0,1]);
});
