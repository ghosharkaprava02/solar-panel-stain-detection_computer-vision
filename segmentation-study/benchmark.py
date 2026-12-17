"""Reproducible first-stage pixel comparison. No hand-labelled inputs required."""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ['HF_HOME']=str(ROOT/'.cache/huggingface');os.environ['TORCH_HOME']=str(ROOT/'.cache/torch');os.environ['HF_HUB_DISABLE_XET']='1'
os.environ['OMP_NUM_THREADS']='4';os.environ['MKL_NUM_THREADS']='4'
import argparse,hashlib,json,time,random,io
import numpy as np
from PIL import Image
import torch
from torch.utils.data import Dataset,DataLoader
from models import build,MODELS
from progress import refresh

class Pairs(Dataset):
    def __init__(self,rows,augment=False):
        self.items=[];self.augment=augment
        for r in rows:
            x=np.asarray(Image.open(ROOT/'data/prepared_v2'/r['image']).convert('RGB').resize((128,128),Image.Resampling.BILINEAR)).copy()
            y=np.asarray(Image.open(ROOT/'data/prepared_v2'/r['mask']).convert('L').resize((128,128),Image.Resampling.NEAREST)).copy()>0
            self.items.append((x,y,r['id']))
    def __len__(self):return len(self.items)
    def __getitem__(self,i):
        x,y,key=self.items[i];x=x.copy();y=y.copy()
        if self.augment and random.random()<.5:x=x[:,::-1].copy();y=y[:,::-1].copy()
        if self.augment and random.random()<.5:x=x[::-1].copy();y=y[::-1].copy()
        x=x.astype('float32')/255
        if self.augment:x=np.clip(x*random.uniform(.85,1.15),0,1)
        x=(x-np.array([.485,.456,.406],dtype='float32'))/np.array([.229,.224,.225],dtype='float32')
        return torch.from_numpy(x.transpose(2,0,1).copy()),torch.from_numpy(y.astype('float32')[None]),key

def loss(logits,target):
    prob=logits.sigmoid();dims=(1,2,3)
    dice=(2*(prob*target).sum(dims)+1)/(prob.sum(dims)+target.sum(dims)+1)
    return .5*torch.nn.functional.binary_cross_entropy_with_logits(logits,target)+.5*(1-dice).mean()

def measures(probabilities,rows,threshold):
    values=[];total_tp=total_fp=total_fn=0
    for probability,row in zip(probabilities,rows):
        truth=np.asarray(Image.open(ROOT/'data/prepared_v2'/row['mask']).convert('L'))>=128
        p=np.asarray(Image.fromarray(probability).resize((row['width'],row['height']),Image.Resampling.BILINEAR))>=threshold
        tp=int((p&truth).sum());fp=int((p&~truth).sum());fn=int((~p&truth).sum());total_tp+=tp;total_fp+=fp;total_fn+=fn
        values.append({'id':row['id'],'dice':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 1.,'iou':tp/(tp+fp+fn) if tp+fp+fn else 1.,
            'predictedCropCoveragePct':100*float(p.mean()),'referenceCropCoveragePct':100*float(truth.mean()),'coverageErrorPP':100*abs(float(p.mean())-float(truth.mean())),
            'stainedReference':bool(truth.any()),'stainedPredictionAtHalfPercent':bool(p.mean()>=.005)})
    return {'meanDice':float(np.mean([v['dice'] for v in values])),'meanIoU':float(np.mean([v['iou'] for v in values])),
        'cropCoverageMAE_PP':float(np.mean([v['coverageErrorPP'] for v in values])),
        'pixelPrecision':total_tp/(total_tp+total_fp) if total_tp+total_fp else 0.,'pixelRecall':total_tp/(total_tp+total_fn) if total_tp+total_fn else 0.,
        'cleanSpecificity':None,'cleanSpecificityReason':'No verified clean source photos in this pilot.', 'perImage':values}

