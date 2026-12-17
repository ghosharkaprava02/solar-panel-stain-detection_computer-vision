"""Integrate the completed optional UAV study into the existing local interface."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
html=ROOT/'web/index.html';s=html.read_text(encoding='utf-8')
if 'id="demo-uav"'not in s:
    marker='id="demo-disagreement"';pos=s.index(marker);end=s.index('</button>',pos)+len('</button>');s=s[:end]+'<button id="demo-uav" class="text-button" hidden>Try real UAV panel</button>'+s[end:]
    s=s.replace('<option id="sensitive-option"','<option id="uav-option" value="uav" disabled hidden>Real UAV panel coverage (research)</option><option id="sensitive-option"',1)
    s=s.replace('<p class="caption">The sensitive profile may mark extra pixels. Model thresholds were selected on validation data.</p>','<p class="caption">Real UAV coverage is studied on panel crops with existing masks. Use a close panel view or select its corners. The sensitive profile may mark extra pixels.</p>',1)
    s=s.replace('<p id="reference-result"','<p id="profile-scope" class="caption" hidden></p><p id="reference-result"',1)
    s=s.replace('<section class="card evidence-section"><h2>Four-model segmentation benchmark</h2>','<section id="uav-evidence-section" class="card evidence-section" hidden><h2>Real UAV coverage benchmark</h2><div id="uav-evidence"></div></section><section class="card evidence-section"><h2>Four-model segmentation benchmark</h2>',1)
    s=s.replace('Broad real-image stain-area accuracy remains unverified. Seven published real-panel image/mask pairs provide a limited raster sanity check; public clean/dirty image labels alone cannot validate stain percentage.','Accuracy on arbitrary full scenes and unseen installations remains unverified. The real UAV benchmark uses supplied author-mask panel crops and approximate similarity groups. Seven older publication examples are a separate limited raster diagnostic; image-level clean/dirty labels alone cannot validate area.',1)
    html.write_text(s,encoding='utf-8')
js=ROOT/'web/app.js';s=js.read_text(encoding='utf-8')
if "uav_area_study:'"not in s:s=s.replace('const profiles = {',"const profiles = {uav_area_study:'Real UAV panel coverage · validation-selected',",1)
if "$('#demo-uav').onclick"not in s:
    marker="const drop=$('#drop-zone');"
    s=s.replace(marker,"$('#demo-uav').onclick=()=>{state.mode='image';$('input[name=mode][value=image]').checked=true;$('#detection-profile').value='uav';showImage('/demo/real_uav','Real UAV panel · existing author mask',{exampleId:'real_uav'}).catch(error=>message(error.message,'error'));};\n"+marker,1)
if "$('#profile-scope').hidden"not in s:
    marker="  $('#model-description').textContent=profiles[p.profile]||names[p.model]||p.model;"
    s=s.replace(marker,marker+"\n  $('#profile-scope').hidden=!p.trainingScope;$('#profile-scope').textContent=p.trainingScope?'Studied on close UAV panel crops with existing masks. Other cameras, wide scenes and unseen sites may differ.':'';",1)
s=s.replace('(data.reference.scope||\'\').startsWith("Published")?"Published raster reference":"Author reference"','(data.reference.scope||\'\').startsWith("Published")?"Published raster reference":(data.reference.scope||\'\').startsWith("De-Solar")?"UAV author reference":"Author reference"',1)
if "const uav=data.uavCoverage"not in s:
    marker="    const coverage=[];"
    block='''    const uav=data.uavCoverage;
    if(uav?.status==='complete'){
      $('#uav-evidence-section').hidden=false;$('#demo-uav').hidden=!uav.available;$('#uav-option').hidden=!uav.available;$('#uav-option').disabled=!uav.available;
      const descriptions={previous_deployed_balanced:'Previous complete Balanced',previous_raw_unet_resnet34:'Previous raw U-Net',previous_raw_segformer_b0:'Previous raw SegFormer'};
      const label=key=>descriptions[key]||((key.startsWith('unet')?'U-Net':'SegFormer')+(key.endsWith('_area')?' + area loss':' · standard loss')+(key===uav.selectedKey?' · selected':''));
      $('#uav-evidence').innerHTML='<p>Existing author masks from the public De-Solar UAV release. The audit preserves 628 publisher test crops in 159 approximate similarity groups and excludes 1,014 related training frames. Remaining data: 1,180 eligible training crops and 323 validation crops. Each assessment crop excludes the source ignore label using author validity geometry.</p>'+table(['Frozen system','Test crops','Group-balanced coverage MAE','Group-balanced Dice'],Object.entries(uav.results).map(([key,r])=>[label(key),r.n,r.categoryMacroCoverageMAE_PP.toFixed(2)+' pp',r.categoryMacroDice.toFixed(3)]))+'<p>Scores weight obstruction categories equally and then similarity groups equally. Choices use validation only. The test covers dirt, droppings, leaves, branches and paper; it does not establish accuracy on arbitrary scenes or unseen sites. Related frames and repeated configurations may remain correlated. <a href="https://github.com/UARK-AICV/SolarFormerPlusPlus" target="_blank" rel="noopener">Dataset and author attribution</a>.</p><p>'+(uav.selection.acceptedForDefault?'The target-specific candidate passed all recorded validation guards.':'The original default is preserved because the global validation guards were not all passed. The target-validated UAV profile is separately labelled as research.')+'</p>';
    }
'''
    s=s.replace(marker,block+marker,1)
js.write_text(s,encoding='utf-8');print('Optional real UAV interface integrated; unavailable until completed eligible results exist.')
