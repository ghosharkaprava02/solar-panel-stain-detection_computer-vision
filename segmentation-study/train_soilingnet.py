"""Date-separated existing-mask fine tuning; validation locks choices before test."""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ['TORCH_HOME']=str(ROOT/'.cache/torch');os.environ['HF_HOME']=str(ROOT/'.cache/huggingface')
os.environ['OMP_NUM_THREADS']='4';os.environ['MKL_NUM_THREADS']='4'
import argparse,hashlib,json,random,time
import numpy as np
from PIL import Image
import torch
from torch.utils.data import DataLoader,Dataset
from models import build
from benchmark import loss
from predict import load_bundle,infer_crop
DATA=ROOT/'data/soilingnet_v1';RUN=ROOT/'runs/soilingnet_v1';THRESHOLDS=[.2,.3,.4,.5,.6,.7]

def read(p):return json.loads(Path(p).read_text())
def write(p,d):Path(p).write_text(json.dumps(d,indent=2),encoding='utf-8')
def seed_all(seed):random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)

def tensor(rgb):
    x=rgb.astype('float32')/255;x=(x-np.array([.485,.456,.406],dtype='float32'))/np.array([.229,.224,.225],dtype='float32')
    return torch.from_numpy(x.transpose(2,0,1).copy())

class Pairs(Dataset):
    def __init__(self,rows,augment=False):
        self.rows=rows;self.augment=augment;self.items=[(np.array(Image.open(DATA/r['image']).convert('RGB')),np.array(Image.open(DATA/r['mask']))>0)for r in rows]
    def __len__(self):return len(self.items)
    def __getitem__(self,i):
        x,y=self.items[i];x=x.copy();y=y.copy()
        if self.augment:
            if random.random()<.5:x=x[:,::-1];y=y[:,::-1]
            if random.random()<.5:x=x[::-1];y=y[::-1]
            k=random.randrange(4);x=np.rot90(x,k);y=np.rot90(y,k);x=np.clip(x.astype('float32')*random.uniform(.9,1.1),0,255).astype('uint8')
        return tensor(x),torch.from_numpy(y.astype('float32')[None].copy())

def probabilities(model,rows,size=192):
    model.eval();out=[]
    with torch.inference_mode():
        for start in range(0,len(rows),8):
            batch=rows[start:start+8];x=torch.stack([tensor(np.array(Image.open(DATA/r['image']).convert('RGB').resize((size,size),Image.Resampling.BILINEAR)))for r in batch]);p=model(x).sigmoid()[:,0].numpy()
            out.extend([np.array(Image.fromarray(a).resize((r['width'],r['height']),Image.Resampling.BILINEAR))for a,r in zip(p,batch)])
    return out

def metrics(masks,rows,folder=DATA):
    values=[];tp=fp=fn=0
    for pred,row in zip(masks,rows):
        truth=np.array(Image.open(folder/row['mask']))>0;t=int((pred&truth).sum());f=int((pred&~truth).sum());n=int((~pred&truth).sum());tp+=t;fp+=f;fn+=n
        pc=100*float(pred.mean());rc=100*float(truth.mean());v={'id':row.get('key',row['id']),'day':row.get('day'),'dice':2*t/(2*t+f+n)if 2*t+f+n else 1.,'iou':t/(t+f+n)if t+f+n else 1.,'coveragePct':pc,'referenceCoveragePct':rc,'errorPP':pc-rc,'absoluteErrorPP':abs(pc-rc),'referenceStainedPixels':int(truth.sum()),'predictedStainedPixels':int(pred.sum()),'assessedPixels':pred.size}
        if 'panelMask'in row:
            roi=np.array(Image.open(folder/row['panelMask']))>0;v.update({'knownPanelReferenceCoveragePct':100*int(truth.sum())/int(roi.sum()),'knownPanelPredictedCoveragePct':100*int((pred&roi).sum())/int(roi.sum()),'knownPanelAbsoluteErrorPP':100*abs(int((pred&roi).sum())-int(truth.sum()))/int(roi.sum()),'predictedStainPixelsOutsideAuthorPanel':int((pred&~roi).sum())})
        values.append(v)
    days={d:{'n':len(rr:=[r for r in values if r['day']==d]),'coverageMAE_PP':float(np.mean([r['absoluteErrorPP']for r in rr])),'meanDice':float(np.mean([r['dice']for r in rr]))}for d in sorted({r['day']for r in values if r['day']})}
    return {'n':len(values),'meanDice':float(np.mean([r['dice']for r in values])),'meanIoU':float(np.mean([r['iou']for r in values])),'coverageMAE_PP':float(np.mean([r['absoluteErrorPP']for r in values])),'signedBiasPP':float(np.mean([r['errorPP']for r in values])),'medianAbsoluteErrorPP':float(np.median([r['absoluteErrorPP']for r in values])),'p90AbsoluteErrorPP':float(np.percentile([r['absoluteErrorPP']for r in values],90)),'pixelPrecision':tp/(tp+fp)if tp+fp else 0.,'pixelRecall':tp/(tp+fn)if tp+fn else 0.,'macroDayCoverageMAE_PP':float(np.mean([v['coverageMAE_PP']for v in days.values()]))if days else None,'perDay':days,'perImage':values}

