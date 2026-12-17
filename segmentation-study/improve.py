"""Source masks + simulated diffuse dust + weak real-image supervision."""
import os,json,random,time,hashlib,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ['TORCH_HOME']=str(ROOT/'.cache/torch');os.environ['HF_HOME']=str(ROOT/'.cache/huggingface')
import numpy as np
from PIL import Image,ImageOps
import torch
from torch.utils.data import DataLoader,Dataset
from models import build
from benchmark import loss,measures
from dust_training import translucent_dust,distractors,normalize

class Pictures(Dataset):
    def __init__(self,rows,size,paired=False):
        self.rows=rows;self.images=[];self.masks=[]
        for r in rows:
            path=ROOT/'data/prepared_v2'/r['image']if paired else ROOT/r['image']
            im=ImageOps.exif_transpose(Image.open(path)).convert('RGB').resize((size,size),Image.Resampling.BILINEAR)
            self.images.append(np.asarray(im).copy())
            if paired:self.masks.append((np.asarray(Image.open(ROOT/'data/prepared_v2'/r['mask']).convert('L').resize((size,size),Image.Resampling.NEAREST))>0).astype('float32'))
    def __len__(self):return len(self.rows)
    def __getitem__(self,i):return torch.from_numpy(normalize(self.images[i]))

def probabilities(model,rows,size,paired=False):
    model.eval();out=[]
    with torch.inference_mode():
        for x in DataLoader(Pictures(rows,size,paired),batch_size=4):out.extend(model(x).sigmoid()[:,0].numpy())
    return out

def class_metrics(probs,rows,threshold,rule):
    items=[{'source':r['source'],'label':r['label'],'predictedFrameFraction':float((p>=threshold).mean()),'predictedDirty':bool((p>=threshold).mean()>=rule)}for p,r in zip(probs,rows)]
    tp=sum(r['label']==1 and r['predictedDirty']for r in items);tn=sum(r['label']==0 and not r['predictedDirty']for r in items)
    fp=sum(r['label']==0 and r['predictedDirty']for r in items);fn=sum(r['label']==1 and not r['predictedDirty']for r in items)
    recall=tp/(tp+fn)if tp+fn else 0.;spec=tn/(tn+fp)if tn+fp else 0.;precision=tp/(tp+fp)if tp+fp else 0.
    pos=[r['predictedFrameFraction']for r in items if r['label']==1];neg=[r['predictedFrameFraction']for r in items if r['label']==0]
    auc=float(np.mean([float(a>b)+.5*float(a==b)for a in pos for b in neg]))
    return {'n':len(rows),'tp':tp,'tn':tn,'fp':fp,'fn':fn,'balancedAccuracy':(recall+spec)/2,'accuracy':(tp+tn)/len(rows),'recall':recall,'specificity':spec,'precision':precision,'f1':2*precision*recall/(precision+recall)if precision+recall else 0.,'ROC_AUC':auc,'perImage':items}

def mil_loss(logits,targets):
    flat=logits.flatten(1);k=max(1,int(flat.shape[1]*.01));score=flat.topk(k,dim=1).values.mean(1)
    return torch.nn.functional.binary_cross_entropy_with_logits(score,targets)

