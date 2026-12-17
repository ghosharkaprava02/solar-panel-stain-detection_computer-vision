import { insideQuad } from './annotation.mjs';
const median=a=>{a.sort((x,y)=>x-y);return a.length?a[Math.floor(a.length/2)]:null;};
function features(rgb,i){const r=rgb[3*i],g=rgb[3*i+1],b=rgb[3*i+2];return{r,g,b,l:(r+g+b)/3,ratio:Math.log((r+8)/(b+8)),blue:b>r+7 && b>=g-7 && b>25};}
export function proposeMask(rgb,width,height,corners,boxes){
 if(rgb.length!==width*height*3)throw new Error('RGB dimensions do not match.');
 const mask=Buffer.alloc(width*height,255),inSurface=new Uint8Array(mask.length),inBox=new Uint8Array(mask.length);
 const bounds=boxes.map(box=>({classId:box.classId,x0:Math.max(0,Math.floor((box.x-box.width/2)*width)),x1:Math.min(width-1,Math.ceil((box.x+box.width/2)*width)),y0:Math.max(0,Math.floor((box.y-box.height/2)*height)),y1:Math.min(height-1,Math.ceil((box.y+box.height/2)*height))}));
 for(const box of bounds)for(let y=box.y0;y<=box.y1;y++)for(let x=box.x0;x<=box.x1;x++)inBox[y*width+x]=1;
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){const i=y*width+x;if(insideQuad(x,y,corners)){inSurface[i]=1;if(!inBox[i]&&features(rgb,i).blue)mask[i]=0;}}
 for(const box of bounds){
  const ratios=[],lights=[];
  const pad=Math.max(5,Math.min(25,Math.round(Math.min(box.x1-box.x0,box.y1-box.y0)*.5)));
  for(let y=Math.max(0,box.y0-pad);y<=Math.min(height-1,box.y1+pad);y++)for(let x=Math.max(0,box.x0-pad);x<=Math.min(width-1,box.x1+pad);x++){
   const i=y*width+x;if(!inSurface[i]||inBox[i])continue;const f=features(rgb,i);if(f.blue){ratios.push(f.ratio);lights.push(f.l);}
  }
  if(ratios.length<12)continue;
  const baseRatio=median(ratios),baseLight=median(lights);
  for(let y=box.y0;y<=box.y1;y++)for(let x=box.x0;x<=box.x1;x++){
   const i=y*width+x;if(!inSurface[i])continue;const f=features(rgb,i);
   const brown=f.ratio>baseRatio+(box.classId===0?.12:.10)&&f.l>baseLight*.85;
   const pale=f.l>baseLight+(box.classId===1?28:40)&&f.ratio>baseRatio+.07;
   if(brown||pale)mask[i]=1;
  }
 }
 // Remove isolated proposed stain specks; keep them uncertain, never clean.
 const seen=new Uint8Array(mask.length);
 for(let i=0;i<mask.length;i++){if(mask[i]!==1||seen[i])continue;const component=[i];seen[i]=1;for(let k=0;k<component.length;k++){const p=component[k],x=p%width,y=Math.floor(p/width);for(const[nx,ny]of[[x-1,y],[x+1,y],[x,y-1],[x,y+1]]){if(nx<0||nx>=width||ny<0||ny>=height)continue;const n=ny*width+nx;if(!seen[n]&&mask[n]===1){seen[n]=1;component.push(n);}}}if(component.length<4)for(const p of component)mask[p]=255;}
 const stats={proposedStainPixels:0,proposedCleanPixels:0,uncertainInsidePixels:0,surfaceRegionPixels:0};
 for(let i=0;i<mask.length;i++)if(inSurface[i]){stats.surfaceRegionPixels++;if(mask[i]===1)stats.proposedStainPixels++;else if(mask[i]===0)stats.proposedCleanPixels++;else stats.uncertainInsidePixels++;}
 return{mask,stats};
}