def infer(model,loader):
    model.eval();out=[]
    with torch.inference_mode():
        for x,_,_ in loader:out.extend(model(x).sigmoid().squeeze(1).cpu().numpy())
    return out

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--epochs',type=int,default=6);parser.add_argument('--run',default='pilot_v2');parser.add_argument('--models',nargs='+',default=['unet_resnet34','segformer_b0','upernet_convnextv2_atto']);args=parser.parse_args()
    if not args.run.replace('_','').isalnum():raise ValueError('Use a simple run name.')
    torch.set_num_threads(4);torch.set_num_interop_threads(2)
    info=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());rows=info['records']
    train=[r for r in rows if r['split']=='train'];val=[r for r in rows if r['split']=='val'];test=[r for r in rows if r['split']=='test']
    loaders={name:DataLoader(Pairs(r,name=='train'),batch_size=8,shuffle=name=='train',num_workers=0,drop_last=name=='train',generator=torch.Generator().manual_seed(42)) for name,r in [('train',train),('val',val),('test',test)]}
    run=ROOT/'runs'/args.run;run.mkdir(parents=True,exist_ok=True)
    protocol={'stage':'Single-seed low-resolution pilot, not final dissertation benchmark','epochs':args.epochs,'seed':42,'inputSize':128,'effectiveBatch':8,'splitFingerprint':info['fingerprint'],
        'models':{name:MODELS[name] for name in args.models},'requestedModels':args.models,'optimizer':'AdamW lr .0003 weight_decay .0001','loss':'0.5 BCE + 0.5 soft Dice','selection':'Best validation Dice at .5; final threshold chosen using validation only',
        'pretrainingCaution':'Backbones and pretraining differ. This compares systems, not decoder effects alone.',
        'areaScope':info['areaScope'],'dataScope':info['scope']}
    if (run/'protocol.json').exists():
        previous=json.loads((run/'protocol.json').read_text())
        for key in ['epochs','seed','inputSize','effectiveBatch','splitFingerprint','optimizer','loss','selection']:
            if previous[key]!=protocol[key]:raise ValueError(f'Existing run has a different {key}; use a new run name instead of relabelling old weights.')
        if 'requestedModels'in previous and previous['requestedModels']!=args.models:raise ValueError('Existing run has a different candidate list; use a new run name.')
        for name in args.models:
            if previous['models'].get(name)!=MODELS[name]:raise ValueError('Existing run model configuration changed; use a new run name.')
            checkpoint_info=run/name/'training.json'
            if checkpoint_info.exists()and len(json.loads(checkpoint_info.read_text())['history'])!=args.epochs:raise ValueError('Saved checkpoint epoch history does not match requested budget.')
    (run/'protocol.json').write_text(json.dumps(protocol,indent=2))
    candidates=[]
    # Within this invocation, finish validation-based choices before its test scoring.
    for name in args.models:
        seed=42;random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
        directory=run/name;directory.mkdir(exist_ok=True)
        if (directory/'training.json').exists():
            candidates.append(json.loads((directory/'training.json').read_text()));continue
        print('Building pretrained',name,flush=True);model=build(name,True)
        optimizer=torch.optim.AdamW(model.parameters(),lr=.0003,weight_decay=.0001)
        history=[];best=-1;started=time.time()
        for epoch in range(args.epochs):
            model.train();total=0
            for x,y,_ in loaders['train']:
                optimizer.zero_grad(set_to_none=True);logits=model(x);value=loss(logits,y);value.backward();optimizer.step();total+=value.item()*len(x)
            metrics=measures(infer(model,loaders['val']),val,.5)
            history.append({'epoch':epoch+1,'loss':total/(len(loaders['train'])*8),'valDice':metrics['meanDice'],'valIoU':metrics['meanIoU'],'valCropCoverageMAE_PP':metrics['cropCoverageMAE_PP']})
            if metrics['meanDice']>best:
                best=metrics['meanDice'];torch.save(model.state_dict(),directory/'best.pt')
            (directory/'history.json').write_text(json.dumps(history,indent=2))
            print(name,history[-1],flush=True);refresh()
        model.load_state_dict(torch.load(directory/'best.pt',weights_only=True));probs=infer(model,loaders['val'])
        choices=[(measures(probs,val,t)['meanDice'],t)for t in [.1,.2,.3,.4,.5,.6,.7,.8,.9]]
        score,threshold=max(choices,key=lambda p:(p[0],-abs(p[1]-.5)))
        result={'model':name,'validationDice':score,'threshold':threshold,'trainingSeconds':time.time()-started,'parameters':sum(p.numel()for p in model.parameters()),'history':history}
        (directory/'training.json').write_text(json.dumps(result,indent=2));candidates.append(result)
        del model,optimizer
    chosen=max(candidates,key=lambda r:r['validationDice'])['model']
    (run/'selection.json').write_text(json.dumps({'selectedModel':chosen,'selectionData':'validation only','candidates':candidates},indent=2))
    results=[]
    for record in candidates:
        name=record['model'];model=build(name,False);model.load_state_dict(torch.load(run/name/'best.pt',weights_only=True))
        start=time.time();probs=infer(model,loaders['test']);metrics=measures(probs,test,record['threshold'])
        result={**record,'test':metrics,'batchInferenceMsPerImage':1000*(time.time()-start)/len(test)}
        (run/name/'results.json').write_text(json.dumps(result,indent=2));results.append(result)
        overlays=run/name/'overlays';overlays.mkdir(exist_ok=True)
        for prob,r in zip(probs,test):
            im=Image.open(ROOT/'data/prepared_v2'/r['image']).convert('RGB');a=np.asarray(im).copy();pred=np.asarray(Image.fromarray(prob).resize(im.size,Image.Resampling.BILINEAR))>=record['threshold'];a[pred]=(.5*a[pred]+.5*np.array([245,85,55])).astype('uint8');Image.fromarray(a).save(overlays/(r['id']+'.png'))
        del model
    summary={'protocol':protocol,'selectedModel':chosen,'results':results,'status':'pilot_complete','realExternalValidation':'Not established; source-photo subset within authors generated release only.'}
    (run/'comparison.json').write_text(json.dumps(summary,indent=2))
    lines=['# Pixel segmentation pilot results','','Single seed, 128px input, authors source-photo candidates held out by capture day. These are pilot metrics, not independent external-site validation.','','| Model | Test Dice | Test IoU | Crop coverage MAE (pp) | Threshold |','|---|---:|---:|---:|---:|']
    for r in results:lines.append(f"| {r['model']} | {r['test']['meanDice']:.4f} | {r['test']['meanIoU']:.4f} | {r['test']['cropCoverageMAE_PP']:.2f} | {r['threshold']:.2f} |")
    lines+=['',f'Validation-selected model: {chosen}.','',info['scope'],info['areaScope'],info['negativeScope']]
    (run/'RESULTS.md').write_text('\n'.join(lines));refresh();print('PILOT_COMPLETE',chosen,flush=True)
if __name__=='__main__':main()