def model_for(name,path,input_size=192,threshold=.5):
    m=build(name,False);m.load_state_dict(torch.load(path,map_location='cpu',weights_only=True));m.eval();m.study_input_size=input_size
    return m,name,threshold,hashlib.sha256(Path(path).read_bytes()).hexdigest()

def old_guard(bundle):
    src=read(ROOT/'data/prepared_v2/manifest.json');rows=[r for r in src['records']if r['split']=='val'];sm=metrics([infer_crop(np.array(Image.open(ROOT/'data/prepared_v2'/r['image']).convert('RGB')),bundle)['mask']for r in rows],rows,ROOT/'data/prepared_v2')
    publisher=read(ROOT/'data/screening_v1/manifest.json');pr=[r for r in publisher['records']if r['split']=='val'];counts={'tp':0,'tn':0,'fp':0,'fn':0}
    for r in pr:
        # Publisher manifest paths are recorded relative to the study folder.
        path=ROOT/r['image'];truth=bool(r['label']);pred=bool(infer_crop(np.array(Image.open(path).convert('RGB')),bundle)['mask'].mean()>=.005)
        counts['tp'if truth and pred else'tn'if not truth and not pred else'fn'if truth else'fp']+=1
    ba=.5*(counts['tp']/(counts['tp']+counts['fn'])+counts['tn']/(counts['tn']+counts['fp']))
    return {'sourceValidation':sm,'publisherValidation':{'n':len(pr),'balancedAccuracy':ba,**counts}}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--train-only',action='store_true');args=parser.parse_args()
    torch.set_num_threads(4);torch.set_num_interop_threads(2);RUN.mkdir(parents=True,exist_ok=True)
    protocol=read(ROOT/'soilingnet-protocol.json');info=read(DATA/'manifest.json');rows={s:[r for r in info['records']if r['included']and r['split']==s]for s in ['train','val','test']}
    if (RUN/'results.json').exists():print('Completed run preserved.');return
    lock={'protocolSha256':hashlib.sha256((ROOT/'soilingnet-protocol.json').read_bytes()).hexdigest(),'manifestFingerprint':info['fingerprint'],'counts':{s:len(r)for s,r in rows.items()}}
    if (RUN/'lock.json').exists()and read(RUN/'lock.json')!=lock:raise ValueError('Run protocol changed. Use a new run folder.')
    write(RUN/'lock.json',lock)
    if not (RUN/'baseline-validation.json').exists():
        base=load_bundle();balanced=metrics([infer_crop(np.array(Image.open(DATA/r['image']).convert('RGB')),base)['mask']for r in rows['val']],rows['val']);unet=model_for('unet_resnet34',ROOT/'runs/pilot_v2/unet_resnet34/best.pt',128,.4);raw=metrics([infer_crop(np.array(Image.open(DATA/r['image']).convert('RGB')),unet)['mask']for r in rows['val']],rows['val']);guards=old_guard(base);write(RUN/'baseline-validation.json',{'deployedBalanced':balanced,'rawUnet':raw,'oldGuards':guards});del base,unet
    baseline=read(RUN/'baseline-validation.json');floor=baseline['rawUnet']['meanDice']-.02;candidates=[]
    for name in protocol['models']:
        for seed in protocol['seeds']:
            dest=RUN/(name+'_seed'+str(seed));dest.mkdir(exist_ok=True)
            if (dest/'selection.json').exists():candidates.append(read(dest/'selection.json'));continue
            seed_all(seed);bundle=model_for(name,ROOT/'runs/pilot_v2'/name/'best.pt');model=bundle[0];optimizer=torch.optim.AdamW(model.parameters(),lr=.0001,weight_decay=.0001)
            loader=DataLoader(Pairs(rows['train'],True),batch_size=8,shuffle=True,num_workers=0,generator=torch.Generator().manual_seed(seed))
            best=None;history=[];started=time.time()
            for epoch in range(protocol['epochs']):
                model.train();total=0
                for x,y in loader:
                    optimizer.zero_grad(set_to_none=True);value=loss(model(x),y);value.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.);optimizer.step();total+=value.item()*len(x)
                probs=probabilities(model,rows['val']);choices=[]
                for threshold in THRESHOLDS:
                    measure=metrics([p>=threshold for p in probs],rows['val']);choices.append({'threshold':threshold,'coverageMAE_PP':measure['coverageMAE_PP'],'meanDice':measure['meanDice'],'eligible':measure['meanDice']>=floor})
                valid=[c for c in choices if c['eligible']];current=min(valid,key=lambda c:(c['coverageMAE_PP'],-c['meanDice'],abs(c['threshold']-.5)))if valid else None
                record={'epoch':epoch+1,'loss':total/len(rows['train']),'bestEligibleValidation':current,'thresholds':choices,'seconds':time.time()-started};history.append(record)
                if current is not None and(best is None or(current['coverageMAE_PP'],-current['meanDice'],abs(current['threshold']-.5))<(best['coverageMAE_PP'],-best['meanDice'],abs(best['threshold']-.5))):
                    best={**current,'epoch':epoch+1};torch.save(model.state_dict(),dest/'best.pt')
                write(dest/'history.json',history);print(name,'seed',seed,'epoch',epoch+1,'loss',round(record['loss'],4),'validation',current,'elapsed',round(time.time()-started),flush=True)
            if best is None:raise RuntimeError('No checkpoint passed the predeclared new-validation Dice guard.')
            selected={'model':name,'seed':seed,'checkpoint':str((dest/'best.pt').relative_to(ROOT)).replace('\\','/'),'inputSize':192,**best,'trainingSeconds':time.time()-started,'historyEpochs':len(history),'checkpointSha256':hashlib.sha256((dest/'best.pt').read_bytes()).hexdigest()};write(dest/'selection.json',selected);candidates.append(selected);del model,optimizer,loader
    if not (RUN/'selection.json').exists():
        selected=min(candidates,key=lambda c:(c['coverageMAE_PP'],-c['meanDice'],abs(c['threshold']-.5),c['model'],c['seed']));bundle=model_for(selected['model'],ROOT/selected['checkpoint'],192,selected['threshold']);guards=old_guard(bundle);old=baseline['oldGuards'];checks={'newCoverageGain15Percent':selected['coverageMAE_PP']<=.85*baseline['deployedBalanced']['coverageMAE_PP'],'newDiceGuard':selected['meanDice']>=floor,'sourceDiceGuard':guards['sourceValidation']['meanDice']>=old['sourceValidation']['meanDice']-.03,'sourceAreaGuard':guards['sourceValidation']['coverageMAE_PP']<=old['sourceValidation']['coverageMAE_PP']+.5,'publisherClassGuard':guards['publisherValidation']['balancedAccuracy']>=old['publisherValidation']['balancedAccuracy']-.01};selection={'selected':selected,'candidates':candidates,'guards':guards,'activationChecks':checks,'acceptedForDefault':all(checks.values()),'selectionData':'validation only, frozen before new test predictions','candidateScope':'Dense stain model without the older image-level screening head; publisher-validation guard checks whether removing that head is acceptable.'};write(RUN/'selection.json',selection);del bundle
    if args.train_only:print('VALIDATION_LOCKED. No new test predictions made.',flush=True);return
    selection=read(RUN/'selection.json');results={}
    # All model/checkpoint/threshold/promotion decisions already written above.
    for c in candidates:
        bundle=model_for(c['model'],ROOT/c['checkpoint'],192,c['threshold']);probs=probabilities(bundle[0],rows['test']);results[c['model']+'_seed'+str(c['seed'])]=metrics([p>=c['threshold']for p in probs],rows['test']);del bundle
    base=load_bundle();results['previous_deployed_balanced']=metrics([infer_crop(np.array(Image.open(DATA/r['image']).convert('RGB')),base)['mask']for r in rows['test']],rows['test']);del base
    for name in protocol['models']:
        t=read(ROOT/'runs/pilot_v2'/name/'training.json')['threshold'];bundle=model_for(name,ROOT/'runs/pilot_v2'/name/'best.pt',128,t);results['previous_raw_'+name]=metrics([p>=t for p in probabilities(bundle[0],rows['test'],128)],rows['test']);del bundle
    selected=selection['selected'];key=selected['model']+'_seed'+str(selected['seed']);changes=[b['absoluteErrorPP']-a['absoluteErrorPP']for a,b in zip(results[key]['perImage'],results['previous_deployed_balanced']['perImage'])]
    report={'status':'complete','manifestFingerprint':info['fingerprint'],'protocol':protocol,'selection':selection,'results':results,'selectedKey':key,'pairedMeanCoverageErrorReductionPP':float(np.mean(changes)),'improvedCases':sum(c>0 for c in changes),'worseCases':sum(c<0 for c in changes),'tiedCases':sum(c==0 for c in changes),'scope':info['scope'],'limits':'Capture-day holdout within a shared fixed-camera controlled-deposition setup. Three test days, not independent sites. Prior source test/validation observation disclosed; no new hand annotation.'};write(RUN/'results.json',report);print('REAL_CAMERA_EXTENSION_COMPLETE',key,'MAE',results[key]['coverageMAE_PP'],'previous',results['previous_deployed_balanced']['coverageMAE_PP'],'default promotion',selection['acceptedForDefault'],flush=True)
if __name__=='__main__':main()
