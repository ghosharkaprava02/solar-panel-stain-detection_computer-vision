import {fetchJsonWithDeadline} from './request.mjs';
import {imagePoint, convexQuad} from './geometry.mjs';
const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];
const names = {unet_resnet34:'U-Net / ResNet34',segformer_b0:'SegFormer-B0',upernet_convnextv2_atto:'UPerNet / ConvNeXt V2',upernet_mobilenetv4:'UPerNet / MobileNetV4'};
const profiles = {uav_area_study:'Real UAV panel coverage · validation-selected',coverage_assisted:'Coverage-adapted segmentation + screening',initial_pilot:'Original segmentation model',baseline_retained_after_adaptation:'Validation-selected U-Net',clean_negative_adaptation:'Clean-negative adaptation',weak_positive_diffuse:'Weakly supervised adaptation',photometric:'Colour and texture segmentation',photometric_hybrid:'Photometric / CNN hybrid',screening_assisted:'U-Net + MobileNetV4 screening',screening_assisted_hybrid:'Screened, recall-calibrated segmentation'};
const escape = x => String(x).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const state = {image:null,data:null,exampleId:null,previousOutputId:null,points:[],mode:'image',busy:false,result:null,revision:0,loadVersion:0,drag:null};
const canvas = $('#photo-canvas'), context = canvas.getContext('2d');

