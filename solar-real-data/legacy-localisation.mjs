import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {join} from 'node:path';import {fileURLToPath} from 'node:url';import {createHash} from 'node:crypto';
import {ort,sharp} from './runtime.mjs';
import {prepareModelInput,maskFromLogits} from '../stain-coverage-js/coverage.mjs';
const root=fileURLToPath(new URL('.',import.meta.url));
const split=JSON.parse(await readFile(join(root,'data/experiments/detection_v1/split.json')));
const model=join(root,'../stain-coverage-js/models/stain_segmenter.onnx');
const session=await ort.InferenceSession.create(model,{executionProviders:['cpu'],intraOpNumThreads:4});
const all=[];
try{for(const record of split.records.filter(r=>r.split!=='train')){
 const pixels=await sharp(join(root,'data/experiments/detection_v1/images',record.split,`${record.id}.jpg`)).resize(512,512).removeAlpha().toColourspace('srgb').raw().toBuffer();
 const start=performance.now();const output=await session.run({input_image:new ort.Tensor('float32',prepareModelInput(pixels),[1,3,512,512])});
 const logits=output.stain_logits.data,mask=maskFromLogits(logits),seen=new Uint8Array(mask.length),predictions=[];
 for(let i=0;i<mask.length;i++){if(!mask[i]||seen[i])continue;const stack=[i];seen[i]=1;let count=0,x0=512,y0=512,x1=0,y1=0,max=-Infinity;
  while(stack.length){const n=stack.pop(),x=n%512,y=Math.floor(n/512);count++;x0=Math.min(x0,x);x1=Math.max(x1,x+1);y0=Math.min(y0,y);y1=Math.max(y1,y+1);max=Math.max(max,logits[n]);for(const[xx,yy]of[[x-1,y],[x+1,y],[x,y-1],[x,y+1]]){if(xx<0||xx>=512||yy<0||yy>=512)continue;const next=yy*512+xx;if(mask[next]&&!seen[next]){seen[next]=1;stack.push(next);}}}
  if(count>=4)predictions.push({x1:x0/512,y1:y0/512,x2:x1/512,y2:y1/512,score:1/(1+Math.exp(-max)),classId:0});
 }
 const truth=record.boxes.map(b=>({x1:b.x-b.width/2,y1:b.y-b.height/2,x2:b.x+b.width/2,y2:b.y+b.height/2,classId:b.classId}));
 all.push({id:record.id,split:record.split,group:record.group,truth,predictions,inferenceAndComponentsMs:performance.now()-start});
 if(all.length%10===0)console.log(`Legacy localisation ${all.length}/50`);
}}finally{await session.release();}
await mkdir(join(root,'runs/legacy_real_v1'),{recursive:true});
await writeFile(join(root,'runs/legacy_real_v1/predictions.json'),JSON.stringify({modelSha256:createHash('sha256').update(await readFile(model)).digest('hex'),splitFingerprint:split.fingerprint,method:'Synthetic-trained U-Net, raw-frame resize512, logit threshold0, four-neighbour components >=4 pixels. Each component becomes a class-agnostic box. No ground-truth input during prediction.',images:all},null,2));
console.log('Saved legacy box-localisation baseline. No pixel-mask accuracy computed.');
