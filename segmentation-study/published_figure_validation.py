"""Extract existing real-photo/reference pairs from a CC BY published figure.

This is a seven-example author-selected raster diagnostic, not the paper's full
100-image external benchmark. The existing ground truth is never redrawn and
no model/threshold is selected using these outcomes.
"""
import json,hashlib
from pathlib import Path
import numpy as np,torch
from PIL import Image
from acquire_adaptation import signature,close
from models import build
from dust_training import normalize
from predict import load_bundle,infer_crop
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/figure_reference_v1';RUN=ROOT/'runs/published_figure_v1'

def runs(vector):
    endpoints=np.flatnonzero(np.diff(np.r_[False,vector,False].astype(int)));return[(int(a),int(b))for a,b in zip(endpoints[::2],endpoints[1::2])]

def prepare():
    path=DATA/'manifest.json'
    if path.exists():return json.loads(path.read_text())
    raw=DATA/'published-figure16.png';metadata=json.loads((DATA/'source.json').read_text());assert hashlib.sha256(raw.read_bytes()).hexdigest()==metadata['sha256'];a=np.asarray(Image.open(raw).convert('RGB'))
    bands=[(y0,y1)for y0,y1 in runs(np.any(a<245,axis=2).mean(1)>.05)if y1-y0>200]
    if len(bands)!=6:raise RuntimeError('Published layout changed; do not guess image/mask pairing.')
    top,bottom=bands[0];active=~np.all(a[top+3:bottom-3]>=250,axis=2).all(0);columns=[(x0,x1)for x0,x1 in runs(active)if x1-x0>150]
    if len(columns)!=7:raise RuntimeError('Expected exactly seven photo columns.')
    source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());publisher=json.loads((ROOT/'data/screening_v1/manifest.json').read_text());prior=[]
    for r in source['records']:
        if r['kind']=='source_camera_candidate':prior.append(('author/'+r['id'],signature((ROOT/'data/prepared_v2'/r['image']).read_bytes())))
    for i,r in enumerate(publisher['records']):
        prior.append((r['source'],signature((ROOT/r['image']).read_bytes())))
        if i%400==0:print('FIGURE_OVERLAP_AUDIT',i,'/',len(publisher['records']),flush=True)
    records=[]
    for i,(x0,x1)in enumerate(columns):
        key=f'figure16-{i+1:02d}';image=a[bands[0][0]:bands[0][1],x0:x1];raster=np.asarray(Image.fromarray(a[bands[1][0]:bands[1][1],x0:x1]).convert('L'));mask=(raster>=128).astype('uint8')*255;aligned=Image.fromarray(mask).resize((image.shape[1],image.shape[0]),Image.Resampling.NEAREST)
        Image.fromarray(image).save(DATA/(key+'.png'));aligned.save(DATA/(key+'-mask.png'));Image.fromarray(raster).save(DATA/(key+'-reference-raster.png'))
        sig=signature((DATA/(key+'.png')).read_bytes());matches=[name for name,old in prior if close(sig,old)];sensitivity=[100*float((raster[t:raster.shape[0]-t or None,t:raster.shape[1]-t or None]>=cutoff).mean())for t in [0,1,2]for cutoff in [64,128,192]]
        records.append({'id':key,'image':key+'.png','mask':key+'-mask.png','nativeSize':[image.shape[1],image.shape[0]],'referenceRasterSize':[raster.shape[1],raster.shape[0]],'photoBox':[x0,bands[0][0],x1,bands[0][1]],'referenceBox':[x0,bands[1][0],x1,bands[1][1]],'referenceCoveragePct':100*float((np.asarray(aligned)>0).mean()),'nativeRasterCoveragePct':100*float((raster>=128).mean()),'referenceRasterSensitivityPct':[min(sensitivity),max(sensitivity)],'minimumPhashHamming':min(int(np.count_nonzero(sig[1]!=old[1]))for _,old in prior),'detectedPriorMatches':matches,'included':not bool(matches)})
    d={'source':metadata,'protocol':json.loads((ROOT/'coverage-validation-protocol.json').read_text())['publishedFigureSanityCheck'],'bands':bands,'columns':columns,'records':records,'overlapCompared':len(prior),'scope':'Author-selected published real-panel figure pairs; not full raw-camera data or a representative external test set.'};d['fingerprint']=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest();path.write_text(json.dumps(d,indent=2),encoding='utf-8');return d

