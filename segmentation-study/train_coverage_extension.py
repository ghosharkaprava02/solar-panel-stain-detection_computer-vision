"""Train on existing masks/rendered support; select before controlled test scoring."""
import os
os.environ['OMP_NUM_THREADS']='4';os.environ['MKL_NUM_THREADS']='4'
import json,time,hashlib,joblib
from pathlib import Path
import numpy as np,torch
from PIL import Image,ImageOps
from sklearn.ensemble import HistGradientBoostingClassifier
from colour_model import features,probability,working_rgb,FEATURE_NAMES
from dust_training import normalize
from models import build
ROOT=Path(__file__).resolve().parent;RUN=ROOT/'runs/coverage_extension_v1';CONTROL=ROOT/'data/controlled_coverage_v1';SOURCE=ROOT/'data/prepared_v2'
def rgb(path):return np.asarray(ImageOps.exif_transpose(Image.open(path)).convert('RGB')).copy()
def resize(prob,size):return np.asarray(Image.fromarray(prob.astype('float32')).resize(size,Image.Resampling.BILINEAR))

def pixel_metrics(cached,rows,folder,weight,threshold):
    values=[];tp=fp=fn=0
    for (deep,opt,allowed),r in zip(cached,rows):
        truth=np.asarray(Image.open(folder/r['mask']).convert('L'))>=128;p=resize((1-weight)*deep+weight*opt,(truth.shape[1],truth.shape[0]))>=threshold
        if not allowed:p[:]=False
        a=int((p&truth).sum());b=int((p&~truth).sum());c=int((~p&truth).sum());tp+=a;fp+=b;fn+=c;coverage=100*float(p.mean());reference=100*float(truth.mean())
        values.append({'id':r['id'],'style':r.get('style','source'),'coveragePct':coverage,'referencePct':reference,'absoluteErrorPP':abs(coverage-reference),'signedErrorPP':coverage-reference,'dice':2*a/(2*a+b+c)if 2*a+b+c else 1.,'iou':a/(a+b+c)if a+b+c else 1.})
    styles={s:{'n':sum(r['style']==s for r in values),'coverageMAE_PP':float(np.mean([r['absoluteErrorPP']for r in values if r['style']==s]))}for s in sorted(set(r['style']for r in values))}
    return {'n':len(rows),'meanDice':float(np.mean([r['dice']for r in values])),'meanIoU':float(np.mean([r['iou']for r in values])),'coverageMAE_PP':float(np.mean([r['absoluteErrorPP']for r in values])),'signedBiasPP':float(np.mean([r['signedErrorPP']for r in values])),'pixelPrecision':tp/(tp+fp)if tp+fp else 0.,'pixelRecall':tp/(tp+fn)if tp+fn else 0.,'byStyle':styles,'perImage':values}

def class_metrics(cached,rows,weight,threshold):
    preds=[bool(allowed and ((1-weight)*deep+weight*opt>=threshold).mean()>=.005)for deep,opt,allowed in cached];tp=sum(p and r['label']==1 for p,r in zip(preds,rows));tn=sum(not p and r['label']==0 for p,r in zip(preds,rows));fp=sum(p and r['label']==0 for p,r in zip(preds,rows));fn=sum(not p and r['label']==1 for p,r in zip(preds,rows))
    return {'n':len(rows),'tp':tp,'tn':tn,'fp':fp,'fn':fn,'balancedAccuracy':.5*(tp/(tp+fn)+tn/(tn+fp)),'specificity':tn/(tn+fp),'recall':tp/(tp+fn)}

