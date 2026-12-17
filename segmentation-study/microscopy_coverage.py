"""Independent real-glass measurement comparison, explicitly a different modality.

Fixed unsupervised threshold methods are compared with existing expert area
measurements. Reference medians/ranges are not exact stain masks or true CIs.
"""
import json,csv,hashlib
from pathlib import Path
import numpy as np,cv2
from PIL import Image
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/microscopy_rr2';RUN=ROOT/'runs/microscopy_rr2'
LOCATIONS=['Alice Springs, Australia','Doha, Qatar','Riverside, USA','Adrar, Algeria','Atacama Desert, Chile','Amman, Jordan','Calhau, Cape Verde','Ben Guerir, Morocco']

def isodata(gray):
    hist=np.bincount(gray.ravel(),minlength=256).astype('float64');levels=np.arange(256);threshold=float(np.dot(hist,levels)/hist.sum())
    for _ in range(100):
        low=levels<=threshold;high=~low
        if not hist[low].sum()or not hist[high].sum():break
        updated=.5*(np.dot(hist[low],levels[low])/hist[low].sum()+np.dot(hist[high],levels[high])/hist[high].sum())
        if abs(updated-threshold)<.01:threshold=updated;break
        threshold=updated
    return threshold

def segment(gray,method='Otsu'):
    gray=np.asarray(gray,dtype='uint8')
    if method=='IsoData':threshold=isodata(gray)
    elif method in ['Otsu','Triangle']:threshold=cv2.threshold(gray,0,255,cv2.THRESH_BINARY+(cv2.THRESH_OTSU if method=='Otsu'else cv2.THRESH_TRIANGLE))[0]
    else:raise ValueError('Unsupported fixed microscopy method.')
    return gray>threshold,float(threshold)

def main():
    RUN.mkdir(parents=True,exist_ok=True);manifest=json.loads((DATA/'manifest.json').read_text());lookup={r['name']:r for r in manifest['records']};rows=[]
    for i in range(1,9):
        key=f'{i:02d}';raw=Image.open(DATA/lookup[key+'.bmp']['local']).convert('L');gray=np.asarray(raw);expert=[]
        # Preserve source CSV bytes. f is a fraction, not a percentage or power loss.
        with (DATA/lookup[key+'_M.csv']['local']).open(encoding='utf-8-sig',newline='')as handle:
            for row in csv.DictReader(handle):
                if not row.get('f'):continue
                value=float(row['f'])
                if not np.isfinite(value)or not 0<=value<=1:raise ValueError('Invalid published fractional area.')
                expert.append({'operator':row[''],'fractionalArea':value})
        values=np.array([r['fractionalArea']for r in expert])*100;reference=float(np.median(values));record={'id':key,'location':LOCATIONS[i-1],'nativeSize':list(raw.size),'expertMeasurements':expert,'operatorCount':len(values),'referenceMedianPct':reference,'referenceMinPct':float(values.min()),'referenceMaxPct':float(values.max()),'referenceIQR_PP':float(np.percentile(values,75)-np.percentile(values,25)),'methods':{}}
        for method in ['Otsu','Triangle','IsoData']:
            mask,threshold=segment(gray,method);coverage=100*float(mask.mean());record['methods'][method]={'threshold':threshold,'coveragePct':coverage,'absoluteErrorPP':abs(coverage-reference),'signedErrorPP':coverage-reference,'withinObservedOperatorRange':bool(values.min()<=coverage<=values.max())}
            Image.fromarray(mask.astype('uint8')*255).save(RUN/(key+'-'+method+'-mask.png'))
        rows.append(record)
    summary={method:{'n':8,'coverageMAE_PP':float(np.mean([r['methods'][method]['absoluteErrorPP']for r in rows])),'signedBiasPP':float(np.mean([r['methods'][method]['signedErrorPP']for r in rows])),'withinOperatorRange':sum(r['methods'][method]['withinObservedOperatorRange']for r in rows)}for method in ['Otsu','Triangle','IsoData']}
    result={'status':'complete','protocol':json.loads((ROOT/'coverage-validation-protocol.json').read_text())['microscopy'],'dataFingerprint':manifest['fingerprint'],'summary':summary,'perImage':rows,'primaryMethod':'Otsu','limits':'Eight dark-field micrographs from real naturally soiled solar glass. Measures agreement with uncertain published expert area values. Does not validate RGB/drone U-Net masks or natural full-panel percentages. Operator range is observed disagreement, not a statistical confidence interval.'}
    (RUN/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('REAL_GLASS_MEASUREMENT_COMPARISON',json.dumps(summary),flush=True)
if __name__=='__main__':main()
