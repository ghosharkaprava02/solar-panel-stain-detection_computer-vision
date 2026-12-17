import { readFile,writeFile,mkdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { sharp } from './runtime.mjs';
import { insideQuad } from './annotation.mjs';
import { validateCorners } from '../stain-coverage-js/rectify.mjs';
import { proposeMask } from './proposal.mjs';
const root=fileURLToPath(new URL('.',import.meta.url));
const records=JSON.parse(await readFile(join(root,'data/processed/manifest.json')));
const audit=JSON.parse(await readFile(join(root,'data/audit/preparation_report.json')));
// Approximate visible glass regions chosen from pilot contact sheets. These are
// annotation aids, not calibrated geometry or reviewed panel boundaries.
const seeds={
 ROI_75:[[25,10],[625,10],[620,590],[20,625]],ROI_84:[[25,70],[600,35],[620,625],[25,625]],
 ROI_18:[[15,15],[590,15],[630,625],[15,625]],ROI_51:[[65,10],[625,10],[625,620],[50,585]],
 ROI_96:[[10,15],[430,15],[625,600],[160,625]],ROI_38:[[15,15],[625,15],[625,625],[15,625]],
 ROI_125:[[200,20],[625,20],[625,620],[20,605]],ROI_155:[[10,430],[625,35],[625,330],[10,625]],
 ROI_101:[[150,15],[625,15],[625,625],[410,625]],ROI_86:[[180,15],[625,15],[625,390],[530,340]],
 ROI_95:[[15,520],[535,15],[625,15],[625,130]],ROI_128:[[20,10],[600,10],[340,305],[30,600]],
 ROI_109:[[30,15],[195,15],[590,625],[405,625]],ROI_171:[[15,25],[625,230],[625,625],[15,420]],
 ROI_108:[[15,15],[625,15],[625,625],[15,625]],ROI_146:[[195,20],[625,20],[625,625],[575,625]],
 ROI_104:[[300,15],[610,15],[280,625],[15,625]],ROI_22:[[15,15],[625,15],[625,625],[15,625]],
 ROI_107:[[15,355],[625,15],[625,270],[15,625]],ROI_100:[[15,15],[395,15],[625,625],[235,625]],
 ROI_52:[[15,45],[610,20],[620,625],[15,625]],ROI_174:[[15,20],[625,20],[625,625],[15,450]],
 ROI_152:[[220,15],[625,15],[470,625],[15,625]],ROI_117:[[15,25],[625,55],[625,625],[15,625]],
 ROI_127:[[15,355],[625,35],[625,590],[15,625]],ROI_81:[[15,15],[610,15],[625,620],[20,570]],
 ROI_132:[[15,20],[625,50],[625,625],[15,430]],ROI_17:[[15,15],[625,15],[625,625],[15,625]],
 ROI_61:[[20,20],[600,15],[625,610],[35,625]],ROI_40:[[15,15],[610,15],[560,625],[15,625]],
};
const summary=[];
for(const id of audit.pilot.ids){
 const record=records.find(row=>row.id===id);
 if(record.originalSplit!=='train')throw new Error('Proposal generation is restricted to original training images.');
 const bytes=await readFile(join(root,record.image));
 if(createHash('sha256').update(bytes).digest('hex')!==record.sha256)throw new Error('Source hash mismatch.');
 const corners=seeds[id];validateCorners(corners,record.width,record.height);
 const rgb=await sharp(bytes).removeAlpha().toColourspace('srgb').raw().toBuffer();
 const {mask,stats}=proposeMask(rgb,record.width,record.height,corners,record.boxes);
 const dir=join(root,'data/proposals',id);await mkdir(dir,{recursive:true});
 const png=await sharp(mask,{raw:{width:record.width,height:record.height,channels:1}}).png().toBuffer();
 const proposalId=createHash('sha256').update(JSON.stringify({version:1,source:record.sha256,corners})).update(mask).digest('hex');
 const metadata={id,proposalId,sourceSha256:record.sha256,maskSha256:createHash('sha256').update(png).digest('hex'),
   width:record.width,height:record.height,status:'machine_draft',corners,targetScope:'visible_region',
   method:'box_colour_v1',boundaryMethod:'Assistant approximate visible-region quadrilateral from contact-sheet inspection; requires correction.',
   maskMethod:'Original training boxes plus local RGB colour/brightness contrast; uncertain pixels retained. No synthetic-model predictions used.',
   referenceStatus:'NOT ground truth. Neither geometry nor labels have been approved by a human.',
   limits:'May miss diffuse soil, confuse reflections or grid lines, and exclude stains outside source boxes. Selected regions may crop deposits. No physical coverage or confidence calibration is claimed.',
   stats,createdAt:new Date().toISOString()};
 await writeFile(join(dir,'mask.png'),png);await writeFile(join(dir,'proposal.json'),JSON.stringify(metadata,null,2));
 const overlay=Buffer.from(rgb);
 for(let y=0;y<record.height;y++)for(let x=0;x<record.width;x++){
  const i=y*record.width+x;if(!insideQuad(x,y,corners))continue;
  const colour=mask[i]===1?[245,90,70]:mask[i]===255?[180,100,225]:null;
  if(colour)for(let c=0;c<3;c++)overlay[3*i+c]=Math.round(.6*overlay[3*i+c]+.4*colour[c]);
 }
 await sharp(overlay,{raw:{width:record.width,height:record.height,channels:3}}).jpeg({quality:90}).toFile(join(dir,'overlay.jpg'));
 summary.push({id,proposalId,...stats});
}
await writeFile(join(root,'data/proposals/summary.json'),JSON.stringify({method:'box_colour_v1',status:'unreviewed_training_pilot_only',images:summary},null,2));
console.log(`Prepared ${summary.length} machine drafts. No manual annotations overwritten; zero automatic approvals.`);
for(let start=0;start<summary.length;start+=15){
 const layers=[];
 for(let k=0;k<Math.min(15,summary.length-start);k++){
  const id=summary[start+k].id;
  layers.push({input:await sharp(join(root,'data/proposals',id,'overlay.jpg')).resize(192,192).toBuffer(),left:(k%5)*200,top:Math.floor(k/5)*220});
  layers.push({input:Buffer.from(`<svg width="200" height="25"><text x="5" y="18" font-size="14">${id}</text></svg>`),left:(k%5)*200,top:Math.floor(k/5)*220+192});
 }
 await sharp({create:{width:1000,height:660,channels:3,background:'white'}}).composite(layers).jpeg().toFile(join(root,'data/proposals',`contact-${start}.jpg`));
}
