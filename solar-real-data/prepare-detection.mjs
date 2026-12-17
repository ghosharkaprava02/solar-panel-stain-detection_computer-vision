import {readFile,writeFile,mkdir,copyFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {join,resolve} from 'node:path';
import {detectionGroups} from './detection-split.mjs';
const root=fileURLToPath(new URL('.',import.meta.url));
const records=JSON.parse(await readFile(join(root,'data/processed/manifest.json')));
const edges=JSON.parse(await readFile(join(root,'data/audit/perceptual_candidates.json')));
const audit=JSON.parse(await readFile(join(root,'data/audit/preparation_report.json')));
const grouped=detectionGroups(records,edges);
const directory=join(root,'data/experiments/detection_v1');await mkdir(directory,{recursive:true});
const config={schemaVersion:1,name:'detection_v1',archiveSha256:audit.archiveSha256,
 method:'Canonical filename IDs plus exact SHA and DCT similarity edges <=6, grouped transitively. Test takes precedence over val, then train. Author split retained where groups allow.',
 claim:'Exploratory automated similarity-group holdout. Physical-panel/site independence is not established. Earlier qualitative inspection of some source images is documented; this is not an untouched external-site test.',
 annotations:'Only the public authors bounding boxes. No generated proposals, synthetic masks or manual annotations used.',
 classes:['dust','bird-droppings'],groups:grouped.groups,
 records:grouped.records.map(r=>({id:r.id,sha256:r.sha256,sourceSplit:r.originalSplit,split:r.experimentSplit,group:r.experimentGroup,classes:r.classCounts,boxes:r.boxes}))};
const fingerprint=createHash('sha256').update(JSON.stringify(config)).digest('hex');
const frozen=join(directory,'split.json');
try{const old=JSON.parse(await readFile(frozen));if(old.fingerprint!==fingerprint)throw new Error('Frozen split differs. Create a new named experiment instead of silently changing it.');}catch(e){if(e.code!=='ENOENT')throw e;await writeFile(frozen,JSON.stringify({...config,fingerprint,frozenAt:new Date().toISOString()},null,2),{flag:'wx'});}
const counts={},objects={};
for(const r of grouped.records){
 if(r.labelErrors.length)throw new Error('Invalid author labels.');
 const source=join(root,r.image),bytes=await readFile(source);
 if(createHash('sha256').update(bytes).digest('hex')!==r.sha256)throw new Error('Image hash mismatch.');
 for(const kind of ['images','labels'])await mkdir(join(directory,kind,r.experimentSplit),{recursive:true});
 await copyFile(source,join(directory,'images',r.experimentSplit,`${r.id}.jpg`));
 const labels=r.boxes.map(b=>[b.classId,b.x,b.y,b.width,b.height].join(' ')).join('\n');
 await writeFile(join(directory,'labels',r.experimentSplit,`${r.id}.txt`),labels+'\n');
 counts[r.experimentSplit]=(counts[r.experimentSplit]||0)+1;
 objects[r.experimentSplit]||=[0,0];for(const b of r.boxes)objects[r.experimentSplit][b.classId]++;
}
const yaml=`path: ${JSON.stringify(resolve(directory).replaceAll('\\','/'))}\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: dust\n  1: bird-droppings\n`;
await writeFile(join(directory,'dataset.yaml'),yaml);
const report={fingerprint,counts,objects,groups:grouped.groups.length,canonicalImages:records.length,
 moved:config.records.filter(r=>r.split!==(r.sourceSplit==='valid'?'val':r.sourceSplit)).map(r=>({id:r.id,from:r.sourceSplit,to:r.split})),
 annotationSource:config.annotations,independenceCaution:config.claim};
await writeFile(join(directory,'preparation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));
