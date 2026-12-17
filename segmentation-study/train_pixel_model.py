"""Validation-selected photometric segmentation and optional CNN blend."""
import json,hashlib,time
from pathlib import Path
import numpy as np,torch,joblib,cv2
from PIL import Image,ImageOps
from sklearn.ensemble import HistGradientBoostingClassifier
from benchmark import ROOT,loss,measures
from colour_model import features,probability,working_rgb,FEATURE_NAMES
from dust_training import translucent_dust,normalize
from models import build
from improve import class_metrics

def rgb(path):return np.asarray(ImageOps.exif_transpose(Image.open(path)).convert('RGB')).copy()
def neural(rgb_image,model):
    x=np.asarray(Image.fromarray(rgb_image).resize((128,128),Image.Resampling.BILINEAR))
    with torch.inference_mode():p=model(torch.from_numpy(normalize(x))[None]).sigmoid()[0,0].numpy()
    work=working_rgb(rgb_image);return cv2.resize(p,(work.shape[1],work.shape[0]),interpolation=cv2.INTER_LINEAR)

def main():
    torch.set_num_threads(4);torch.set_num_interop_threads(2);rng=np.random.default_rng(45)
    run=ROOT/'runs/pixel_model_v1';run.mkdir(parents=True,exist_ok=True)
    if (run/'results.json').exists():print('Pixel experiment completed; not retuning on test.');return
    protocol=json.loads((ROOT/'pixel-model-protocol.json').read_text());source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());data=json.loads((ROOT/'data/improvement_v2/manifest.json').read_text())
    train=[r for r in source['records']if r['split']=='train'];val=[r for r in source['records']if r['split']=='val'];test=[r for r in source['records']if r['split']=='test'];class_val=[r for r in data['records']if r['split']=='val_classification'];fresh=[r for r in data['records']if r['split']=='fresh_test']
    xparts=[];yparts=[];wparts=[]
    def sample(im,mask,weight,count=128):
        f=features(im);flat=mask.reshape(-1)>0;ids=[]
        for label in [0,1]:
            indices=np.flatnonzero(flat==label)
            if len(indices):ids.extend(rng.choice(indices,min(count,len(indices)),replace=False).tolist())
        ids=np.asarray(ids);xparts.append(f[ids]);yparts.append(flat[ids].astype('uint8'));wparts.append(np.full(len(ids),weight,dtype='float32'))
    started=time.time()
    for row in train:
        im=rgb(ROOT/'data/prepared_v2'/row['image']);mask=np.asarray(Image.open(ROOT/'data/prepared_v2'/row['mask']).convert('L'))>0;sample(im,mask,1.)
    for row in [r for r in data['records']if r['split']=='train_clean']:
        im=working_rgb(rgb(ROOT/row['image']));sample(im,np.zeros(im.shape[:2],dtype='uint8'),.35,512)
    low=[r for r in train if r['stainFraction']<.15]
    for _ in range(128):
        row=low[int(rng.integers(len(low)))];im=rgb(ROOT/'data/prepared_v2'/row['image']);mask=np.asarray(Image.open(ROOT/'data/prepared_v2'/row['mask']).convert('L'))>0
        generated,target=translucent_dust(im,mask,rng);sample(generated,target,.5)
    x=np.concatenate(xparts);y=np.concatenate(yparts);weights=np.concatenate(wparts)
    for label in [0,1]:weights[y==label]*=len(y)/2/weights[y==label].sum()
    classifier=HistGradientBoostingClassifier(max_iter=100,learning_rate=.08,max_leaf_nodes=15,min_samples_leaf=40,l2_regularization=2.,max_bins=128,early_stopping=False,random_state=45)
    print('Fitting pixel classifier',x.shape,'class counts',np.bincount(y).tolist(),flush=True);classifier.fit(x,y,sample_weight=weights);joblib.dump(classifier,run/'classifier.joblib')
    (run/'training.json').write_text(json.dumps({'pixels':len(y),'featureNames':FEATURE_NAMES,'seconds':time.time()-started,'protocol':protocol,'newCohortFingerprint':data['fingerprint'],'sourceFingerprint':source['fingerprint']},indent=2),encoding='utf-8')
    del x,y,weights,xparts,yparts,wparts
    model=build('unet_resnet34',False);model.load_state_dict(torch.load(ROOT/'runs/pilot_v2/unet_resnet34/best.pt',weights_only=True));model.eval()
    def cache(rows,paired):
        optical=[];deep=[]
        for row in rows:
            im=rgb(ROOT/'data/prepared_v2'/row['image']if paired else ROOT/row['image']);optical.append(probability(im,classifier));deep.append(neural(im,model))
        return optical,deep
    vp,vd=cache(val,True);cp,cd=cache(class_val,False)
    base_pixel=measures(vd,val,.4);base_class=class_metrics(cd,class_val,.4,.005);records=[];chosen=None
    for blend in [1.,.25,.5,.75]:
        p=[blend*a+(1-blend)*b for a,b in zip(vp,vd)];c=[blend*a+(1-blend)*b for a,b in zip(cp,cd)]
        for threshold in protocol['thresholds']:
            pixel=measures(p,val,threshold);cls=class_metrics(c,class_val,threshold,.005)
            eligible=pixel['meanDice']>=base_pixel['meanDice']-.03 and pixel['cropCoverageMAE_PP']<=base_pixel['cropCoverageMAE_PP']+.5
            accepted=eligible and cls['balancedAccuracy']>=base_class['balancedAccuracy']+.05
            record={'photometricWeight':blend,'threshold':threshold,'validationDice':pixel['meanDice'],'validationCoverageMAE_PP':pixel['cropCoverageMAE_PP'],'validationBalancedAccuracy':cls['balancedAccuracy'],'validationSpecificity':cls['specificity'],'validationRecall':cls['recall'],'eligible':eligible,'activationEligible':accepted};records.append(record)
            print('PIXEL_VALIDATION',record,flush=True)
            score=(cls['balancedAccuracy'],pixel['meanDice'],-abs(threshold-.4))
            if accepted and(chosen is None or score>tuple(chosen['score'])):chosen={**record,'score':list(score)}
    accepted=chosen is not None
    if not accepted:chosen={'photometricWeight':0.,'threshold':.4,'reason':'No candidate passed the declared validation guards.'}
    (run/'selection.json').write_text(json.dumps({'accepted':accepted,'selected':chosen,'validation':records,'baseline':{'pixel':{k:v for k,v in base_pixel.items()if k!='perImage'},'classification':{k:v for k,v in base_class.items()if k!='perImage'}},'selectionData':'Validation only; locked before photometric/hybrid fresh-test evaluation.'},indent=2),encoding='utf-8')
    # Held-out predictions below are never used to change the selection above.
    tp,td=cache(test,True);fp,fd=cache(fresh,False);results={}
    for label,blend,threshold in [('baseline',0.,.4),('selected',chosen['photometricWeight'],chosen['threshold'])]:
        p=[blend*a+(1-blend)*b for a,b in zip(tp,td)];c=[blend*a+(1-blend)*b for a,b in zip(fp,fd)]
        results[label]={'pairedSourcePixelTest':measures(p,test,threshold),'freshImageTest':class_metrics(c,fresh,threshold,.005)}
    out={'status':'complete','accepted':accepted,'selection':chosen,'validation':records,'protocol':protocol,'results':results,'limits':'The 60-image test has publisher image labels, not stain masks. Original source mask test is a paired diagnostic, not a new independent real-pixel test. This does not verify stain percentages in unfamiliar photographs.'}
    (run/'results.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('PIXEL_MODEL_COMPLETE',json.dumps({'accepted':accepted,'freshBalancedAccuracy':{k:v['freshImageTest']['balancedAccuracy']for k,v in results.items()}}),flush=True)
if __name__=='__main__':main()
