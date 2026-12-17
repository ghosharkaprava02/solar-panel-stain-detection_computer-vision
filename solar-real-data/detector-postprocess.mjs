import {boxIoU} from './detection-metrics.mjs';
export function nmsAndClip(input,width,height,iou=.7,maxDetections=100){
 let boxes=input.filter(b=>Object.values(b).every(Number.isFinite)&&b.x2>b.x1&&b.y2>b.y1).sort((a,b)=>b.score-a.score);
 const kept=[];
 // Match the Python inference order: suppress on raw boxes, then clip.
 // Clipping first can change overlap for predictions extending beyond the image.
 while(boxes.length&&kept.length<maxDetections){const b=boxes.shift();kept.push(b);boxes=boxes.filter(a=>a.classId!==b.classId||boxIoU(a,b)<=iou);}
 return kept.map(b=>({...b,x1:Math.max(0,Math.min(width,b.x1)),y1:Math.max(0,Math.min(height,b.y1)),x2:Math.max(0,Math.min(width,b.x2)),y2:Math.max(0,Math.min(height,b.y2))})).filter(b=>b.x2>b.x1&&b.y2>b.y1);
}
