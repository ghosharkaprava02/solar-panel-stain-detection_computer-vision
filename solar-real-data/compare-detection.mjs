import {readFile,writeFile,mkdir} from 'node:fs/promises';import {join} from 'node:path';import {fileURLToPath} from 'node:url';
import {evaluateBoxes,summariseLocalisation} from './detection-metrics.mjs';
const root=fileURLToPath(new URL('.',import.meta.url));
const names=['legacy_real_v1','yolo11n_real_v1'],results={};
const sources=[];
for(const name of names){const source=JSON.parse(await readFile(join(root,'runs',name,'predictions.json')));sources.push(source);
 const validation=source.images.filter(r=>r.split==='val'),test=source.images.filter(r=>r.split==='test');
 const scores=Array.from({length:19},(_,i)=>(i+1)*.05).map(confidence=>evaluateBoxes(validation,.5,confidence));
 scores.sort((a,b)=>b.f1-a.f1||b.precision-a.precision||b.confidence-a.confidence);
 const confidence=scores[0].confidence;
 results[name]={confidence,thresholdSelection:'Maximum class-agnostic validation F1 at box IoU .5 over .05,.10,...,.95; ties prefer precision, then higher confidence. Test labels are not used.',validation:summariseLocalisation(validation,confidence),test:summariseLocalisation(test,confidence)};
}
if(sources[0].splitFingerprint!==sources[1].splitFingerprint)throw new Error('Models were evaluated on different experiment splits.');
const left=sources[0].images.filter(r=>r.split==='test'),right=sources[1].images.filter(r=>r.split==='test');
if(left.map(r=>r.id).sort().join()!==right.map(r=>r.id).sort().join())throw new Error('Test images differ.');
const groups=[...new Set(right.map(r=>r.group))].sort();let seed=42;
const random=()=>{seed=(1664525*seed+1013904223)>>>0;return seed/4294967296;};
const differences=[];
for(let draw=0;draw<200;draw++){
 const sample=Array.from({length:groups.length},()=>groups[Math.floor(random()*groups.length)]);
 const gather=images=>sample.flatMap((group,k)=>images.filter(r=>r.group===group).map(r=>({...r,id:r.id+'@'+k})));
 differences.push(evaluateBoxes(gather(right),.5,0).ap-evaluateBoxes(gather(left),.5,0).ap);
}
differences.sort((a,b)=>a-b);
const interval={metric:'Difference in class-agnostic AP50: new detector minus legacy component boxes',draws:200,seed:42,method:'Paired bootstrap over automated similarity groups, not verified physical panels',percentile95:[differences[5],differences[194]]};
const report={splitFingerprint:sources[0].splitFingerprint,results,pairedBootstrap:interval,
 limits:['Small same-source evaluation; physical-panel/site independence remains unverified.','Some images were inspected qualitatively before the new experiment.','No clean-panel-only negative evaluation set. No validated real-pixel stain percentage, power loss, or cleaning threshold.','Legacy segmentation is converted to component boxes; the comparison evaluates localisation, not mask quality.','Only supplied public author box labels are references; no machine-generated drafts used as truth.']};
await mkdir(join(root,'runs/study_v1'),{recursive:true});await writeFile(join(root,'runs/study_v1/comparison.json'),JSON.stringify(report,null,2));
const pct=v=>(100*v).toFixed(2)+'%';
let md='# First real-data detection experiment\n\nBoth systems predict from images alone. The table compares class-agnostic bounding-box localisation, not percentage-area accuracy.\n\n| Method | Test AP50 | Test AP50–95 | Precision | Recall | F1 | Validation-selected confidence |\n|---|---:|---:|---:|---:|---:|---:|\n';
for(const name of names){const r=results[name];md+=`| ${name} | ${pct(r.test.AP50)} | ${pct(r.test.AP50_95)} | ${pct(r.test.precision)} | ${pct(r.test.recall)} | ${pct(r.test.f1)} | ${r.confidence.toFixed(2)} |\n`;}
md+='\nThe official two-class detector metrics are stored separately in `runs/yolo11n_real_v1/metrics.json`. They answer a different question because they distinguish dust from bird droppings.\n\n## Uncertainty and interpretation\n\n'+`Paired group-bootstrap AP50 difference, 95% percentile interval: ${(100*interval.percentile95[0]).toFixed(2)} to ${(100*interval.percentile95[1]).toFixed(2)} percentage points. This interval is conditional on the automated groups and small dataset, not proof of new-site generalisation.\n\n`+report.limits.map(v=>'- '+v).join('\n')+'\n';
await writeFile(join(root,'runs/study_v1/RESULTS.md'),md);console.log(JSON.stringify(report,null,2));
