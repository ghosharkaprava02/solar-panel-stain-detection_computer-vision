import { readFile } from 'node:fs/promises';
const audit=JSON.parse(await readFile(new URL('data/audit/preparation_report.json',import.meta.url)));
const counts={unstarted:0,draft:0,reviewed:0};
for(const id of audit.pilot.ids){try{const base=new URL(`data/annotations/${id}/`,import.meta.url);const {revision}=JSON.parse(await readFile(new URL('latest.json',base)));const record=JSON.parse(await readFile(new URL(`${revision}/annotation.json`,base)));counts[record.status]++;}catch(e){if(e.code==='ENOENT')counts.unstarted++;else throw e;}}
let machineDrafts=0;
for(const id of audit.pilot.ids){try{await readFile(new URL(`data/proposals/${id}/proposal.json`,import.meta.url));machineDrafts++;}catch(e){if(e.code!=='ENOENT')throw e;}}
async function optional(path){try{return JSON.parse(await readFile(new URL(path,import.meta.url)));}catch(e){if(e.code==='ENOENT')return null;throw e;}}
const preparation=await optional('data/experiments/detection_v1/preparation.json');
const training=await optional('runs/yolo11n_real_v1/training-summary.json');
const evaluation=await optional('runs/yolo11n_real_v1/metrics.json');
const comparison=await optional('runs/study_v1/comparison.json');
console.log(JSON.stringify({sourceIds:audit.canonicalSourceIds,
  automaticDetection:{prepared:!!preparation,counts:preparation?.counts,trained:!!training,evaluated:!!evaluation,comparisonSaved:!!comparison,manualLabelsRequired:false,splitStatus:preparation?'frozen_automatic_similarity_groups':'not_prepared',independenceCaution:preparation?.independenceCaution},
  optionalMaskPilot:{counts,machineDraftsAvailable:machineDrafts,machineDraftsAreReviewedGroundTruth:false},
  pixelSegmentationExperimentReady:false,reason:'The detection experiment uses existing public boxes. Verified real-pixel stain-percentage accuracy remains unavailable because the current dataset has no stain masks.'},null,2));
