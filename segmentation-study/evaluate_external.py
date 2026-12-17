import os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ['TORCH_HOME']=str(ROOT/'.cache/torch');os.environ['HF_HOME']=str(ROOT/'.cache/huggingface')
import json,time,hashlib
import numpy as np
from PIL import Image
import torch
from models import build
def main():
    torch.set_num_threads(4)
    run=ROOT/'runs/pilot_v2';selection=json.loads((run/'selection.json').read_text())
    cohort=json.loads((ROOT/'data/external_pvsdl/manifest.json').read_text())
    training=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text())
    training_hashes={r['imageSha256'] for r in training['records'] if r['split']=='train'}
    seen={};conflicts=set()
    for row in cohort['records']:
        if row['sha256'] in seen and seen[row['sha256']]['label']!=row['label']:conflicts.add(row['sha256'])
        seen[row['sha256']]=row
    rows=[r for sha,r in sorted(seen.items()) if sha not in conflicts and sha not in training_hashes]
    results=[]
    for candidate in selection['candidates']:
        name=candidate['model'];model=build(name,False);model.load_state_dict(torch.load(run/name/'best.pt',weights_only=True));model.eval();items=[]
        with torch.inference_mode():
            for row in rows:
                path=ROOT/'data/external_pvsdl'/row['file']
                image=Image.open(path).convert('RGB').resize((128,128),Image.Resampling.BILINEAR)
                rgb=np.asarray(image).astype('float32')/255;rgb=(rgb-np.array([.485,.456,.406],dtype='float32'))/np.array([.229,.224,.225],dtype='float32')
                probability=model(torch.from_numpy(rgb.transpose(2,0,1).copy())[None]).sigmoid()[0,0].numpy()
                coverage=float((probability>=candidate['threshold']).mean())
                items.append({**row,'predictedFrameFraction':coverage,'predictedDirty':coverage>=.005})
        tp=sum(r['label']==1 and r['predictedDirty'] for r in items);tn=sum(r['label']==0 and not r['predictedDirty'] for r in items)
        fp=sum(r['label']==0 and r['predictedDirty'] for r in items);fn=sum(r['label']==1 and not r['predictedDirty'] for r in items)
        precision=tp/(tp+fp) if tp+fp else 0.;recall=tp/(tp+fn) if tp+fn else 0.;specificity=tn/(tn+fp) if tn+fp else None
        pos=[r['predictedFrameFraction'] for r in items if r['label']==1];neg=[r['predictedFrameFraction'] for r in items if r['label']==0]
        auc=float(np.mean([float(a>b)+.5*float(a==b) for a in pos for b in neg])) if pos and neg else None
        results.append({'model':name,'tp':tp,'tn':tn,'fp':fp,'fn':fn,'accuracy':(tp+tn)/len(items),'precision':precision,'recall':recall,'specificity':specificity,
            'balancedAccuracy':(recall+specificity)/2 if specificity is not None else None,'f1':2*precision*recall/(precision+recall) if precision+recall else 0.,'ROC_AUC':auc,'perImage':items})
        del model
    info={'scope':'External image-level stress test using publisher filename labels. Full frames may contain roofs/backgrounds and differ from training panel crops. These are not mask-accuracy or physical-area metrics.',
        'source':cohort['source'],'revision':cohort['revision'],'policy':'Dirty if >=0.5% frame pixels exceed the model-specific pixel threshold selected on pixel validation. This image-level policy is fixed, not tuned on external images.',
        'modelSelection':'Locked to source-photo pixel validation, not external scores.','selectedModel':selection['selectedModel'],
        'overlapAudit':{'downloaded':len(cohort['records']),'uniqueIncluded':len(rows),'conflictingExactHashes':len(conflicts),'trainingExactMatches':len(set(seen)&training_hashes),'nearDuplicateOrSiteIndependence':'Not established'},'results':results}
    (run/'external-classification.json').write_text(json.dumps(info,indent=2));print(json.dumps({**info,'results':[{k:v for k,v in r.items() if k!='perImage'} for r in results]},indent=2))
if __name__=='__main__':main()