def main():
    RUN.mkdir(parents=True,exist_ok=True)
    if (RUN/'results.json').exists():print('Coverage extension complete; do not retune on test.');return
    started=time.time();torch.set_num_threads(4);torch.set_num_interop_threads(2);rng=np.random.default_rng(12011)
    config=json.loads((ROOT/'coverage-validation-protocol.json').read_text())['controlledPhotographs'];source=json.loads((SOURCE/'manifest.json').read_text());controlled=json.loads((CONTROL/'manifest.json').read_text());publisher=json.loads((ROOT/'data/screening_v1/manifest.json').read_text());gate=joblib.load(ROOT/'runs/screening_v1/classifier.joblib')
    # Same immutable row ordering as the original frozen feature cache.
    embedding_rows=publisher['records'][:]
    for r in source['records']:
        if r['kind']=='source_camera_candidate':embedding_rows.append({'source':'author/'+r['id'],'split':'source_'+r['split'],'label':1,'image':str(Path('data/prepared_v2')/r['image']),'sha256':r['imageSha256'],'id':r['id']})
    saved=np.load(ROOT/'runs/screening_v1/embeddings.npz');assert str(saved['fingerprint'])==hashlib.sha256(json.dumps(embedding_rows,sort_keys=True).encode()).hexdigest();scores=gate.predict_proba(saved['features'])[:,1];lookup={r['source']:float(s)for r,s in zip(embedding_rows,scores)}
    xparts=[];yparts=[];wparts=[]
    def sample(im,truth,weight,count=128):
        f=features(im);flat=truth.reshape(-1)>0;ids=[]
        for value in [False,True]:
            options=np.flatnonzero(flat==value)
            if len(options):ids.extend(rng.choice(options,min(count,len(options)),replace=False))
        ids=np.asarray(ids,dtype='int64');xparts.append(f[ids]);yparts.append(flat[ids].astype('uint8'));wparts.append(np.full(len(ids),weight,dtype='float32'))
    for r in source['records']:
        if r['split']=='train':sample(rgb(SOURCE/r['image']),np.asarray(Image.open(SOURCE/r['mask']))>0,1.)
    for r in controlled['records']:
        if r['split']=='train':sample(rgb(CONTROL/r['image']),np.asarray(Image.open(CONTROL/r['mask']))>0,.5 if r['style']!='clean'else .25,256)
    x=np.concatenate(xparts);y=np.concatenate(yparts);weights=np.concatenate(wparts)
    for value in [0,1]:weights[y==value]*=len(y)/2/weights[y==value].sum()
    model=HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,min_samples_leaf=64,learning_rate=.08,l2_regularization=2.,max_bins=128,early_stopping=False,random_state=12011)
    print('Fitting controlled pixel component',x.shape,flush=True);model.fit(x,y,sample_weight=weights);joblib.dump(model,RUN/'classifier.joblib');(RUN/'training.json').write_text(json.dumps({'pixels':len(y),'featureNames':FEATURE_NAMES,'seconds':time.time()-started,'sourceFingerprint':source['fingerprint'],'controlledFingerprint':controlled['fingerprint'],'fit':'Source-mask training and controlled TRAIN pixels only; no validation/test pixel fit.'},indent=2));del x,y,weights,xparts,yparts,wparts
    neural=build('unet_resnet34',False);neural.load_state_dict(torch.load(ROOT/'runs/pilot_v2/unet_resnet34/best.pt',weights_only=True));neural.eval()
    from screening_model import load_encoder,score
    encoder=load_encoder()
    def cache(rows,folder,kind):
        records=[]
        for i,r in enumerate(rows):
            im=rgb(folder/r['image']);work=working_rgb(im);tensor=normalize(np.asarray(Image.fromarray(im).resize((128,128),Image.Resampling.BILINEAR)))
            with torch.inference_mode():deep=neural(torch.from_numpy(tensor)[None]).sigmoid()[0,0].numpy()
            deep=resize(deep,(work.shape[1],work.shape[0]));opt=probability(im,model)
            if kind=='controlled':allowed=score(im,encoder,gate)>=.5
            else:allowed=lookup['author/'+r['id']if kind=='source'else r['source']]>=.5
            records.append((deep,opt,allowed))
            if i%40==0:print('COVERAGE_CACHE',kind,i,'/',len(rows),flush=True)
        return records
    val=[r for r in source['records']if r['split']=='val'];cv=[r for r in controlled['records']if r['split']=='val'];pv=[r for r in publisher['records']if r['split']=='val'];vc=cache(val,SOURCE,'source');cc=cache(cv,CONTROL,'controlled');pc=cache(pv,ROOT,'publisher')
    base={'source':pixel_metrics(vc,val,SOURCE,0,.4),'controlled':pixel_metrics(cc,cv,CONTROL,0,.4),'publisher':class_metrics(pc,pv,0,.4)};candidates=[];chosen=None
    for weight in config['candidates']['pixelBlendWeights']:
        for threshold in config['candidates']['pixelThresholds']:
            a=pixel_metrics(vc,val,SOURCE,weight,threshold);b=pixel_metrics(cc,cv,CONTROL,weight,threshold);c=class_metrics(pc,pv,weight,threshold)
            eligible=a['meanDice']>=base['source']['meanDice']-.02 and a['coverageMAE_PP']<=base['source']['coverageMAE_PP']+.25 and c['balancedAccuracy']>=base['publisher']['balancedAccuracy']-.01
            accepted=eligible and b['coverageMAE_PP']<=.8*base['controlled']['coverageMAE_PP'];r={'photometricWeight':weight,'pixelThreshold':threshold,'sourceValidationDice':a['meanDice'],'sourceValidationCoverageMAE_PP':a['coverageMAE_PP'],'controlledValidationMAE_PP':b['coverageMAE_PP'],'publisherValidationBA':c['balancedAccuracy'],'eligible':eligible,'activationEligible':accepted};candidates.append(r)
            if accepted and(chosen is None or b['coverageMAE_PP']<chosen['controlledValidationMAE_PP']):chosen=r
    accepted=chosen is not None
    if not accepted:chosen={'photometricWeight':0.,'pixelThreshold':.4,'reason':'No candidate passed the preregistered source, class and controlled-coverage guards. Previous Balanced retained.'}
    (RUN/'selection.json').write_text(json.dumps({'accepted':accepted,'selected':chosen,'candidates':candidates,'baselineValidation':base,'selectionData':'Validation only; frozen before controlled test generation outputs are evaluated.'},indent=2),encoding='utf-8');print('COVERAGE_SELECTION_LOCKED',accepted,chosen,flush=True)
    test=[r for r in source['records']if r['split']=='test'];ct=[r for r in controlled['records']if r['split']=='test'];tc=cache(test,SOURCE,'source');hc=cache(ct,CONTROL,'controlled');results={}
    for name,weight,threshold in [('baseline',0.,.4),('selected',chosen['photometricWeight'],chosen['pixelThreshold'])]:results[name]={'pairedSourcePixelTest':pixel_metrics(tc,test,SOURCE,weight,threshold),'controlledTest':pixel_metrics(hc,ct,CONTROL,weight,threshold)}
    # If a candidate is accepted, also score its fixed publisher class test.
    if accepted:
        pt=[r for r in publisher['records']if r['split']=='test'];cached=cache(pt,ROOT,'publisher')
        for name,weight,threshold in [('baseline',0.,.4),('selected',chosen['photometricWeight'],chosen['pixelThreshold'])]:results[name]['pairedPublisherClassTest']=class_metrics(cached,pt,weight,threshold)
    result={'status':'complete','accepted':accepted,'selection':chosen,'candidates':candidates,'baselineValidation':base,'protocol':config,'controlledFingerprint':controlled['fingerprint'],'sourceFingerprint':source['fingerprint'],'results':results,'elapsedSeconds':time.time()-started,'limits':'Controlled support is rendered on public photographs with weak clean-background labels. This is not natural-stain pixel validation. Publisher/source test history remains disclosed. No new user-drawn annotations.'}
    (RUN/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('COVERAGE_EXTENSION_COMPLETE',json.dumps({'accepted':accepted,'controlledMAE_PP':{k:v['controlledTest']['coverageMAE_PP']for k,v in results.items()}}),flush=True)
if __name__=='__main__':main()
