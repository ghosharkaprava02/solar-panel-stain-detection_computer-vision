import {readFile,writeFile,mkdir} from 'node:fs/promises';import {join,resolve} from 'node:path';import {fileURLToPath} from 'node:url';import {createHash} from 'node:crypto';
import {ort,sharp} from './runtime.mjs';import {nmsAndClip} from './detector-postprocess.mjs';
const root=fileURLToPath(new URL('.',import.meta.url));
const args=Object.fromEntries(process.argv.slice(2).reduce((a,v,i,list)=>{if(i%2===0)a.push([v.replace(/^--/,''),list[i+1]]);return a;},[]));
if(!args.image)throw new Error('Usage: node detect.mjs --image PHOTO --out OUTPUT_DIRECTORY [--confidence 0.25]');
const model=resolve(args.model||join(root,'runs/yolo11n_real_v1/weights/best.onnx'));
let confidence=Number(args.confidence??.25);if(!args.confidence){try{const report=JSON.parse(await readFile(join(root,'runs/study_v1/comparison.json')));confidence=report.results.yolo11n_real_v1.confidence;}catch(e){if(e.code!=='ENOENT')throw e;}}
if(!Number.isFinite(confidence)||confidence<=0||confidence>=1)throw new Error('Confidence must be between zero and one.');
const bytes=await readFile(resolve(args.image));const original=await sharp(bytes).rotate().removeAlpha().toColourspace('srgb').raw().toBuffer({resolveWithObject:true});
const {width,height}=original.info,ratio=Math.min(640/width,640/height),w=Math.round(width*ratio),h=Math.round(height*ratio),left=Math.floor((640-w)/2),top=Math.floor((640-h)/2);
const input=await sharp(original.data,{raw:{width,height,channels:3}}).resize(w,h).extend({left,right:640-w-left,top,bottom:640-h-top,background:{r:114,g:114,b:114}}).raw().toBuffer();
const tensor=new Float32Array(640*640*3);for(let i=0;i<640*640;i++)for(let c=0;c<3;c++)tensor[c*640*640+i]=input[i*3+c]/255;
const session=await ort.InferenceSession.create(model,{executionProviders:['cpu'],intraOpNumThreads:4});let boxes=[];const start=performance.now();
try{const result=await session.run({[session.inputNames[0]]:new ort.Tensor('float32',tensor,[1,3,640,640])});const output=result[session.outputNames[0]],n=output.dims[2];if(output.dims[1]!==6)throw new Error('Expected raw YOLO11 two-class output [1,6,N].');
 for(let i=0;i<n;i++){const a=output.data,classId=a[4*n+i]>=a[5*n+i]?0:1,score=a[(4+classId)*n+i];if(score<confidence)continue;const cx=a[i],cy=a[n+i],bw=a[2*n+i],bh=a[3*n+i];boxes.push({x1:(cx-bw/2-left)/ratio,y1:(cy-bh/2-top)/ratio,x2:(cx+bw/2-left)/ratio,y2:(cy+bh/2-top)/ratio,classId,score});}
 boxes=nmsAndClip(boxes,width,height);
}finally{await session.release();}
const ms=performance.now()-start,dir=resolve(args.out||join(root,'runs/js-inference',createHash('sha256').update(bytes).digest('hex').slice(0,12)));await mkdir(dir,{recursive:true});
const names=['dust','bird-droppings'];
const shapes=boxes.map(b=>`<rect x="${b.x1}" y="${b.y1}" width="${Math.max(0,b.x2-b.x1)}" height="${Math.max(0,b.y2-b.y1)}" fill="none" stroke="${b.classId?'#ffe05b':'#ff7957'}" stroke-width="2"/><text x="${b.x1}" y="${Math.max(15,b.y1-4)}" font-size="13" font-family="Arial" fill="#ffffff" stroke="#102d41" stroke-width=".3">${names[b.classId]} ${b.score.toFixed(2)}</text>`).join('');
const svg=Buffer.from(`<svg width="${width}" height="${height}">${shapes}</svg>`);
await sharp(original.data,{raw:{width,height,channels:3}}).composite([{input:svg}]).png().toFile(join(dir,'detections.png'));
const report={modelSha256:createHash('sha256').update(await readFile(model)).digest('hex'),sourceSha256:createHash('sha256').update(bytes).digest('hex'),width,height,confidence,inferenceAndNmsMs:ms,boxes:boxes.map(b=>({...b,className:names[b.classId]})),coverageStatus:'Bounding boxes locate deposits. They are not stain masks or validated physical-area percentages.'};
await writeFile(join(dir,'detections.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({output:dir,detections:boxes.length,inferenceAndNmsMs:ms}));

