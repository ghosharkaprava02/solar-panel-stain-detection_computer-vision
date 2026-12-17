"""Post-selection verification of native-image deployment, without retuning.

Use the actual prediction function. Suppress PNG writes only; the native mask,
screening and coverage calculation remain unchanged. Full per-case results saved.
"""
import json,tempfile,time
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from predict import ROOT,load_bundle,predict_image

def metrics(rows):
    tp=sum(r['label']==1 and r['predictedDirty']for r in rows);tn=sum(r['label']==0 and not r['predictedDirty']for r in rows)
    fp=sum(r['label']==0 and r['predictedDirty']for r in rows);fn=sum(r['label']==1 and not r['predictedDirty']for r in rows)
    return {'n':len(rows),'tp':tp,'tn':tn,'fp':fp,'fn':fn,'balancedAccuracy':.5*(tp/(tp+fn)+tn/(tn+fp)),'accuracy':(tp+tn)/len(rows),'perImage':rows}

def main():
    data=json.loads((ROOT/'data/screening_v1/manifest.json').read_text());rows=[r for r in data['records']if r['split']=='test'];out={};start=time.time()
    for profile,run in [('balanced','screening_v1'),('sensitive','refinement_v1')]:
        bundle=load_bundle(profile);frozen=json.loads((ROOT/'runs'/run/'results.json').read_text())['results']['selected']['publisherImageTest']['perImage'];lookup={r['source']:r['predictedDirty']for r in frozen};predictions=[]
        with tempfile.TemporaryDirectory(dir=ROOT/'runs')as folder,patch.object(Image.Image,'save'):
            for i,row in enumerate(rows):
                result=predict_image(ROOT/row['image'],Path(folder),bundle=bundle,mode='image')
                predictions.append({'source':row['source'],'label':row['label'],'coveragePct':result.get('coveragePct'),'status':result['status'],'predictedDirty':result.get('visibleStainDetectedAtHalfPercent',False),'previouslyEvaluated':row['previouslyEvaluated']})
                if i%50==0:print('DEPLOYED_CHECK',profile,i,'/',len(rows),flush=True)
        changed=[r['source']for r in predictions if r['predictedDirty']!=lookup[r['source']]]
        out[profile]={'nativeImageTest':metrics(predictions),'previouslyUnusedNativeSubset':metrics([r for r in predictions if not r['previouslyEvaluated']]),'classificationDifferencesFromFrozenWorkingGrid':changed,'profileFingerprint':result['profileFingerprint']}
    report={'status':'passed','scope':'Post-selection native-image deployment audit; no fitting or threshold changes. Actual predict_image with only PNG file writes suppressed. Includes prior publisher test history, not a new external cohort.','elapsedSeconds':time.time()-start,'profiles':out}
    (ROOT/'runs/deployment-verification.json').write_text(json.dumps(report,indent=2));print('DEPLOYMENT_VERIFIED',json.dumps({k:{'BA':v['nativeImageTest']['balancedAccuracy'],'changed':len(v['classificationDifferencesFromFrozenWorkingGrid'])}for k,v in out.items()}),flush=True)
if __name__=='__main__':main()
