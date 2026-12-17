"""Real UAV area-aware fine tuning with grouped, native-mask validation/test."""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ['TORCH_HOME']=str(ROOT/'.cache/torch');os.environ['HF_HOME']=str(ROOT/'.cache/huggingface')
os.environ['OMP_NUM_THREADS']='4';os.environ['MKL_NUM_THREADS']='4'
import argparse,hashlib,json,random,time
import numpy as np
from PIL import Image
import torch
from torch.utils.data import Dataset,DataLoader
from models import build
from benchmark import loss
from predict import infer_crop,load_bundle
from train_soilingnet import tensor,seed_all,metrics as base_metrics,old_guard
DATA=ROOT/'data/desolar_v1';RUN=ROOT/'runs/desolar_v1'

def read(p):return json.loads(Path(p).read_text())
def write(p,value):Path(p).write_text(json.dumps(value,indent=2),encoding='utf-8')
def model_bundle(name,checkpoint,threshold=.5,size=192):
    m=build(name,False);m.load_state_dict(torch.load(checkpoint,weights_only=True,map_location='cpu'));m.eval();m.study_input_size=size
    return m,name,threshold,hashlib.sha256(Path(checkpoint).read_bytes()).hexdigest()

def measures(masks,rows):
    result=base_metrics(masks,rows,DATA)
    for r,v in zip(rows,result['perImage']):v.update({'category':r['category'],'group':r['group']})
    categories={c:base_metrics([p for p,r in zip(masks,rows)if r['category']==c],[r for r in rows if r['category']==c],DATA)for c in sorted({r['category']for r in rows})}
    result['perCategory']={c:{k:v for k,v in d.items()if k not in ['perImage','perDay']}for c,d in categories.items()}
    result['categoryMacroFrameWeightedCoverageMAE_PP']=float(np.mean([d['coverageMAE_PP']for d in categories.values()]))
    for c,d in result['perCategory'].items():
        vv=[v for v in result['perImage']if v['category']==c];gg={g:[v for v in vv if v['group']==g]for g in {v['group']for v in vv}}
        d['similarityGroups']=len(gg);d['groupMacroCoverageMAE_PP']=float(np.mean([np.mean([v['absoluteErrorPP']for v in rr])for rr in gg.values()]));d['groupMacroDice']=float(np.mean([np.mean([v['dice']for v in rr])for rr in gg.values()]))
    result['categoryMacroCoverageMAE_PP']=float(np.mean([d['groupMacroCoverageMAE_PP']for d in result['perCategory'].values()]));result['categoryMacroDice']=float(np.mean([d['groupMacroDice']for d in result['perCategory'].values()]))
    result['primaryWeighting']='Equal category weight, then equal similarity-component weight within category; frame-weighted metrics retained separately.'
    result['testOrValidationGroups']=len({r['group']for r in rows});positive=[v for v in result['perImage']if v['referenceStainedPixels']>0];clean=[v for v in result['perImage']if not v['referenceStainedPixels']]
    result['positiveReferenceOnly']={'n':len(positive),'coverageMAE_PP':float(np.mean([v['absoluteErrorPP']for v in positive]))if positive else None,'meanDice':float(np.mean([v['dice']for v in positive]))if positive else None};result['cleanReferenceOnly']={'n':len(clean),'meanFalseCoveragePct':float(np.mean([v['coveragePct']for v in clean]))if clean else None}
    return result

class MixedPairs(Dataset):
    def __init__(self,rows,aux):
        self.items=[];groups={}
        for folder,rr in [(DATA,rows)]+aux:
            for r in rr:
                x=np.array(Image.open(folder/r['image']).convert('RGB').resize((192,192),Image.Resampling.BILINEAR));y=np.array(Image.open(folder/r['mask']).convert('L').resize((192,192),Image.Resampling.NEAREST))>0
                group=str(folder)+'/'+(r['group']if folder==DATA else r['id']);groups.setdefault(group,[]).append(len(self.items));self.items.append((x,y))
        self.groups=list(groups.values())
    def __len__(self):return len(self.groups)
    def __getitem__(self,i):
        x,y=self.items[random.choice(self.groups[i])];x=x.copy();y=y.copy()
        if random.random()<.5:x=x[:,::-1];y=y[:,::-1]
        if random.random()<.5:x=x[::-1];y=y[::-1]
        k=random.randrange(4);x=np.rot90(x,k);y=np.rot90(y,k);x=np.clip(x.astype('float32')*random.uniform(.9,1.1),0,255).astype('uint8')
        return tensor(x),torch.from_numpy(y.astype('float32')[None].copy())

def probabilities(model,rows,size=192):
    model.eval();out=[]
    with torch.inference_mode():
        for start in range(0,len(rows),8):
            batch=rows[start:start+8];x=torch.stack([tensor(np.array(Image.open(DATA/r['image']).convert('RGB').resize((size,size),Image.Resampling.BILINEAR)))for r in batch]);pp=model(x).sigmoid()[:,0].numpy()
            out.extend([np.array(Image.fromarray(p).resize((r['width'],r['height']),Image.Resampling.BILINEAR))for p,r in zip(pp,batch)])
    return out

