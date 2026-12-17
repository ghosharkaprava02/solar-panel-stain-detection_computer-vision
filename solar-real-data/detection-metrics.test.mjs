import test from 'node:test';import assert from 'node:assert/strict';
import {evaluateBoxes,boxIoU} from './detection-metrics.mjs';
const a={x1:0,y1:0,x2:1,y2:1};
test('exact detection and disjoint boxes have expected overlap',()=>{assert.equal(boxIoU(a,a),1);assert.equal(boxIoU(a,{x1:2,y1:2,x2:3,y2:3}),0);const m=evaluateBoxes([{id:'a',truth:[a],predictions:[{...a,score:.9}]}]);assert.equal(m.tp,1);assert.ok(Math.abs(m.ap-1)<1e-12);});
test('duplicate detections cannot claim the same reference twice',()=>{const m=evaluateBoxes([{id:'a',truth:[a],predictions:[{...a,score:.9},{...a,score:.8}]}]);assert.equal(m.tp,1);assert.equal(m.fp,1);assert.equal(m.precision,.5);});
test('empty detections count misses and matches cannot cross image boundaries',()=>{const m=evaluateBoxes([{id:'a',truth:[a],predictions:[]},{id:'b',truth:[],predictions:[{...a,score:.9}]}]);assert.equal(m.tp,0);assert.equal(m.fp,1);assert.equal(m.fn,1);assert.equal(m.ap,0);});
