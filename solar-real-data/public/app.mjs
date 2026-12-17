const $=id=>document.getElementById(id);
const canvas=$('canvas'), ctx=canvas.getContext('2d');
const layer=document.createElement('canvas'); layer.width=640;layer.height=640;
const lc=layer.getContext('2d');
let records=[],index=0,source=null,mask=new Uint8Array(640*640).fill(255),corners=[],applied=[],mode='boundary';
let revision=null,dirty=false,painting=false,undo=[],generation=0,previousPoint=null,overlayDirty=true;
let proposalId=null,assisted=false,cornerDragging=-1;
function message(text,error=false){$('message').textContent=text;$('message').classList.toggle('error',error);}
function inside(x,y,quad){return quad.every((a,i)=>{const b=quad[(i+1)%4];return(b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0])>=-1e-6;});}
function validQuad(q){return q.length===4 && q.every((a,i)=>{const b=q[(i+1)%4],c=q[(i+2)%4];return(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])>1e-6;});}
function changed(){dirty=true;overlayDirty=true;$('mask-reviewed').checked=false;$('proposal-reviewed').checked=false;}
function snapshot(){undo.push({mask:mask.slice(),corners:structuredClone(applied)});if(undo.length>20)undo.shift();}
function chooseMode(value){mode=value;for(const b of document.querySelectorAll('[data-mode]'))b.classList.toggle('active',b.dataset.mode===value);$('boundary').classList.toggle('active',value==='boundary');$('canvas-hint').textContent=value==='boundary'?`Drag a numbered corner, or click four new corners in order: top left, top right, bottom right, bottom left. Selected: ${corners.length}/4. Then Apply boundary.`:'Correct the suggestions. Use uncertain / exclude for frames, occlusion and ambiguity; inspect outside the source boxes for missed stains.';}
function render(){
  ctx.clearRect(0,0,640,640);if(!source)return;ctx.drawImage(source,0,0,640,640);
  if(overlayDirty){const pixels=lc.createImageData(640,640);for(let i=0;i<mask.length;i++){const p=i*4;if(mask[i]===1){pixels.data[p]=245;pixels.data[p+1]=90;pixels.data[p+2]=70;pixels.data[p+3]=145;}else if(mask[i]===255 && applied.length===4 && inside(i%640,Math.floor(i/640),applied)){pixels.data[p]=180;pixels.data[p+1]=100;pixels.data[p+2]=225;pixels.data[p+3]=125;}}lc.putImageData(pixels,0,0);overlayDirty=false;}
  if($('show-mask').checked)ctx.drawImage(layer,0,0);
  if($('show-boxes').checked){ctx.lineWidth=1.5;ctx.strokeStyle='#ffe65d';for(const b of records[index].boxes)ctx.strokeRect((b.x-b.width/2)*640,(b.y-b.height/2)*640,b.width*640,b.height*640);}
  const q=mode==='boundary'?corners:applied;if(q.length){ctx.beginPath();q.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));if(q.length===4)ctx.closePath();ctx.strokeStyle='#5affd5';ctx.lineWidth=2;ctx.stroke();q.forEach((p,i)=>{ctx.fillStyle='#102d41';ctx.beginPath();ctx.arc(...p,11,0,2*Math.PI);ctx.fill();ctx.fillStyle='white';ctx.font='bold 13px Arial';ctx.fillText(String(i+1),p[0]-4,p[1]+4);});}
}
function coords(e){const r=canvas.getBoundingClientRect();return[Math.max(0,Math.min(639,(e.clientX-r.left)*640/r.width)),Math.max(0,Math.min(639,(e.clientY-r.top)*640/r.height))];}
function dab(x,y){const radius=Number($('radius').value),value=mode==='stain'?1:mode==='clean'?0:255;for(let yy=Math.max(0,Math.floor(y-radius));yy<=Math.min(639,Math.ceil(y+radius));yy++)for(let xx=Math.max(0,Math.floor(x-radius));xx<=Math.min(639,Math.ceil(x+radius));xx++)if((xx-x)**2+(yy-y)**2<=radius**2 && inside(xx,yy,applied))mask[yy*640+xx]=value;}
canvas.addEventListener('pointerdown',e=>{if(!source)return;const p=coords(e);if(mode==='boundary'){cornerDragging=corners.findIndex(q=>Math.hypot(q[0]-p[0],q[1]-p[1])<18);if(cornerDragging>=0){canvas.setPointerCapture(e.pointerId);return;}if(corners.length===4)corners=[];corners.push(p);dirty=true;$('boundary-reviewed').checked=false;chooseMode('boundary');render();return;}if(applied.length!==4)return message('Apply four valid boundary corners first.',true);snapshot();painting=true;previousPoint=p;canvas.setPointerCapture(e.pointerId);dab(...p);changed();render();});
canvas.addEventListener('pointermove',e=>{if(cornerDragging>=0){corners[cornerDragging]=coords(e);dirty=true;$('boundary-reviewed').checked=false;render();return;}if(!painting)return;const p=coords(e),distance=Math.hypot(p[0]-previousPoint[0],p[1]-previousPoint[1]),steps=Math.max(1,Math.ceil(distance/2));for(let i=1;i<=steps;i++)dab(previousPoint[0]+(p[0]-previousPoint[0])*i/steps,previousPoint[1]+(p[1]-previousPoint[1])*i/steps);previousPoint=p;changed();render();});
for(const event of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(event,()=>{painting=false;cornerDragging=-1;previousPoint=null;});
$('boundary').onclick=()=>{corners=structuredClone(applied);chooseMode('boundary');render();};
$('start-blank').onclick=()=>{if(!confirm('Replace the current labels with a blank mask? This does not delete earlier saved revisions.'))return;snapshot();mask.fill(255);applied=[];corners=[];$('boundary-reviewed').checked=false;changed();chooseMode('boundary');render();message('Blank mask started. Set and apply a boundary. Machine-assistance history is retained for transparency.');};
$('apply-boundary').onclick=()=>{if(!validQuad(corners))return message('Use a convex quadrilateral in top-left, top-right, bottom-right, bottom-left order.',true);snapshot();const next=new Uint8Array(mask.length).fill(255);for(let y=0;y<640;y++)for(let x=0;x<640;x++)if(inside(x,y,corners)){const i=y*640+x;next[i]=applied.length===4 && inside(x,y,applied)?mask[i]:0;}mask=next;applied=structuredClone(corners);$('boundary-reviewed').checked=false;changed();chooseMode('stain');message('Boundary applied. Inspect the whole region and paint stains and exclusions.');render();};
for(const button of document.querySelectorAll('[data-mode]'))button.onclick=()=>{chooseMode(button.dataset.mode);render();};
$('undo').onclick=()=>{const last=undo.pop();if(!last)return;mask=last.mask;applied=last.corners;corners=structuredClone(applied);$('boundary-reviewed').checked=false;changed();render();};
for(const id of ['show-mask','show-boxes'])$(id).onchange=render;
$('radius').oninput=()=>{$('radius-value').textContent=`${$('radius').value} px`;};
for(const id of ['scope','panel-group','reviewer','notes','boundary-reviewed','mask-reviewed','proposal-reviewed'])$(id).addEventListener('input',()=>{dirty=true;if(id==='scope')$('boundary-reviewed').checked=false;});
function mask64(){let text='';for(let i=0;i<mask.length;i+=8192)text+=String.fromCharCode(...mask.subarray(i,i+8192));return btoa(text);}
async function save(status){
  if(JSON.stringify(corners)!==JSON.stringify(applied))return message('Apply or finish the boundary before saving.',true);
  const record=records[index];const payload={status,expectedRevision:revision,corners:applied,maskBase64:mask64(),targetScope:$('scope').value,physicalPanelGroup:$('panel-group').value,reviewer:$('reviewer').value,notes:$('notes').value,boundaryReviewed:$('boundary-reviewed').checked,maskReviewed:$('mask-reviewed').checked,proposalId,proposalAcknowledged:$('proposal-reviewed').checked};
  $('save-draft').disabled=$('save-reviewed').disabled=true;
  try{const response=await fetch(`/api/annotation/${record.id}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});const result=await response.json();if(!response.ok)throw new Error(result.error);revision=result.revision;record.annotationStatus=status;dirty=false;localStorage.setItem('solar-reviewer',$('reviewer').value);updateProgress();message(`Saved ${status} revision ${revision.slice(0,8)}. Earlier revisions are retained.`);}catch(e){message(e.message,true);}finally{$('save-draft').disabled=$('save-reviewed').disabled=false;}
}
$('save-draft').onclick=()=>save('draft');$('save-reviewed').onclick=()=>save('reviewed');
function updateProgress(){$('review-count').textContent=`${records.filter(r=>r.annotationStatus==='reviewed').length} / ${records.length}`;$('source-status').textContent=records[index].annotationStatus;}
async function load(next){
  if(dirty&&!confirm('Discard unsaved changes to this image?')){$('image-select').value=String(index);return;}
  const ticket=++generation;index=(next+records.length)%records.length;const record=records[index];$('image-select').value=String(index);source=null;$('loading').hidden=false;render();$('diagnostic').open=false;$('diagnostic-image').removeAttribute('src');
  try{const[response,image,proposalResponse]=await Promise.all([fetch(`/api/annotation/${record.id}`),new Promise((resolve,reject)=>{const image=new Image();image.onload=()=>resolve(image);image.onerror=()=>reject(new Error('Could not load the source image.'));image.src=`/api/image/${record.id}`;}),fetch(`/api/proposal/${record.id}`)]);if(!response.ok)throw new Error('Could not load saved annotation.');const saved=await response.json();let proposal=null;if(!saved){if(!proposalResponse.ok)throw new Error('Could not load the machine draft.');proposal=await proposalResponse.json();}if(ticket!==generation)return;
    const loaded=saved||proposal;
    source=image;mask=loaded?Uint8Array.from(atob(loaded.maskBase64),c=>c.charCodeAt(0)):new Uint8Array(640*640).fill(255);if(mask.length!==640*640)throw new Error('Saved mask has unexpected dimensions.');
    applied=loaded?.corners||[];corners=structuredClone(applied);revision=saved?.revision||null;undo=[];dirty=false;overlayDirty=true;
    proposalId=proposal?.proposalId||null;assisted=!!(proposal||saved?.annotationProvenance);$('draft-notice').hidden=!assisted;$('draft-notice').querySelector('strong').textContent=saved?.status==='reviewed'?'Machine-assisted annotation · reviewed':'Machine draft · needs your review';$('proposal-reviewed').checked=saved?.proposalAcknowledged||false;
    $('scope').value=loaded?.targetScope||'visible_region';$('panel-group').value=saved?.physicalPanelGroup||'';$('reviewer').value=saved?.reviewer||localStorage.getItem('solar-reviewer')||'';$('notes').value=saved?.notes||'';$('boundary-reviewed').checked=saved?.boundaryReviewed||false;$('mask-reviewed').checked=saved?.maskReviewed||false;
    $('show-boxes').checked=false;$('show-mask').checked=true;$('image-info').textContent=`${record.id} · ${record.width} × ${record.height} · original ${record.originalSplit}. Source boxes: ${record.classCounts[0]} dust, ${record.classCounts[1]} bird deposits.`;
    chooseMode(applied.length===4?'stain':'boundary');updateProgress();if(proposal)$('source-status').textContent='Machine draft';message(saved?`Loaded ${saved.status} revision ${revision.slice(0,8)}.`:proposal?'Machine draft loaded. Check boundary, red stain suggestions and purple uncertainty; save a draft if unresolved.':'Unstarted: no pixel mask has been reviewed.');render();
  }catch(e){message(e.message,true);}finally{if(ticket===generation)$('loading').hidden=true;}
}
$('image-select').onchange=e=>load(Number(e.target.value));$('previous').onclick=()=>load(index-1);$('next').onclick=()=>load(index+1);
$('diagnostic').ontoggle=()=>{if($('diagnostic').open)$('diagnostic-image').src=`/api/diagnostic/${records[index].id}`;};
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue='';}});
try{const response=await fetch('/api/manifest');if(!response.ok)throw new Error('Data manifest unavailable. Run node prepare.mjs.');const data=await response.json();records=data.records;for(const[r,record]of records.entries()){$('image-select').add(new Option(record.id,String(r)));}await load(0);}catch(e){message(e.message,true);$('loading').hidden=true;}
