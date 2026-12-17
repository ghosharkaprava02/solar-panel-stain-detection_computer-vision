import test from 'node:test';
import assert from 'node:assert/strict';
import {detectionGroups} from './detection-split.mjs';
test('transitive similarity and exact duplicates never span experiment splits',()=>{
 const r=[{id:'ROI_1',sha256:'a',originalSplit:'train'},{id:'ROI_2',sha256:'b',originalSplit:'valid'},{id:'ROI_3',sha256:'c',originalSplit:'test'},{id:'ROI_4',sha256:'a',originalSplit:'train'},{id:'ROI_5',sha256:'e',originalSplit:'train'}];
 const a=detectionGroups(r,[{left:'ROI_1',right:'ROI_2',distance:6},{left:'ROI_2',right:'ROI_3',distance:4}]);
 assert.equal(a.groups.length,2);assert.deepEqual(a.records.slice(0,4).map(v=>v.experimentSplit),['test','test','test','test']);assert.equal(a.records[4].experimentSplit,'train');
 assert.deepEqual(detectionGroups(r,[]),detectionGroups(r,[]));
});
