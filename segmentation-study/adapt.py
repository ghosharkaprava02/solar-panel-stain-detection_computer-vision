"""Selected-system clean-negative adaptation, with a fresh image-label test."""
import json,random,time,shutil,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
import torch
from torch.utils.data import Dataset,DataLoader
from benchmark import ROOT,Pairs,loss,measures,infer
from models import build
from progress import refresh

class Photos(Dataset):
    def __init__(self,rows,augment=False):
        self.rows=rows;self.augment=augment;self.images=[]
        for r in rows:
            self.images.append(np.asarray(ImageOps.exif_transpose(Image.open(ROOT/'data/adaptation_v1'/r['file'])).convert('RGB').resize((128,128),Image.Resampling.BILINEAR)).copy())
    def __len__(self):return len(self.rows)
    def __getitem__(self,index):
        x=self.images[index].copy().astype('float32')/255
        if self.augment:
            if random.random()<.5:x=x[:,::-1].copy()
            if random.random()<.5:x=x[::-1].copy()
            x=np.clip(x*random.uniform(.85,1.15),0,1)
        x=(x-np.array([.485,.456,.406],dtype='float32'))/np.array([.229,.224,.225],dtype='float32')
        return torch.from_numpy(x.transpose(2,0,1).copy()),int(self.rows[index]['label'])

def classify(model,rows,threshold,rule):
    loader=DataLoader(Photos(rows),batch_size=8,shuffle=False,num_workers=0);items=[];model.eval();index=0
    with torch.inference_mode():
        for images,_ in loader:
            probs=model(images).sigmoid()[:,0].numpy()
            for prob in probs:
                row=rows[index];index+=1;fraction=float((prob>=threshold).mean())
                items.append({'source':row['source'],'label':row['label'],'predictedFrameFraction':fraction,'predictedDirty':fraction>=rule})
    tp=sum(r['label']==1 and r['predictedDirty']for r in items);tn=sum(r['label']==0 and not r['predictedDirty']for r in items)
    fp=sum(r['label']==0 and r['predictedDirty']for r in items);fn=sum(r['label']==1 and not r['predictedDirty']for r in items)
    precision=tp/(tp+fp)if tp+fp else 0.;recall=tp/(tp+fn)if tp+fn else 0.;specificity=tn/(tn+fp)if tn+fp else 0.
    pos=[r['predictedFrameFraction']for r in items if r['label']==1];neg=[r['predictedFrameFraction']for r in items if r['label']==0]
    auc=float(np.mean([float(a>b)+.5*float(a==b)for a in pos for b in neg]))
    return {'n':len(items),'tp':tp,'tn':tn,'fp':fp,'fn':fn,'accuracy':(tp+tn)/len(items),'precision':precision,'recall':recall,'specificity':specificity,
      'balancedAccuracy':(recall+specificity)/2,'f1':2*precision*recall/(precision+recall)if precision+recall else 0.,'ROC_AUC':auc,'perImage':items}