function message(text,kind='') {$('#message').textContent=text;$('#message').className='message '+kind;}
function invalidate() {state.revision++;state.result=null;$('#result-card').hidden=true;}
function sync() {
  const quad=convexQuad(state.points);$('#corner-tools').hidden=state.mode!=='four_points';
  $('#drop-zone').classList.toggle('selecting',state.mode==='four_points');
  $('#submit').disabled=state.busy||!state.image||(state.mode==='four_points'&&!quad);
  $('#analyse-preview').disabled=$('#submit').disabled;
  $('#undo').disabled=state.busy||!state.points.length;$('#reset').disabled=state.busy||!state.points.length;$('#image-corners').disabled=!state.image||state.busy;
  $('#corner-status').textContent=state.points.length===4&&!quad?'Adjust the corners: use four distinct outer points.':`${state.points.length} of 4 corners selected${quad?' · ready to rectify':''}`;
  $('#area-description').textContent=state.mode==='four_points'?'Selected panel · perspective correction':'Entire image · no perspective correction';
  for(let i=0;i<4;i++)for(let axis=0;axis<2;axis++){
    const input=$(`#point-${i}-${axis}`);input.disabled=i>=state.points.length||state.busy;
    if(document.activeElement!==input)input.value=state.points[i]?(100*state.points[i][axis]).toFixed(2):'';
  }
}
function draw() {
  if(!state.image||$('#view-inspect').hidden)return;
  // A fixed maximum-side backing store keeps handles crisp even on tiny source
  // examples. This changes the preview only; model inputs retain native pixels.
  const scale=1600/Math.max(state.image.naturalWidth,state.image.naturalHeight);canvas.width=Math.max(1,Math.round(state.image.naturalWidth*scale));canvas.height=Math.max(1,Math.round(state.image.naturalHeight*scale));
  context.drawImage(state.image,0,0,canvas.width,canvas.height);
  if(state.mode!=='four_points')return;
  const pixelRatio=canvas.width/(canvas.getBoundingClientRect().width||canvas.width);const points=convexQuad(state.points)||state.points;
  if(points.length){context.beginPath();points.forEach((p,i)=>i?context.lineTo(p[0]*canvas.width,p[1]*canvas.height):context.moveTo(p[0]*canvas.width,p[1]*canvas.height));if(points.length===4)context.closePath();context.fillStyle='#2e624226';context.strokeStyle='#255338';context.lineWidth=2*pixelRatio;if(points.length===4)context.fill();context.stroke();}
  state.points.forEach((p,i)=>{const x=p[0]*canvas.width,y=p[1]*canvas.height;context.beginPath();context.arc(x,y,10*pixelRatio,0,2*Math.PI);context.fillStyle='#315e3e';context.fill();context.lineWidth=2*pixelRatio;context.strokeStyle='#fff';context.stroke();context.fillStyle='#fff';context.font=`600 ${11*pixelRatio}px system-ui`;context.textAlign='center';context.textBaseline='middle';context.fillText(String(i+1),x,y);});
}
async function showImage(src,title,{data=null,exampleId=null,previousOutputId=null}={}) {
  const version=++state.loadVersion;invalidate();message('Loading image…');const image=new Image();
  await new Promise((resolve,reject)=>{image.onload=resolve;image.onerror=()=>reject(Error('This image could not be opened. Try JPG, PNG or WebP.'));image.src=src;});
  if(version!==state.loadVersion)return;
  if(image.naturalWidth*image.naturalHeight>20000000)throw Error('Choose a photo below 20 megapixels.');
  state.image=image;state.data=data;state.exampleId=exampleId;state.previousOutputId=previousOutputId;state.points=[];$('#empty-state').hidden=true;canvas.hidden=false;
  $('#file-name').textContent=title;$('#preview-title').textContent=title;$('#image-size').hidden=false;$('#image-size').textContent=`${image.naturalWidth.toLocaleString()} × ${image.naturalHeight.toLocaleString()} px`;
  draw();sync();message(state.mode==='four_points'?'Select four panel corners on the image.':'Image loaded. Ready to analyse.');
}
async function chooseFile(file) {
  try {
    if(!file)return;if(file.size>8000000)throw Error('Choose an image smaller than 8 MB.');
    const encoded=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=()=>reject(Error('Could not read this image.'));reader.readAsDataURL(file);});
    await showImage(encoded,file.name,{data:encoded.split(',')[1]});
  }catch(error){message(error.message,'error');}
}
$('#image').addEventListener('change',event=>chooseFile(event.target.files[0]));
$('#demo-source').onclick=()=>showImage('/demo/source_panel','Benchmark panel · author reference available',{exampleId:'source_panel'}).catch(error=>message(error.message,'error'));
$('#demo-real').onclick=()=>showImage('/demo/real_dust','Dusty close-up · no reference mask',{exampleId:'real_dust'}).catch(error=>message(error.message,'error'));
$('#demo-reference').onclick=()=>showImage('/demo/real_reference','Published real-panel example · raster reference',{exampleId:'real_reference'}).catch(error=>message(error.message,'error'));
$('#demo-disagreement').onclick=()=>{state.mode='image';$('input[name=mode][value=image]').checked=true;$('#detection-profile').value='balanced';showImage('/demo/real_disagreement','Known disagreement · published real-panel example',{exampleId:'real_disagreement'}).catch(error=>message(error.message,'error'));};
$('#demo-uav').onclick=()=>{state.mode='image';$('input[name=mode][value=image]').checked=true;$('#detection-profile').value='uav';showImage('/demo/real_uav','Real UAV panel · existing author mask',{exampleId:'real_uav'}).catch(error=>message(error.message,'error'));};
const drop=$('#drop-zone');
for(const event of ['dragenter','dragover'])drop.addEventListener(event,e=>{e.preventDefault();drop.classList.add('drag-over');});
for(const event of ['dragleave','drop'])drop.addEventListener(event,e=>{e.preventDefault();drop.classList.remove('drag-over');if(event==='drop')chooseFile(e.dataTransfer.files[0]);});
$$('input[name=mode]').forEach(input=>input.onchange=()=>{state.mode=input.value;invalidate();draw();sync();message(state.mode==='four_points'?'Select four outer corners; you can drag them to adjust.':'Entire image selected.');});
canvas.addEventListener('pointerdown',event=>{
  if(state.mode!=='four_points'||state.busy||!state.image)return;
  const rect=canvas.getBoundingClientRect(),p=imagePoint(event.clientX,event.clientY,rect);
  let nearest=state.points.findIndex(point=>Math.hypot((point[0]-p[0])*rect.width,(point[1]-p[1])*rect.height)<20);
  if(nearest<0&&state.points.length<4){state.points.push(p);nearest=state.points.length-1;}
  state.drag=nearest>=0?nearest:null;canvas.setPointerCapture(event.pointerId);invalidate();draw();sync();
});
canvas.addEventListener('pointermove',event=>{if(state.drag===null)return;state.points[state.drag]=imagePoint(event.clientX,event.clientY,canvas.getBoundingClientRect());invalidate();draw();sync();});
for(const name of ['pointerup','pointercancel'])canvas.addEventListener(name,()=>{state.drag=null;});
$('#undo').onclick=()=>{state.points.pop();invalidate();draw();sync();};$('#reset').onclick=()=>{state.points=[];invalidate();draw();sync();};
$('#image-corners').onclick=()=>{state.points=[[0,0],[1,0],[1,1],[0,1]];invalidate();draw();sync();};
for(let i=0;i<4;i++){
  const row=document.createElement('div');row.className='coordinate-row';row.innerHTML=`<span>Corner ${i+1}</span><label>X <input id="point-${i}-0" type="number" min="0" max="100" step="0.1" aria-label="Corner ${i+1} X percent" disabled></label><label>Y <input id="point-${i}-1" type="number" min="0" max="100" step="0.1" aria-label="Corner ${i+1} Y percent" disabled></label>`;$('#coordinate-inputs').append(row);
  for(let axis=0;axis<2;axis++)$(`#point-${i}-${axis}`).oninput=event=>{const value=Number(event.target.value);if(!state.points[i]||!Number.isFinite(value)||value<0||value>100)return;state.points[i][axis]=value/100;invalidate();draw();sync();};
}
function resultTab(kind) {
  if(!state.result)return;const url='/outputs/'+state.result.outputId+'/';$('#result-image').src=url+kind+'.png';$('#result-image').alt=kind==='mask'?'White pixels are predicted stain':kind==='source-overlay'?'Predicted stains projected onto the original photograph':'Predicted stain overlay or assessed image';
  $$('.result-tab').forEach(button=>{const active=button.dataset.result===kind;button.classList.toggle('active',active);button.setAttribute('aria-selected',String(active));});
  $('#overlay-control').hidden=kind!=='overlay';$('#comparison-base').hidden=kind!=='overlay';if(kind==='overlay'){$('#comparison-base').src=url+'panel.png';$('#reveal').value=100;$('#comparison-base').style.clipPath='inset(0 0 0 100%)';}
}
function renderResult(data) {
  const p=data.prediction;if(p.status==='abstained'){message(p.reason,'error');return;}
  state.result=data;$('#result-card').hidden=false;const reportable=p.coverageReportable!==false&&!p.screeningDisagreement;$('#coverage').textContent=reportable?p.coveragePct.toFixed(2):'Review';$('.coverage-number>span:last-child').hidden=!reportable;$('.coverage-number').classList.toggle('withheld',!reportable);$('#coverage-scope').textContent=p.assessmentMode==='four_points'?'Within the selected panel · perspective corrected':'Across the entire assessed image';
  const review=p.inspectionPolicy.flagForCleaningReview;$('#review-badge').textContent=!reportable?'Percentage withheld':review?'Above review threshold':'Below review threshold';$('#review-badge').classList.toggle('review',!reportable||review);
  $('#presence').textContent=p.visibleStainDetectedAtHalfPercent?'Visible soiling predicted.':'Below the model’s stain-presence rule.';
  if(p.screeningDisagreement)$('#presence').textContent=`No reportable percentage: screening and segmentation disagree. Raw dense estimate: ${p.rawCoveragePct.toFixed(2)}% (unverified). Inspect “Before screening”.`;
  const q=p.stability;$('#quality-card').hidden=false;$('#quality-card').classList.toggle('needs-review',Boolean(q?.reviewRecommended));
  $('#quality-status').textContent=q?(q.reviewRecommended?'Prediction needs inspection':'Orientation consistency checked'):'Stability check not available for this saved result';
  $('#quality-range').textContent=q?`Same assessed region, four orientations: ${q.transformationRangePct[0].toFixed(2)}–${q.transformationRangePct[1].toFixed(2)}% · spread ${q.spreadPP.toFixed(2)} percentage points`:'';
  $('#quality-note').textContent=q?((q.reviewRecommended?q.reasons.join(' '):'The tested orientations gave similar predictions. ')+ ' This is a sensitivity test, not a confidence interval or proof of the true stained area.'):'Analyse again to run the current consistency check.';
  $('#model-description').textContent=profiles[p.profile]||names[p.model]||p.model;
  $('#profile-scope').hidden=!p.trainingScope;$('#profile-scope').textContent=p.trainingScope?'Studied on close UAV panel crops with existing masks. Other cameras, wide scenes and unseen sites may differ.':'';
  $('#reference-result').hidden=!data.reference;if(data.reference)$('#reference-result').textContent=`${(data.reference.scope||'').startsWith("Published")?"Published raster reference":(data.reference.scope||'').startsWith("De-Solar")?"UAV author reference":"Author reference"}: ${data.reference.coveragePct.toFixed(2)}% · ${reportable?"absolute error "+Math.abs(data.reference.coveragePct-p.coveragePct).toFixed(2)+" percentage points":"percentage withheld because models disagree"}`;
  $('#download-overlay').href=`/outputs/${data.outputId}/overlay.png`;$('#download-json').href=`/outputs/${data.outputId}/assessment.json`;
  resultTab('overlay');message('Analysis complete. Inspect the mask and estimated coverage.');
  history.replaceState(null,'','/?result='+encodeURIComponent(data.outputId));
  $('#result-card').scrollIntoView({behavior:'smooth',block:'start'});
}
$('#submit').onclick=async()=>{
  if(!state.image||state.busy)return;const revision=state.revision;state.busy=true;sync();message('Estimating coverage and checking four orientations…','busy');
  try {
    const body={assessmentMode:state.mode,cornersNormalized:state.mode==='four_points'?state.points:null,threshold:Number($('#threshold').value),detectionProfile:$('#detection-profile').value};
    if(state.exampleId)body.exampleId=state.exampleId;else if(state.previousOutputId)body.previousOutputId=state.previousOutputId;else body.image=state.data;
    const {response,data}=await fetchJsonWithDeadline('/api/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)},60000);
    if(!response.ok)throw Error(data.error||'Analysis failed.');
    if(revision!==state.revision){message('The image or area changed. Analyse again to update the result.');return;}
    renderResult(data);
  }catch(error){message(error.message,'error');}finally{state.busy=false;sync();}
};
$('#analyse-preview').onclick=()=>$('#submit').click();
$$('.result-tab').forEach(button=>button.onclick=()=>resultTab(button.dataset.result));
$('#reveal').oninput=event=>{$('#comparison-base').style.clipPath=`inset(0 0 0 ${Number(event.target.value)}%)`;};
$('#print-report').onclick=()=>window.print();
for(const selector of ['#threshold','#detection-profile'])$(selector).addEventListener('change',()=>{invalidate();sync();message('Options changed. Analyse again to update the assessment.');});
$$('.nav').forEach(button=>button.onclick=()=>{$$('.view').forEach(view=>view.hidden=view.id!=='view-'+button.dataset.view);$$('.nav').forEach(b=>b.classList.toggle('active',b===button));draw();window.scrollTo({top:0,behavior:'smooth'});});
function table(headers,rows){return '<div class="table-scroll"><table><thead><tr>'+headers.map(x=>'<th>'+escape(x)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+escape(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';}
async function evidence(){
  try{
    const {data}=await fetchJsonWithDeadline('/api/results',{},10000);if(data.status!=='complete'){$('#metrics').textContent=data.message;setTimeout(evidence,15000);return;}
    const p=data.comparison;$('#metrics').innerHTML=table(['System','Validation Dice','Test Dice','Test IoU','Coverage MAE'],p.results.map(r=>[names[r.model]+(r.model===p.selectedModel?' · selected':''),r.validationDice.toFixed(3),r.test.meanDice.toFixed(3),r.test.meanIoU.toFixed(3),r.test.cropCoverageMAE_PP.toFixed(2)+' pp']));
    if(data.adaptation){$('#transfer').innerHTML='<p>The first external diagnostic exposed clean-image false positives. Clean-negative adaptation was rejected by validation; the original model was retained.</p>'+table(['Earlier public image-label test','N','Balanced accuracy','Clean specificity'],[['Baseline / retained model',100,(100*data.adaptation.results.selectedAdaptation.freshImageTest.balancedAccuracy).toFixed(1)+'%',(100*data.adaptation.results.selectedAdaptation.freshImageTest.specificity).toFixed(1)+'%']]);}
    if(data.improvement||data.photometric)$('#improvement').innerHTML='<p>Additional weak-supervision, resolution and colour/texture candidates were evaluated. '+((data.improvement?.accepted||data.photometric?.accepted)?'A candidate met its validation criteria.':'No candidate met its declared activation criteria; their failures remain in the research record.')+'</p>';
    if(data.screening){const s=data.screening;$('#screening').innerHTML='<h3>Classification-assisted segmentation</h3><p>A MobileNetV4 screening head is trained on public clean/dirty image labels. The complete mask-producing system is selected on validation with a source-mask quality guard. '+(s.accepted?'This profile passed its validation criteria.':'The previous model was retained.')+'</p>'+table(['System','Publisher test N','Balanced accuracy','Clean specificity','Dirty recall','Paired source Dice'],Object.entries(s.results).map(([key,v])=>[key==='baseline'?'Original U-Net':'Selected system',v.publisherImageTest.n,(100*v.publisherImageTest.balancedAccuracy).toFixed(1)+'%',(100*v.publisherImageTest.specificity).toFixed(1)+'%',(100*v.publisherImageTest.recall).toFixed(1)+'%',v.pairedSourcePixelTest.meanDice.toFixed(3)]))+'<p>Parts of the publisher test split were observed in earlier diagnostics. The research report separately lists the previously unused subset. Image labels cannot validate stain-area accuracy.</p>';}
    else{$('#screening').textContent='Additional screening training is in progress. The site continues to use the existing selected model.';setTimeout(evidence,20000);}
    const uav=data.uavCoverage;
    if(uav?.status==='complete'){
      $('#uav-evidence-section').hidden=false;$('#demo-uav').hidden=!uav.available;$('#uav-option').hidden=!uav.available;$('#uav-option').disabled=!uav.available;
      const descriptions={previous_deployed_balanced:'Previous complete Balanced',previous_raw_unet_resnet34:'Previous raw U-Net',previous_raw_segformer_b0:'Previous raw SegFormer'};
      const label=key=>descriptions[key]||((key.startsWith('unet')?'U-Net':'SegFormer')+(key.endsWith('_area')?' + area loss':' · standard loss')+(key===uav.selectedKey?' · selected':''));
      $('#uav-evidence').innerHTML='<p>Existing author masks from the public De-Solar UAV release. The audit preserves 628 publisher test crops in 159 approximate similarity groups and excludes 1,014 related training frames. Remaining data: 1,180 eligible training crops and 323 validation crops. Each assessment crop excludes the source ignore label using author validity geometry.</p>'+table(['Frozen system','Test crops','Group-balanced coverage MAE','Group-balanced Dice'],Object.entries(uav.results).map(([key,r])=>[label(key),r.n,r.categoryMacroCoverageMAE_PP.toFixed(2)+' pp',r.categoryMacroDice.toFixed(3)]))+'<p>Scores weight obstruction categories equally and then similarity groups equally. Choices use validation only. The test covers dirt, droppings, leaves, branches and paper; it does not establish accuracy on arbitrary scenes or unseen sites. Related frames and repeated configurations may remain correlated. <a href="https://github.com/UARK-AICV/SolarFormerPlusPlus" target="_blank" rel="noopener">Dataset and author attribution</a>.</p><p>'+(uav.selection.acceptedForDefault?'The target-specific candidate passed all recorded validation guards.':'The original default is preserved because the global validation guards were not all passed. The target-validated UAV profile is separately labelled as research.')+'</p>';
    }
    const coverage=[];
    if(data.publishedFigureCoverage){const f=data.publishedFigureCoverage;coverage.push('<h3>Seven published real-panel image/mask pairs</h3><p>Existing author reference masks were extracted from Figure 16 of the Translucent paper. These are selected publication examples, not the complete 100-image test set or a random field sample. Cropping and figure resampling make this an approximate raster sanity check. No model is selected using these outcomes.</p>'+table(['Frozen system','N','Approximate Dice','Coverage MAE'],Object.entries(f.results).map(([name,r])=>[names[name]||(name==='deployed_balanced'?'Deployed Balanced':'Deployed Sensitive'),r.n,r.meanDice.toFixed(3),r.coverageMAE_PP.toFixed(2)+' pp']))+'<p><a href="https://doi.org/10.3390/electronics13244859" target="_blank" rel="noopener">Source paper, Figure 16</a>. Try the published real-panel reference above to compare an estimate with its existing raster mask.</p>');}

    if(data.controlledCoverage){const c=data.controlledCoverage;coverage.push('<h3>Rendered stains on real RGB photographs</h3><p>Background-separated training, validation and test composites have exactly counted digitally added support. They are semi-synthetic: the masks do not establish natural stain accuracy.</p>'+table(['System','Controlled test N','Coverage MAE','Source test Dice'],Object.entries(c.results).map(([name,r])=>[name==='baseline'?'Previous Balanced':(c.accepted?'Accepted coverage model':'Retained Balanced'),r.controlledTest.n,r.controlledTest.coverageMAE_PP.toFixed(2)+' pp',r.pairedSourcePixelTest.meanDice.toFixed(3)]))+'<p>'+(c.accepted?'The new component passed the declared source-mask, image-class and controlled-coverage validation guards.':'The new component failed its declared validation guards; it did not replace the deployed model.')+'</p>');}
    if(data.microscopyCoverage){const m=data.microscopyCoverage;coverage.push('<h3>Independent real-glass particle measurements</h3><p>Eight dark-field microscope images of naturally soiled solar glass, with existing published expert area measurements. A separate fixed threshold method is compared with the expert median; this is a different camera scale and does not validate the RGB U-Net.</p>'+table(['Fixed method','Real micrographs','MAE vs expert median','Within observed expert range'],Object.entries(m.summary).map(([name,r])=>[name+(name===m.primaryMethod?' · primary':''),r.n,r.coverageMAE_PP.toFixed(2)+' pp',r.withinOperatorRange+'/'+r.n]))+'<p>Expert measurements disagree. Their observed range is not a confidence interval. Source: <a href="https://data.mendeley.com/datasets/sss2jf7t9g/1" target="_blank" rel="noopener">published RR2 solar-glass study</a>.</p>');}
    coverage.push('<h3>Automatic orientation check</h3><p>Each new assessment compares the same region in four orientations and flags changing area, changing screening or moving stain locations. Stability does not prove accuracy; all four predictions can be wrong.</p>');$('#coverage-validation').innerHTML=coverage.join('');
    $('#sensitive-option').disabled=!data.refinement?.accepted;
    if(data.refinement?.accepted){const a=data.refinement.results.selected.pairedSourcePixelTest,b=data.refinement.results.screenedBaseline.pairedSourcePixelTest;$('#screening').insertAdjacentHTML('beforeend','<h3>Optional high-sensitivity profile</h3>'+table(['Source pixel test','Foreground recall','Dice','Coverage MAE'],[['Balanced',(100*b.pixelRecall).toFixed(1)+'%',b.meanDice.toFixed(3),b.cropCoverageMAE_PP.toFixed(2)+' pp'],['Sensitive',(100*a.pixelRecall).toFixed(1)+'%',a.meanDice.toFixed(3),a.cropCoverageMAE_PP.toFixed(2)+' pp']])+'<p>The sensitive operating point is selected for recall with Dice and coverage-error guards. It may mark extra pixels. Balanced remains the default for coverage estimation. These are paired source-domain metrics, not independent real-area accuracy.</p>');}
  }catch(error){$('#metrics').textContent='Cannot reach the local server. Start it and reload this page.';}
}
async function restore(){const id=new URLSearchParams(location.search).get('result');if(!id||!/^[a-f0-9]{32}$/.test(id))return;try{const {response,data}=await fetchJsonWithDeadline('/outputs/'+id+'/assessment.json');if(response.ok){await showImage('/outputs/'+id+'/input.png','Saved assessment',{previousOutputId:id});if(data.prediction.geometry){state.mode='four_points';state.points=data.prediction.geometry.cornersNormalized;document.querySelector('input[name=mode][value=four_points]').checked=true;draw();sync();}$('#threshold').value=data.prediction.inspectionPolicy.thresholdPct;$('#detection-profile').value=data.prediction.detectionProfile||'balanced';renderResult(data);}}catch(error){message('The saved assessment could not be opened.');}}
sync();evidence();restore();
window.addEventListener('resize',draw);
