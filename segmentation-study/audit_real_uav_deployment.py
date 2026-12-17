"""Post-selection software parity/availability audit, never test-based tuning."""
import hashlib,json,math
from pathlib import Path
import numpy as np
from PIL import Image
from predict import load_bundle,infer_crop,stability_check
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/desolar_v1'

def main():
    run=ROOT/'runs/desolar_v1';result=json.loads((run/'results.json').read_text());manifest=json.loads((DATA/'manifest.json').read_text());selected=result['selectedKey']
    if selected is None:raise ValueError('No validation-eligible UAV profile exists.')
    rows=[r for r in manifest['records']if r['included']and r['split']=='test'];frozen={r['id']:r for r in result['results'][selected]['perImage']};uav=load_bundle('uav');old=load_bundle();values=[];failures=[]
    for index,row in enumerate(rows):
        rgb=np.array(Image.open(DATA/row['image']).convert('RGB'));native=infer_crop(rgb,uav);mask=native['mask'];count=int(mask.sum());expected=frozen[row['id']]['predictedStainedPixels'];delta=count-expected;tolerance=max(2,math.floor(mask.size*.00001));base=infer_crop(rgb,old);withheld=bool(base['screening']and base['screening']['maskSuppressed']and base['rawMask'].mean()>=.005)
        record={'id':row['id'],'category':row['category'],'group':row['group'],'nativePredictedPixels':count,'frozenBatchedPredictedPixels':expected,'deltaPixels':delta,'deltaPP':100*delta/mask.size,'tolerancePixels':tolerance,'previousPercentageWithheld':withheld,'referenceStainPixels':frozen[row['id']]['referenceStainedPixels'],'assessedPixels':mask.size}
        values.append(record)
        if abs(delta)>tolerance:failures.append(row['id'])
        if(index+1)%100==0:print('Native deployment audit',index+1,'/',len(rows),flush=True)
    diagnostics=[]
    for category in ['Dirt','Droppings','Branch','Leaves','Paper']:
        rr=sorted([r for r in rows if r['category']==category],key=lambda r:r['stainFraction']);row=rr[len(rr)//2];rgb=np.array(Image.open(DATA/row['image']).convert('RGB'));q=stability_check(rgb,uav);diagnostics.append({'id':row['id'],'category':category,'scope':'Same already evaluated test demonstration; no thresholds retuned.','stability':q})
    audit={'status':'passed'if not failures else'failed','scope':'Deployment code versus frozen batched evaluation at the same native crop size. Verification only, no new model selection.','modelSha256':uav[3],'selectedKey':selected,'n':len(rows),'maximumAbsolutePixelDifference':max(abs(r['deltaPixels'])for r in values),'maximumAbsolutePercentagePointDifference':max(abs(r['deltaPP'])for r in values),'numericalTolerance':'At most0.001 pp or two native pixels, whichever larger; integer pixel counts and every actual difference retained.','failures':failures,'previousBaselineWithheldCases':sum(r['previousPercentageWithheld']for r in values),'baselineInterpretation':'Earlier Balanced comparison uses its forced-rule mask count for full-cohort scoring. The current UI would withhold disputed suppressed percentages; availability is a separate outcome.','orientationDemonstrations':diagnostics,'perImage':values}
    (run/'deployment-verification.json').write_text(json.dumps(audit,indent=2));print('UAV_DEPLOYMENT_AUDIT',audit['status'],'maximum delta pp',audit['maximumAbsolutePercentagePointDifference'],'old withheld',audit['previousBaselineWithheldCases'],flush=True)
    if failures:raise RuntimeError('Investigate deployment/evaluation discrepancy without retuning on test.')
if __name__=='__main__':main()