def score_rows(rows,predictions,name):
    records=[];directory=RUN/name;directory.mkdir(exist_ok=True)
    for row,p in zip(rows,predictions):
        truth=np.asarray(Image.open(DATA/row['mask']))>0;a=int((p&truth).sum());b=int((p&~truth).sum());c=int((~p&truth).sum());coverage=100*float(p.mean());error=coverage-row['referenceCoveragePct']
        im=np.asarray(Image.open(DATA/row['image']).convert('RGB')).copy();im[p]=(.5*im[p]+.5*np.array([245,85,55])).astype('uint8');Image.fromarray(im).save(directory/(row['id']+'-overlay.png'));Image.fromarray(p.astype('uint8')*255).save(directory/(row['id']+'-mask.png'))
        records.append({'id':row['id'],'coveragePct':coverage,'referenceCoveragePct':row['referenceCoveragePct'],'absoluteErrorPP':abs(error),'signedErrorPP':error,'dice':2*a/(2*a+b+c)if 2*a+b+c else 1.,'iou':a/(a+b+c)if a+b+c else 1.})
    return {'n':len(rows),'meanDice':float(np.mean([r['dice']for r in records])),'meanIoU':float(np.mean([r['iou']for r in records])),'coverageMAE_PP':float(np.mean([r['absoluteErrorPP']for r in records])),'signedBiasPP':float(np.mean([r['signedErrorPP']for r in records])),'perImage':records}

def main():
    RUN.mkdir(parents=True,exist_ok=True)
    if (RUN/'results.json').exists():print('Published-figure diagnostic already frozen; no retuning.');return
    manifest=prepare();rows=[r for r in manifest['records']if r['included']]
    if not rows:raise RuntimeError('No nonoverlapping published pairs remain.')
    selection=json.loads((ROOT/'runs/pilot_v2/selection.json').read_text());torch.set_num_threads(4);torch.set_num_interop_threads(2);results={};fingerprints={}
    for candidate in selection['candidates']:
        name=candidate['model'];model=build(name,False);path=ROOT/'runs/pilot_v2'/name/'best.pt';model.load_state_dict(torch.load(path,weights_only=True));model.eval();predictions=[]
        with torch.inference_mode():
            for row in rows:
                image=Image.open(DATA/row['image']).convert('RGB');tensor=normalize(np.asarray(image.resize((128,128),Image.Resampling.BILINEAR)));p=model(torch.from_numpy(tensor)[None]).sigmoid()[0,0].numpy();p=np.asarray(Image.fromarray(p).resize(image.size,Image.Resampling.BILINEAR));predictions.append(p>=candidate['threshold'])
        results[name]=score_rows(rows,predictions,name);fingerprints[name]={'threshold':candidate['threshold'],'checkpointSha256':hashlib.sha256(path.read_bytes()).hexdigest()};print('FIGURE_SYSTEM',name,results[name]['coverageMAE_PP'],flush=True);del model
    for profile in ['balanced','sensitive']:
        bundle=load_bundle(profile);predictions=[infer_crop(np.asarray(Image.open(DATA/r['image']).convert('RGB')),bundle)['mask']for r in rows];name='deployed_'+profile;results[name]=score_rows(rows,predictions,name);fingerprints[name]={'profile':getattr(bundle[0],'study_profile',None),'threshold':bundle[2],'checkpointSha256':bundle[3]};print('FIGURE_SYSTEM',name,results[name]['coverageMAE_PP'],flush=True);del bundle
    result={'status':'complete','manifestFingerprint':manifest['fingerprint'],'protocol':manifest['protocol'],'included':len(rows),'excludedDuplicateIds':[r['id']for r in manifest['records']if not r['included']],'results':results,'frozenSystems':fingerprints,'modelSelection':'No model or setting is selected from this diagnostic. Existing validation selection remains unchanged.','limits':'Seven author-selected figure examples are a small, potentially correlated and publication-selected real-panel diagnostic. Cropping, figure reproduction and reference resampling limit pixel precision. No general field accuracy, full 100-image score or calibrated physical area is inferred.'};(RUN/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('PUBLISHED_FIGURE_DIAGNOSTIC_COMPLETE',len(rows),flush=True)
if __name__=='__main__':main()