def main():
    torch.set_num_threads(4);torch.set_num_interop_threads(2)
    config=json.loads((ROOT/'adaptation-protocol.json').read_text());random.seed(config['seed']);np.random.seed(config['seed']);torch.manual_seed(config['seed'])
    manifest=json.loads((ROOT/'data/adaptation_v1/manifest.json').read_text());source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text())
    selection=json.loads((ROOT/'runs/pilot_v2/selection.json').read_text());name=selection['selectedModel'];pixel_threshold=next(r['threshold']for r in selection['candidates']if r['model']==name)
    run=ROOT/'runs/adaptation_v1';run.mkdir(parents=True,exist_ok=True)
    if (run/'results.json').exists():print('Completed adaptation exists; not retraining or changing its test.');return
    if (run/'history.json').exists():raise RuntimeError('Partial adaptation exists. Preserve it; do not overwrite its history.')
    checkpoint=ROOT/'runs/pilot_v2'/name/'best.pt';model=build(name,False);model.load_state_dict(torch.load(checkpoint,weights_only=True))
    train=Pairs([r for r in source['records']if r['split']=='train'],True);clean=Photos([r for r in manifest['records']if r['split']=='train_negative'],True)
    val=[r for r in source['records']if r['split']=='val'];test=[r for r in source['records']if r['split']=='test']
    val_loader=DataLoader(Pairs(val),batch_size=8);test_loader=DataLoader(Pairs(test),batch_size=8)
    val_photos=[r for r in manifest['records']if r['split']=='val_classification'];test_photos=[r for r in manifest['records']if r['split']=='test_classification']
    protocol={**config,'sourceSplitFingerprint':source['fingerprint'],'newCohortFingerprint':manifest['fingerprint'],'selectedArchitecture':name,'fixedPixelThreshold':pixel_threshold,
       'initialCheckpointSha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest(),'selectionData':'New image-label validation and original pixel validation only; fresh test is not inspected until selection is locked.'}
    (run/'protocol.json').write_text(json.dumps(protocol,indent=2),encoding='utf-8')
    baseline_dice=measures(infer(model,val_loader),val,pixel_threshold)['meanDice'];history=[]
    def evaluate(epoch,train_loss=None):
        dice=measures(infer(model,val_loader),val,pixel_threshold)['meanDice'];classification=classify(model,val_photos,pixel_threshold,config['dirtyFrameFraction'])
        return {'epoch':epoch,'loss':train_loss,'sourceValidationDice':dice,'imageValidationBalancedAccuracy':classification['balancedAccuracy'],'validationConfusion':{k:classification[k]for k in ['tp','tn','fp','fn']},'eligible':dice>=baseline_dice-.05}
    first=evaluate(0);history.append(first);best=first;shutil.copy2(checkpoint,run/'best.pt');(run/'history.json').write_text(json.dumps(history,indent=2))
    print('Baseline',first,flush=True);optimizer=torch.optim.AdamW(model.parameters(),lr=config['learningRate'],weight_decay=.0001);started=time.time()
    for epoch in range(1,config['epochs']+1):
        model.train()
        for module in model.modules():
            if isinstance(module,torch.nn.modules.batchnorm._BatchNorm):module.eval()
        total=0.
        for step in range(config['stepsPerEpoch']):
            positives=[train[random.randrange(len(train))]for _ in range(config['batchPositive'])]
            negatives=[clean[random.randrange(len(clean))][0]for _ in range(config['batchClean'])]
            images=torch.stack([v[0]for v in positives]+negatives)
            targets=torch.cat([torch.stack([v[1]for v in positives]),torch.zeros(len(negatives),1,128,128)])
            optimizer.zero_grad(set_to_none=True);value=loss(model(images),targets);value.backward();optimizer.step();total+=value.item()
        candidate=evaluate(epoch,total/config['stepsPerEpoch']);history.append(candidate)
        if candidate['eligible']and(candidate['imageValidationBalancedAccuracy'],candidate['sourceValidationDice'],-epoch)>(best['imageValidationBalancedAccuracy'],best['sourceValidationDice'],-best['epoch']):
            best=candidate;torch.save(model.state_dict(),run/'best.pt')
        (run/'history.json').write_text(json.dumps(history,indent=2));print('Adaptation',candidate,flush=True);refresh()
    (run/'selection.json').write_text(json.dumps({'selectedEpoch':best['epoch'],'validation':best,'selectionData':'Validation only; see protocol.json'},indent=2))
    # Only now score the untouched fresh image-label holdout and paired source test.
    comparisons={}
    for label,weights in [('baseline',checkpoint),('selectedAdaptation',run/'best.pt')]:
        model.load_state_dict(torch.load(weights,weights_only=True))
        comparisons[label]={'sourceTest':measures(infer(model,test_loader),test,pixel_threshold),'freshImageTest':classify(model,test_photos,pixel_threshold,config['dirtyFrameFraction'])}
    result={'status':'complete','protocol':protocol,'selectedEpoch':best['epoch'],'selection':best,'history':history,'trainingSeconds':time.time()-started,'results':comparisons,
      'limits':'The original external 50 are diagnostic. The fresh holdout has publisher image labels, not pixel masks; source/site independence is not established. Clean labels yield weak zero masks only during training. Original source test is a paired re-evaluation, not a new independent pixel benchmark.'}
    (run/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8');refresh();print('ADAPTATION_COMPLETE',json.dumps({k:v['freshImageTest']['balancedAccuracy']for k,v in comparisons.items()}),flush=True)
if __name__=='__main__':main()
