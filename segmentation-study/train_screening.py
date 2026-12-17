"""Fit a real-image screening head, then select the complete mask-producing system."""
import json,hashlib,time,joblib
from pathlib import Path
import numpy as np,torch
from PIL import Image,ImageOps
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from benchmark import ROOT,measures
from improve import class_metrics
from screening_model import load_encoder,tensor
from models import build
from dust_training import normalize

def rgb(path):return np.asarray(ImageOps.exif_transpose(Image.open(path)).convert('RGB')).copy()
def main():
    torch.set_num_threads(4);torch.set_num_interop_threads(2);np.random.seed(46);torch.manual_seed(46)
    config=json.loads((ROOT/'gate-protocol.json').read_text());data=json.loads((ROOT/'data/screening_v1/manifest.json').read_text());source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text())
    run=ROOT/'runs/screening_v1';run.mkdir(parents=True,exist_ok=True)
    if (run/'results.json').exists():print('Screening experiment complete; no test retuning.');return
    encoder=load_encoder();rows=data['records'][:]
    for r in source['records']:
        if r['kind']=='source_camera_candidate':rows.append({'source':'author/'+r['id'],'split':'source_'+r['split'],'label':1,'image':str(Path('data/prepared_v2')/r['image']),'sha256':r['imageSha256'],'id':r['id']})
    feature_cache=run/'embeddings.npz'
    fingerprint=hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
    if feature_cache.exists():
        saved=np.load(feature_cache);assert str(saved['fingerprint'])==fingerprint;embeddings=saved['features']
    else:
        features=[]
        with torch.inference_mode():
            for start in range(0,len(rows),16):
                images=torch.stack([tensor(rgb(ROOT/r['image']))for r in rows[start:start+16]])
                features.append(encoder(images).numpy())
                if start%160==0:print('SCREENING_FEATURES',start,'/',len(rows),flush=True)
        embeddings=np.concatenate(features);np.savez_compressed(feature_cache,features=embeddings,fingerprint=np.array(fingerprint))
    train_ids=[i for i,r in enumerate(rows)if r['split']in ['train','source_train']];val_ids=[i for i,r in enumerate(rows)if r['split']=='val'];test_ids=[i for i,r in enumerate(rows)if r['split']=='test']
    source_val=[r for r in source['records']if r['split']=='val'];source_test=[r for r in source['records']if r['split']=='test'];source_lookup={r['source'].replace('author/',''):i for i,r in enumerate(rows)if r['source'].startswith('author/')}
    val_photos=[rows[i]for i in val_ids];test_photos=[rows[i]for i in test_ids]
    model=build('unet_resnet34',False);model.load_state_dict(torch.load(ROOT/'runs/pilot_v2/unet_resnet34/best.pt',weights_only=True));model.eval()
    def mask_probs(items,paired=False):
        out=[]
        with torch.inference_mode():
            for start in range(0,len(items),8):
                ims=[]
                for r in items[start:start+8]:
                    im=rgb(ROOT/'data/prepared_v2'/r['image']if paired else ROOT/r['image']);im=np.asarray(Image.fromarray(im).resize((128,128),Image.Resampling.BILINEAR));ims.append(torch.from_numpy(normalize(im)))
                out.extend(model(torch.stack(ims)).sigmoid()[:,0].numpy())
        return out
    pv=mask_probs(source_val,True);cv=mask_probs(val_photos);base_pixel=measures(pv,source_val,.4);base_cls=class_metrics(cv,val_photos,.4,.005)
    y=np.array([r['label']for r in rows]);candidates=[];selected=None;selected_classifier=None
    for regularization in [.1,1.,10.]:
        classifier=make_pipeline(StandardScaler(),LogisticRegression(C=regularization,class_weight='balanced',max_iter=1500,random_state=46));classifier.fit(embeddings[train_ids],y[train_ids])
        photo_scores=classifier.predict_proba(embeddings[val_ids])[:,1];source_scores=classifier.predict_proba(embeddings[[source_lookup[r['id']]for r in source_val]])[:,1]
        for gate_threshold in config['screeningThresholds']:
            p=[prob if score>=gate_threshold else np.zeros_like(prob)for prob,score in zip(pv,source_scores)];c=[prob if score>=gate_threshold else np.zeros_like(prob)for prob,score in zip(cv,photo_scores)]
            for pixel_threshold in config['maskThresholds']:
                pixel=measures(p,source_val,pixel_threshold);cls=class_metrics(c,val_photos,pixel_threshold,.005)
                eligible=pixel['meanDice']>=base_pixel['meanDice']-.03 and pixel['cropCoverageMAE_PP']<=base_pixel['cropCoverageMAE_PP']+.5
                accepted=eligible and cls['balancedAccuracy']>=base_cls['balancedAccuracy']+.05
                row={'C':regularization,'screeningThreshold':gate_threshold,'pixelThreshold':pixel_threshold,'validationDice':pixel['meanDice'],'validationCoverageMAE_PP':pixel['cropCoverageMAE_PP'],'validationBalancedAccuracy':cls['balancedAccuracy'],'specificity':cls['specificity'],'recall':cls['recall'],'eligible':eligible,'activationEligible':accepted};candidates.append(row)
                score=(cls['balancedAccuracy'],pixel['meanDice'],-abs(pixel_threshold-.4))
                if accepted and(selected is None or score>tuple(selected['score'])):selected={**row,'score':list(score)};selected_classifier=classifier
        print('SCREENING_VALIDATION',regularization,'best BA',max(r['validationBalancedAccuracy']for r in candidates if r['C']==regularization),flush=True)
    accepted=selected is not None
    if accepted:joblib.dump(selected_classifier,run/'classifier.joblib')
    else:selected={'screeningThreshold':0.,'pixelThreshold':.4,'reason':'No screening candidate passed source-mask and real-image validation guards.'}
    (run/'selection.json').write_text(json.dumps({'accepted':accepted,'selected':selected,'candidates':candidates,'selectionData':'Validation only; locked before screening-system test evaluation.'},indent=2),encoding='utf-8')
    # Final test below. Prior diagnostic uses of parts of this publisher split are disclosed.
    pt=mask_probs(source_test,True);ct=mask_probs(test_photos)
    source_scores=selected_classifier.predict_proba(embeddings[[source_lookup[r['id']]for r in source_test]])[:,1]if accepted else np.ones(len(source_test))
    photo_scores=selected_classifier.predict_proba(embeddings[test_ids])[:,1]if accepted else np.ones(len(test_ids))
    selected_p=[p if s>=selected['screeningThreshold']else np.zeros_like(p)for p,s in zip(pt,source_scores)];selected_c=[p if s>=selected['screeningThreshold']else np.zeros_like(p)for p,s in zip(ct,photo_scores)]
    untouched=[i for i,r in enumerate(test_photos)if not r['previouslyEvaluated']];results={}
    for label,p,c,threshold in [('baseline',pt,ct,.4),('selected',selected_p,selected_c,selected['pixelThreshold'])]:
        results[label]={'pairedSourcePixelTest':measures(p,source_test,threshold),'publisherImageTest':class_metrics(c,test_photos,threshold,.005),'previouslyUnusedImageSubset':class_metrics([c[i]for i in untouched],[test_photos[i]for i in untouched],threshold,.005)}
    output={'status':'complete','accepted':accepted,'selection':selected,'candidates':candidates,'protocol':config,'dataFingerprint':data['fingerprint'],'counts':{split:sum(r['split']==split for r in rows)for split in ['train','val','test','source_train','source_val','source_test']},'results':results,
      'limits':'Screening scores are predictions, not true clean masks. Real mask-area accuracy has no independent pixel references. Full publisher test contains previously observed diagnostic subsets; the never-used subset is reported separately and may be small/imbalanced. Same-site independence unverified.'}
    (run/'results.json').write_text(json.dumps(output,indent=2),encoding='utf-8');print('SCREENING_COMPLETE',json.dumps({'accepted':accepted,'selection':selected,'publisherBA':{k:v['publisherImageTest']['balancedAccuracy']for k,v in results.items()}}),flush=True)
if __name__=='__main__':main()