def auxiliary():
    soil=read(ROOT/'data/soilingnet_v1/manifest.json');old=read(ROOT/'data/prepared_v2/manifest.json')
    return [(ROOT/'data/soilingnet_v1',[r for r in soil['records']if r['included']and r['split']=='train']),(ROOT/'data/prepared_v2',[r for r in old['records']if r['split']=='train'and r['kind']=='source_camera_candidate'])]

def rank(c):return(not c['eligible'],c['categoryMacroCoverageMAE_PP']if c['eligible']else-c['categoryMacroDice'],-c['categoryMacroDice']if c['eligible']else c['categoryMacroCoverageMAE_PP'],abs(c['threshold']-.5))

def bootstrap(result,seed=4326):
    groups={g:[v for v in result['perImage']if v['group']==g]for g in sorted({v['group']for v in result['perImage']})};keys=list(groups)
    bycat={c:[float(np.mean([v['absoluteErrorPP']for v in rr]))for rr in groups.values()if rr[0]['category']==c]for c in {v['category']for v in result['perImage']}}
    if len(keys)<10 or min(map(len,bycat.values()))<3:return {'status':'not_estimated','groups':len(keys),'groupsByCategory':{c:len(v)for c,v in bycat.items()},'reason':'Fewer than ten total or three per-category components; no precise macro interval claim.'}
    rng=np.random.default_rng(seed);values=[]
    for _ in range(2000):
        values.append(np.mean([np.mean(np.array(v)[rng.integers(0,len(v),len(v))])for v in bycat.values()]))
    return {'status':'descriptive_cluster_bootstrap','statistic':'category-macro group-balanced coverage MAE','groups':len(keys),'groupsByCategory':{c:len(v)for c,v in bycat.items()},'percentile95':np.percentile(values,[2.5,97.5]).tolist(),'resamples':2000,'interpretation':'Resamples approximate similarity components within category, not verified independent flights/sites. Residual configuration correlation can make this optimistic.'}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--train-only',action='store_true');args=parser.parse_args();torch.set_num_threads(4);torch.set_num_interop_threads(2);RUN.mkdir(exist_ok=True)
    protocol=read(ROOT/'desolar-protocol.json');info=read(DATA/'manifest.json');rows={s:[r for r in info['records']if r['included']and r['split']==s]for s in ['train','val','test']}
    if not all(rows.values()):raise ValueError('Data audit did not yield usable train/validation/test groups.')
    lock={'protocolSha256':hashlib.sha256((ROOT/'desolar-protocol.json').read_bytes()).hexdigest(),'manifestFingerprint':info['fingerprint'],'counts':{s:len(rr)for s,rr in rows.items()}}
    if (RUN/'lock.json').exists()and read(RUN/'lock.json')!=lock:raise ValueError('Frozen protocol differs; choose a new run folder.')
    write(RUN/'lock.json',lock)
    if (RUN/'results.json').exists():print('Completed UAV experiment preserved.');return
    if not (RUN/'baseline-validation.json').exists():
        baseline={};base=load_bundle();baseline['previous_deployed_balanced']=measures([infer_crop(np.array(Image.open(DATA/r['image']).convert('RGB')),base)['mask']for r in rows['val']],rows['val']);del base
        for name in protocol['models']:
            threshold=read(ROOT/'runs/pilot_v2'/name/'training.json')['threshold'];bundle=model_bundle(name,ROOT/'runs/pilot_v2'/name/'best.pt',threshold,128);baseline['previous_raw_'+name]=measures([p>=threshold for p in probabilities(bundle[0],rows['val'],128)],rows['val']);del bundle
        baseline['oldGuards']=read(ROOT/'runs/soilingnet_v1/baseline-validation.json')['oldGuards'];write(RUN/'baseline-validation.json',baseline);print('UAV BASELINE VALIDATION',baseline['previous_deployed_balanced']['categoryMacroCoverageMAE_PP'],flush=True)
    baseline=read(RUN/'baseline-validation.json');floor=max(.6,baseline['previous_raw_unet_resnet34']['categoryMacroDice']-.02);candidates=[];aux=auxiliary();training=MixedPairs(rows['train'],aux)
    write(RUN/'training-data.json',{'targetTrain':len(rows['train']),'targetGroups':len({r['group']for r in rows['train']}),'auxiliary':[{'folder':str(p.relative_to(ROOT)).replace('\\','/'),'n':len(rr)}for p,rr in aux],'totalAvailablePairs':len(training.items),'groupBalancedSamplesPerEpoch':len(training),'validationDiceFloor':floor})
    for name in protocol['models']:
        for objective in protocol['objectives']:
            key=name+'_'+objective;dest=RUN/key;dest.mkdir(exist_ok=True)
            if (dest/'selection.json').exists():candidates.append(read(dest/'selection.json'));continue
            seed_all(protocol['seed']);model=model_bundle(name,ROOT/'runs/pilot_v2'/name/'best.pt')[0];optimizer=torch.optim.AdamW(model.parameters(),lr=.0001,weight_decay=.0001);loader=DataLoader(training,batch_size=8,shuffle=True,num_workers=0,generator=torch.Generator().manual_seed(protocol['seed']));best=None;history=[];started=time.time()
            for epoch in range(protocol['epochs']):
                frozen=epoch<protocol['frozenEncoderEpochs']
                for p in model.encoder.parameters():p.requires_grad=not frozen
                model.train()
                if frozen:model.encoder.eval()
                total=0
                for x,y in loader:
                    optimizer.zero_grad(set_to_none=True);logits=model(x);value=loss(logits,y)
                    if objective=='bce_dice_area':value=value+torch.abs(logits.sigmoid().mean((1,2,3))-y.mean((1,2,3))).mean()
                    value.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.);optimizer.step();total+=value.item()*len(x)
                probs=probabilities(model,rows['val']);choices=[]
                for threshold in protocol['thresholds']:
                    score=measures([p>=threshold for p in probs],rows['val']);choices.append({'threshold':threshold,'categoryMacroCoverageMAE_PP':score['categoryMacroCoverageMAE_PP'],'categoryMacroDice':score['categoryMacroDice'],'coverageMAE_PP':score['coverageMAE_PP'],'meanDice':score['meanDice'],'eligible':score['categoryMacroDice']>=floor})
                current=min(choices,key=rank);epoch_record={'epoch':epoch+1,'encoderFrozen':frozen,'loss':total/len(training),'bestValidation':current,'thresholds':choices,'seconds':time.time()-started};history.append(epoch_record)
                if best is None or rank(current)<rank(best):best={**current,'epoch':epoch+1};torch.save(model.state_dict(),dest/'best.pt')
                write(dest/'history.json',history);print(key,'epoch',epoch+1,'validation',current,'seconds',round(time.time()-started),flush=True)
            selected={'key':key,'model':name,'objective':objective,'seed':protocol['seed'],'inputSize':192,'checkpoint':str((dest/'best.pt').relative_to(ROOT)).replace('\\','/'),'checkpointSha256':hashlib.sha256((dest/'best.pt').read_bytes()).hexdigest(),'trainingSeconds':time.time()-started,**best};write(dest/'selection.json',selected);candidates.append(selected);del model,optimizer,loader
    if not (RUN/'selection.json').exists():
        eligible=[c for c in candidates if c['eligible']];selected=min(eligible,key=lambda c:(rank(c),c['key']))if eligible else None;guards=None;checks={}
        if selected:
            bundle=model_bundle(selected['model'],ROOT/selected['checkpoint'],selected['threshold']);guards=old_guard(bundle);old=baseline['oldGuards'];checks={'targetCoverageGain15Percent':selected['categoryMacroCoverageMAE_PP']<=.85*baseline['previous_deployed_balanced']['categoryMacroCoverageMAE_PP'],'targetDiceGuard':selected['categoryMacroDice']>=floor,'sourceDiceGuard':guards['sourceValidation']['meanDice']>=old['sourceValidation']['meanDice']-.03,'sourceAreaGuard':guards['sourceValidation']['coverageMAE_PP']<=old['sourceValidation']['coverageMAE_PP']+.5,'publisherClassGuard':guards['publisherValidation']['balancedAccuracy']>=old['publisherValidation']['balancedAccuracy']-.01};del bundle
        selection={'selected':selected,'candidates':candidates,'activationChecks':checks,'oldGuards':guards,'acceptedForDefault':bool(selected)and all(checks.values()),'targetResearchProfileEligible':bool(selected),'selectionData':'All choices and guards use validation only, frozen before target test predictions.'};write(RUN/'selection.json',selection);print('UAV_VALIDATION_LOCKED',selected and selected['key'],'default promotion',selection['acceptedForDefault'],flush=True)
    if args.train_only:return
    selection=read(RUN/'selection.json');results={}
    for c in candidates:
        bundle=model_bundle(c['model'],ROOT/c['checkpoint'],c['threshold']);result=measures([p>=c['threshold']for p in probabilities(bundle[0],rows['test'])],rows['test']);result['coverageMAE_clusterBootstrap']=bootstrap(result);results[c['key']]=result;del bundle
    base=load_bundle();results['previous_deployed_balanced']=measures([infer_crop(np.array(Image.open(DATA/r['image']).convert('RGB')),base)['mask']for r in rows['test']],rows['test']);del base
    for name in protocol['models']:
        threshold=read(ROOT/'runs/pilot_v2'/name/'training.json')['threshold'];bundle=model_bundle(name,ROOT/'runs/pilot_v2'/name/'best.pt',threshold,128);results['previous_raw_'+name]=measures([p>=threshold for p in probabilities(bundle[0],rows['test'],128)],rows['test']);del bundle
    selected=selection['selected'];key=selected['key']if selected else None;report={'status':'complete','protocol':protocol,'manifestFingerprint':info['fingerprint'],'counts':lock['counts'],'selection':selection,'selectedKey':key,'results':results,'scope':info['areaScope'],'limits':info['limits']};write(RUN/'results.json',report);print('UAV_EXTENSION_COMPLETE',key,results[key]['categoryMacroCoverageMAE_PP']if key else'No eligible candidate',flush=True)
if __name__=='__main__':main()
