import test from 'node:test';
import assert from 'node:assert/strict';
import { proposeMask } from './proposal.mjs';
import { proposalLineage } from './proposal-store.mjs';
test('box-colour proposals preserve exclusions and localize an artificial deposit rather than filling its box',()=>{
 const width=30,height=30,rgb=Buffer.alloc(width*height*3);
 for(let i=0;i<width*height;i++){rgb[3*i]=35;rgb[3*i+1]=65;rgb[3*i+2]=100;}
 for(let y=13;y<17;y++)for(let x=13;x<17;x++){const i=y*width+x;rgb[3*i]=205;rgb[3*i+1]=205;rgb[3*i+2]=205;}
 const {mask,stats}=proposeMask(rgb,width,height,[[2,2],[27,2],[27,27],[2,27]],[{classId:1,x:.5,y:.5,width:.4,height:.4}]);
 assert.equal(mask[0],255);assert.equal(mask[5*width+5],0);assert.equal(mask[14*width+14],1);
 assert.equal(mask[10*width+10],255);assert.equal(stats.proposedStainPixels,16);
 assert.equal(stats.surfaceRegionPixels,stats.proposedStainPixels+stats.proposedCleanPixels+stats.uncertainInsidePixels);
});
test('a box without usable local reference stays uncertain',()=>{
 const rgb=Buffer.alloc(30*30*3,100);const {mask}=proposeMask(rgb,30,30,[[0,0],[29,0],[29,29],[0,29]],[{classId:0,x:.5,y:.5,width:1,height:1}]);
 assert.ok(mask.every(v=>v===255));
});
test('machine lineage survives later revisions and requires explicit review acknowledgement',()=>{
 const proposal={proposalId:'proposal-1',method:'box_colour_v1',sourceSha256:'source',maskSha256:'mask'};
 assert.throws(()=>proposalLineage(null,proposal,'stale','draft',false),/stale/);
 const lineage=proposalLineage(null,proposal,'proposal-1','draft',false);
 assert.equal(lineage.kind,'machine_assisted');
 assert.throws(()=>proposalLineage({annotationProvenance:lineage},null,null,'reviewed',false),/Confirm/);
 assert.deepEqual(proposalLineage({annotationProvenance:lineage},null,null,'reviewed',true),lineage);
 assert.equal(proposalLineage(null,null,null,'draft',false),null);
});
