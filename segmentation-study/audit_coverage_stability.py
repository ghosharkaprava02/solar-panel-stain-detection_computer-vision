"""Characterize orientation checks without pretending they supply missing truth."""
import json,random,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from predict import ROOT,load_bundle,infer_crop,stability_check

def main():
    run=ROOT/'runs/coverage_stability_v1';run.mkdir(parents=True,exist_ok=True)
    if (run/'results.json').exists():print('Stability audit already frozen.');return
    if not (ROOT/'runs/coverage_extension_v1/results.json').exists():raise RuntimeError('Finish the coverage model selection first.')
    started=time.time();bundle=load_bundle('balanced');source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());publisher=json.loads((ROOT/'data/screening_v1/manifest.json').read_text());rows=[]
    for row in source['records']:
        if row['split']=='test':rows.append({'id':row['id'],'source':row['sourceImage'],'image':str(Path('data/prepared_v2')/row['image']),'scope':'paired_source','referenceCoveragePct':100*row['stainFraction']})
    for label in [0,1]:
        options=sorted([r for r in publisher['records']if r['split']=='test'and r['label']==label],key=lambda r:r['source']);random.Random(12012+label).shuffle(options)
        rows.extend({'id':r['sha256'][:18],'source':r['source'],'image':r['image'],'scope':'publisher_class_only','label':label,'previouslyEvaluated':r['previouslyEvaluated']}for r in options[:16])
    results=[]
    for i,row in enumerate(rows):
        im=np.asarray(ImageOps.exif_transpose(Image.open(ROOT/row['image'])).convert('RGB'));base=infer_crop(im,bundle);quality=stability_check(im,bundle,base);coverage=100*float(base['mask'].mean());record={**row,'coveragePct':coverage,'stability':quality}
        if row['scope']=='paired_source':
            record['absoluteCoverageErrorPP']=abs(coverage-row['referenceCoveragePct']);record['referenceInsideTransformRange']=quality['transformationRangePct'][0]<=row['referenceCoveragePct']<=quality['transformationRangePct'][1]
        else:record['imageClassCorrect']=bool(coverage>=.5)==bool(row['label'])
        results.append(record)
        if i%8==0:print('STABILITY_AUDIT',i,'/',len(rows),flush=True)
    a=[r for r in results if r['scope']=='paired_source'];b=[r for r in results if r['scope']=='publisher_class_only'];groups={}
    for name,items in [('sourcePixelTest',a),('publisherClassDiagnostic',b)]:
        flagged=[r for r in items if r['stability']['reviewRecommended']];stable=[r for r in items if not r['stability']['reviewRecommended']];group={'n':len(items),'flaggedForReview':len(flagged),'stableUnderTestedTransforms':len(stable),'meanSpreadPP':float(np.mean([r['stability']['spreadPP']for r in items]))}
        if name=='sourcePixelTest':group.update({'identityCoverageMAE_PP':float(np.mean([r['absoluteCoverageErrorPP']for r in items])),'referenceInsideTransformRange':sum(r['referenceInsideTransformRange']for r in items),'flaggedCoverageMAE_PP':float(np.mean([r['absoluteCoverageErrorPP']for r in flagged]))if flagged else None,'stableCoverageMAE_PP':float(np.mean([r['absoluteCoverageErrorPP']for r in stable]))if stable else None})
        else:group.update({'imageClassAccuracy':float(np.mean([r['imageClassCorrect']for r in items])),'stableButWrongImageClass':sum(not r['imageClassCorrect']for r in stable)})
        groups[name]=group
    output={'status':'complete','profile':getattr(bundle[0],'study_profile',None),'groups':groups,'perImage':results,'elapsedSeconds':time.time()-started,'scope':'Paired 21-source test plus seeded 16-clean/16-dirty diagnostic from previously evaluated publisher test. Not new independent natural-stain area truth. The diagnostic threshold was fixed before this audit.','interpretation':'Transformation range is not a confidence interval. Containment is descriptive and not nominal statistical coverage; stability can coexist with wrong predictions.'}
    (run/'results.json').write_text(json.dumps(output,indent=2),encoding='utf-8');print('STABILITY_AUDIT_COMPLETE',json.dumps(groups),flush=True)
if __name__=='__main__':main()