def main():
    torch.set_num_threads(4);torch.set_num_interop_threads(2)
    config=json.loads((ROOT/'improvement-protocol.json').read_text());seed=config['seed'];random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);rng=np.random.default_rng(seed)
    data=json.loads((ROOT/'data/improvement_v2/manifest.json').read_text());source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text())
    run=ROOT/'runs/improvement_v2';run.mkdir(parents=True,exist_ok=True)
    if (run/'results.json').exists():print('Improvement experiment complete; not retuning on its test.');return
    if (run/'history.json').exists():raise RuntimeError('Partial run exists: preserve it, do not overwrite history.')
    base=ROOT/'runs/pilot_v2/unet_resnet34/best.pt';model=build('unet_resnet34',False);model.load_state_dict(torch.load(base,weights_only=True))
    for parameter in model.encoder.parameters():parameter.requires_grad_(False)
    train_rows=[r for r in source['records']if r['split']=='train'];train=Pictures(train_rows,128,True)
    low=[i for i,r in enumerate(train_rows)if r['stainFraction']<.15]
    if not low:raise ValueError('No low-stain source crops for controlled dust rendering.')
    clean=Pictures([r for r in data['records']if r['split']=='train_clean'],128);dirty=Pictures([r for r in data['records']if r['split']=='train_dirty'],128)
    val=[r for r in source['records']if r['split']=='val'];test=[r for r in source['records']if r['split']=='test']
    class_val=[r for r in data['records']if r['split']=='val_classification'];fresh=[r for r in data['records']if r['split']=='fresh_test']
    threshold=config['pixelThreshold'];rule=config['dirtyFrameFraction'];history=[];baseline=None;chosen=None
    protocol={**config,'sourceSplitFingerprint':source['fingerprint'],'newDataFingerprint':data['fingerprint'],'baselineSha256':hashlib.sha256(base.read_bytes()).hexdigest(),
      'trainableParameters':sum(p.numel()for p in model.parameters()if p.requires_grad),'totalParameters':sum(p.numel()for p in model.parameters()),'dataNote':'Acquisition config predates refinement of synthetic-background choice; actual training augmentation is defined by this protocol. Data splits/labels were not altered.'}
    (run/'protocol.json').write_text(json.dumps(protocol,indent=2),encoding='utf-8')
    def evaluate(epoch):
        nonlocal baseline,chosen
        for size in config['validationInferenceSizes']:
            pixel=measures(probabilities(model,val,size,True),val,threshold);cls=class_metrics(probabilities(model,class_val,size),class_val,threshold,rule)
            if epoch==0 and size==128:baseline={'dice':pixel['meanDice'],'mae':pixel['cropCoverageMAE_PP'],'balancedAccuracy':cls['balancedAccuracy']}
            eligible=pixel['meanDice']>=baseline['dice']-.03 and pixel['cropCoverageMAE_PP']<=baseline['mae']+.5
            improves=eligible and cls['balancedAccuracy']>=baseline['balancedAccuracy']+.05
            record={'epoch':epoch,'inputSize':size,'sourceValidationDice':pixel['meanDice'],'sourceValidationCoverageMAE_PP':pixel['cropCoverageMAE_PP'],'imageValidationBalancedAccuracy':cls['balancedAccuracy'],'validationConfusion':{k:cls[k]for k in ['tp','tn','fp','fn']},'eligible':eligible,'activationEligible':improves}
            history.append(record);print('VALIDATION',record,flush=True)
            score=(cls['balancedAccuracy'],pixel['meanDice'],-size)
            if improves and(chosen is None or score>tuple(chosen['score'])):
                chosen={**record,'score':list(score)};torch.save(model.state_dict(),run/'selected.pt')
        (run/'history.json').write_text(json.dumps(history,indent=2),encoding='utf-8')
    evaluate(0)
    optimizer=torch.optim.AdamW([p for p in model.parameters()if p.requires_grad],lr=config['learningRate'],weight_decay=.0001);started=time.time();losses=[]
    def augment(x,y=None):
        x=x.copy();y=None if y is None else y.copy()
        if rng.random()<.5:x=x[:,::-1].copy();y=None if y is None else y[:,::-1].copy()
        if rng.random()<.5:x=x[::-1].copy();y=None if y is None else y[::-1].copy()
        x=np.clip(x.astype('float32')*rng.uniform(.9,1.1),0,255).astype('uint8');x=distractors(x,rng)
        return x,y
    for epoch in range(1,config['epochs']+1):
        model.train()
        for module in model.modules():
            if isinstance(module,torch.nn.modules.batchnorm._BatchNorm):module.eval()
        totals=[]
        for step in range(config['stepsPerEpoch']):
            images=[];targets=[]
            for _ in range(2):
                i=int(rng.integers(len(train)));x,y=augment(train.images[i],train.masks[i]);images.append(x);targets.append(y)
            for _ in range(2):
                i=int(rng.choice(low));x,y=translucent_dust(train.images[i],train.masks[i],rng);x,y=augment(x,y);images.append(x);targets.append(y)
            for pool in [clean,dirty]:
                for _ in range(2):x,_=augment(pool.images[int(rng.integers(len(pool)))]);images.append(x)
            x=torch.from_numpy(np.stack([normalize(im)for im in images]));y=torch.from_numpy(np.stack(targets)[:,None]);logits=model(x)
            value=.55*loss(logits[:2],y[:2])+.20*loss(logits[2:4],y[2:4])+.15*torch.nn.functional.binary_cross_entropy_with_logits(logits[4:6],torch.zeros_like(logits[4:6]))+.10*mil_loss(logits[4:8],torch.tensor([0.,0.,1.,1.]))
            optimizer.zero_grad(set_to_none=True);value.backward();torch.nn.utils.clip_grad_norm_([p for p in model.parameters()if p.requires_grad],1.);optimizer.step();totals.append(value.item())
        losses.append({'epoch':epoch,'loss':float(np.mean(totals))});(run/'losses.json').write_text(json.dumps(losses,indent=2));print('TRAIN',losses[-1],flush=True);evaluate(epoch)
    accepted=chosen is not None
    if not accepted:shutil.copy2(base,run/'selected.pt');chosen={'epoch':0,'inputSize':128,'activationEligible':False,'reason':'No candidate improved validation balanced accuracy by >=0.05 while retaining source mask quality.'}
    (run/'selection.json').write_text(json.dumps({'selected':chosen,'accepted':accepted,'selectionData':'Validation only; locked before fresh test scoring.'},indent=2),encoding='utf-8')
    # No fresh test calls occur above this line.
    results={}
    for label,path,size in [('baseline',base,128),('selected',run/'selected.pt',chosen['inputSize'])]:
        model.load_state_dict(torch.load(path,weights_only=True))
        results[label]={'pairedSourcePixelTest':measures(probabilities(model,test,size,True),test,threshold),'freshImageTest':class_metrics(probabilities(model,fresh,size),fresh,threshold,rule)}
    output={'status':'complete','accepted':accepted,'selection':chosen,'protocol':protocol,'history':history,'trainingLosses':losses,'trainingSeconds':time.time()-started,'results':results,
      'limits':'Source pixel test is a repeated diagnostic. Fresh image labels evaluate classification only, not mask boundaries/area. Site independence and image-label correctness remain unverified. Simulated and weak training masks are never used as independent real truth.'}
    (run/'results.json').write_text(json.dumps(output,indent=2),encoding='utf-8');print('IMPROVEMENT_COMPLETE',json.dumps({'accepted':accepted,'freshBalancedAccuracy':{k:v['freshImageTest']['balancedAccuracy']for k,v in results.items()}}),flush=True)
if __name__=='__main__':main()
