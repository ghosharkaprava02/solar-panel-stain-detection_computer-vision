"""Validation-calibrated recall improvement with the screening head held fixed."""
import json,joblib,torch,numpy as np,hashlib
from PIL import Image,ImageOps
from pathlib import Path
from benchmark import ROOT,measures
from models import build
from colour_model import probability,working_rgb
from dust_training import normalize
from improve import class_metrics

def main():
    torch.set_num_threads(4);torch.set_num_interop_threads(2)
    run=ROOT/'runs/refinement_v1';run.mkdir(parents=True,exist_ok=True)
    if (run/'results.json').exists():print('Refinement complete; no test retuning.');return
    config=json.loads((ROOT/'refinement-protocol.json').read_text());data=json.loads((ROOT/'data/screening_v1/manifest.json').read_text());source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());screen=json.loads((ROOT/'runs/screening_v1/results.json').read_text())
    if not screen['accepted']:raise RuntimeError('Screening profile must pass validation before this refinement.')
    classifier=joblib.load(ROOT/'runs/pixel_model_v1/classifier.joblib');gate=joblib.load(ROOT/'runs/screening_v1/classifier.joblib');gate_threshold=screen['selection']['screeningThreshold']
    rows=data['records'][:]
    for r in source['records']:
        if r['kind']=='source_camera_candidate':rows.append({'source':'author/'+r['id'],'split':'source_'+r['split'],'label':1,'image':str(Path('data/prepared_v2')/r['image']),'sha256':r['imageSha256'],'id':r['id']})
    saved=np.load(ROOT/'runs/screening_v1/embeddings.npz');assert str(saved['fingerprint'])==hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest();scores=gate.predict_proba(saved['features'])[:,1];lookup={r['source']:scores[i]for i,r in enumerate(rows)}
    model=build('unet_resnet34',False);model.load_state_dict(torch.load(ROOT/'runs/pilot_v2/unet_resnet34/best.pt',weights_only=True));model.eval()
    val=[r for r in source['records']if r['split']=='val'];test=[r for r in source['records']if r['split']=='test'];cv=[r for r in data['records']if r['split']=='val'];ct=[r for r in data['records']if r['split']=='test']
    def cache(items,paired):
        out=[]
        for i,r in enumerate(items):
            path=ROOT/'data/prepared_v2'/r['image']if paired else ROOT/r['image'];im=np.asarray(ImageOps.exif_transpose(Image.open(path)).convert('RGB'));work=working_rgb(im)
            x=np.asarray(Image.fromarray(im).resize((128,128),Image.Resampling.BILINEAR))
            with torch.inference_mode():deep=model(torch.from_numpy(normalize(x))[None]).sigmoid()[0,0].numpy()
            deep=np.asarray(Image.fromarray(deep).resize((work.shape[1],work.shape[0]),Image.Resampling.BILINEAR));opt=probability(im,classifier)
            key='author/'+r['id']if paired else r['source'];out.append((deep,opt,lookup[key]>=gate_threshold))
            if i%80==0:print('REFINEMENT_CACHE',paired,i,'/',len(items),flush=True)
        return out
    vp=cache(val,True);cp=cache(cv,False)
    def mix(cached,weight):return [((1-weight)*deep+weight*opt)if allowed else np.zeros_like(deep)for deep,opt,allowed in cached]
    baseline=measures(mix(vp,0),val,.4);bc=class_metrics(mix(cp,0),cv,.4,.005);chosen=None;records=[]
    for weight in config['photometricWeights']:
        pp=mix(vp,weight);cc=mix(cp,weight)
        for threshold in config['pixelThresholds']:
            p=measures(pp,val,threshold);c=class_metrics(cc,cv,threshold,.005)
            eligible=p['meanDice']>=baseline['meanDice']-.03 and p['cropCoverageMAE_PP']<=baseline['cropCoverageMAE_PP']+.5 and c['balancedAccuracy']>=bc['balancedAccuracy']-.01
            accepted=eligible and p['pixelRecall']>=baseline['pixelRecall']+.01
            r={'photometricWeight':weight,'pixelThreshold':threshold,'validationDice':p['meanDice'],'validationRecall':p['pixelRecall'],'validationPrecision':p['pixelPrecision'],'validationCoverageMAE_PP':p['cropCoverageMAE_PP'],'validationBalancedAccuracy':c['balancedAccuracy'],'eligible':eligible,'activationEligible':accepted};records.append(r)
            score=(p['pixelRecall'],p['meanDice'],-p['cropCoverageMAE_PP'])
            if accepted and(chosen is None or score>tuple(chosen['score'])):chosen={**r,'score':list(score)}
        print('REFINEMENT_VALIDATION weight',weight,flush=True)
    accepted=chosen is not None
    if not accepted:chosen={'photometricWeight':0.,'pixelThreshold':.4,'reason':'No refinement achieved the recall improvement while passing all guards.'}
    (run/'selection.json').write_text(json.dumps({'accepted':accepted,'selected':chosen,'candidates':records,'baseline':{k:v for k,v in baseline.items()if k!='perImage'},'selectionData':'Validation only, locked before paired final re-evaluation.'},indent=2),encoding='utf-8')
    print('REFINEMENT_SELECTED',chosen,flush=True)
    tp=cache(test,True);tc=cache(ct,False);results={}
    unused=[i for i,r in enumerate(ct)if not r['previouslyEvaluated']]
    for label,weight,threshold in [('screenedBaseline',0.,.4),('selected',chosen['photometricWeight'],chosen['pixelThreshold'])]:
        p=mix(tp,weight);c=mix(tc,weight)
        results[label]={'pairedSourcePixelTest':measures(p,test,threshold),'publisherImageTest':class_metrics(c,ct,threshold,.005),'previouslyUnusedImageSubset':class_metrics([c[i]for i in unused],[ct[i]for i in unused],threshold,.005)}
    out={'status':'complete','accepted':accepted,'selection':chosen,'screeningThreshold':gate_threshold,'protocol':config,'candidates':records,'results':results,'limits':'This is paired re-evaluation with previous development/test history. Recall improvement on source masks does not verify the true stained area in unrelated photos.'}
    (run/'results.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('REFINEMENT_COMPLETE',accepted,flush=True)
if __name__=='__main__':main()
