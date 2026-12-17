export function boxIoU(a,b){
 const intersection=Math.max(0,Math.min(a.x2,b.x2)-Math.max(a.x1,b.x1))*Math.max(0,Math.min(a.y2,b.y2)-Math.max(a.y1,b.y1));
 const union=(a.x2-a.x1)*(a.y2-a.y1)+(b.x2-b.x1)*(b.y2-b.y1)-intersection;
 return union>0?intersection/union:0;
}
export function evaluateBoxes(images,iou=0.5,confidence=0){
 const total=images.reduce((n,r)=>n+r.truth.length,0),used=new Map(images.map(r=>[r.id,new Set()]));
 const predictions=images.flatMap(r=>r.predictions.filter(p=>p.score>=confidence).map(p=>({...p,id:r.id}))).sort((a,b)=>b.score-a.score||a.id.localeCompare(b.id));
 const rows=new Map(images.map(r=>[r.id,r]));let tp=0,fp=0;const curve=[];
 for(const prediction of predictions){const truth=rows.get(prediction.id).truth;let index=-1,best=iou;
  for(let j=0;j<truth.length;j++){if(used.get(prediction.id).has(j))continue;const overlap=boxIoU(prediction,truth[j]);if(overlap>=best){best=overlap;index=j;}}
  if(index>=0){tp++;used.get(prediction.id).add(index);}else fp++;
  curve.push({recall:total?tp/total:0,precision:tp/(tp+fp)});
 }
 const precision=tp+fp?tp/(tp+fp):0,recall=total?tp/total:0;
 let ap=0;for(let k=0;k<=100;k++)ap+=Math.max(0,...curve.filter(p=>p.recall>=k/100).map(p=>p.precision))/101;
 return{groundTruthBoxes:total,predictions:predictions.length,tp,fp,fn:total-tp,precision,recall,f1:precision+recall?2*precision*recall/(precision+recall):0,ap:total?ap:null,iou,confidence};
}
export function summariseLocalisation(images,confidence){
 const thresholds=Array.from({length:10},(_,i)=>.5+.05*i);
 const metrics=evaluateBoxes(images,.5,confidence);
 return{...metrics,AP50:evaluateBoxes(images,.5,0).ap,AP50_95:thresholds.map(v=>evaluateBoxes(images,v,0).ap).reduce((a,b)=>a+b,0)/10,
  task:'Class-agnostic bounding-box localisation, not pixel segmentation or physical coverage',apMethod:'101-point interpolated precision; confidence-sorted greedy matching per image at each IoU threshold.'};
}
