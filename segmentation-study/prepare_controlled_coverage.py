"""Frozen, background-separated rendered-support benchmark on public photographs.

The photographed backgrounds are real. Stains/masks are simulated, and the base
cleanliness is a weak publisher label. Never call this natural stain-mask truth.
"""
import json,hashlib,random
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageOps
from acquire_adaptation import signature,close
ROOT=Path(__file__).resolve().parent;DEST=ROOT/'data/controlled_coverage_v1'

def render(background,fraction,style,seed):
    rng=np.random.default_rng(seed);h,w=background.shape[:2]
    if fraction==0:return background.copy(),np.zeros((h,w),dtype='uint8')
    if style=='diffuse':
        score=cv2.resize(rng.random((6,6)).astype('float32'),(w,h),interpolation=cv2.INTER_CUBIC);score=cv2.GaussianBlur(score,(0,0),4)
    else:
        score=np.zeros((h,w),dtype='float32');yy,xx=np.mgrid[:h,:w]
        for _ in range(12):
            x,y=rng.uniform(0,w),rng.uniform(0,h);rx,ry=rng.uniform(5,45,2)
            score=np.maximum(score,np.exp(-((xx-x)**2/rx**2+(yy-y)**2/ry**2)).astype('float32'))
    count=round(fraction*h*w);flat=np.zeros(h*w,dtype='uint8');flat[np.argpartition(score.ravel(),-count)[-count:]]=1;mask=flat.reshape(h,w)
    colour=np.array([rng.uniform(155,210),rng.uniform(135,190),rng.uniform(95,165)])if style=='diffuse'else np.array([rng.uniform(180,240),rng.uniform(170,225),rng.uniform(145,210)])
    alpha=mask.astype('float32')*(rng.uniform(.18,.45)if style=='diffuse'else rng.uniform(.78,1.))
    rgb=np.clip(background*(1-alpha[...,None])+colour*alpha[...,None],0,255).astype('uint8')
    return rgb,mask

def main():
    DEST.mkdir(parents=True,exist_ok=True);path=DEST/'manifest.json'
    if path.exists():
        d=json.loads(path.read_text());lookup={r['source']:r for rows in d['backgroundGroups'].values()for r in rows};restored=0
        for row in d['records']:
            if (DEST/row['image']).exists()and(DEST/row['mask']).exists():continue
            source=ROOT/lookup[row['backgroundSource']]['image']
            if not source.exists():raise RuntimeError('Run restore_frozen_data.py first to restore public background photographs.')
            raw=np.asarray(ImageOps.exif_transpose(Image.open(source)).convert('RGB').resize((256,256),Image.Resampling.BILINEAR));im,mask=render(raw,row['coveragePct']/100,row['style'],row['seed'])
            if abs(100*float(mask.mean())-row['coveragePct'])>1e-10:raise RuntimeError('Rendered support changed.')
            for name in ['images','masks']:(DEST/name).mkdir(exist_ok=True)
            Image.fromarray(im).save(DEST/row['image']);Image.fromarray(mask*255).save(DEST/row['mask']);restored+=1
        print('Frozen controlled split retained; missing composites restored:',restored);return
    protocol=json.loads((ROOT/'coverage-validation-protocol.json').read_text())['controlledPhotographs'];data=json.loads((ROOT/'data/screening_v1/manifest.json').read_text());source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text())
    prior=[signature((ROOT/'data/prepared_v2'/r['image']).read_bytes())for r in source['records']if r['kind']=='source_camera_candidate'];groups={};excluded=[]
    # Preserve publisher partitions, freeze before inspecting any model output.
    for split in ['test','val','train']:
        candidates=sorted([r for r in data['records']if r['split']==split and r['label']==0],key=lambda r:r['source']);random.Random(protocol['seed']+len(split)).shuffle(candidates);selected=[]
        for row in candidates:
            im=np.asarray(ImageOps.exif_transpose(Image.open(ROOT/row['image'])).convert('RGB'))
            if np.std(im.astype('float32'),axis=(0,1)).mean()<10:continue
            sig=signature((ROOT/row['image']).read_bytes())
            if any(close(sig,old)for old in prior):excluded.append(row['source']);continue
            prior.append(sig);selected.append(row)
            if len(selected)==protocol['backgrounds'][split]:break
        if len(selected)!=protocol['backgrounds'][split]:raise RuntimeError('Insufficient distinct public backgrounds.')
        groups[split]=selected
    records=[]
    for split,rows in groups.items():
        for row in rows:
            raw=np.asarray(ImageOps.exif_transpose(Image.open(ROOT/row['image'])).convert('RGB').resize((256,256),Image.Resampling.BILINEAR))
            for fraction in [0]+protocol['coverageTargets']:
                for style in (['clean']if fraction==0 else protocol['styles']):
                    for variant in range(1 if fraction==0 else protocol['variantsPerCombination']):
                        key=hashlib.sha256(f"{protocol['seed']}|{row['source']}|{fraction}|{style}|{variant}".encode()).hexdigest();im,mask=render(raw,fraction,style,int(key[:8],16))
                        (DEST/'images').mkdir(exist_ok=True);(DEST/'masks').mkdir(exist_ok=True);image='images/'+key[:18]+'.png';target='masks/'+key[:18]+'.png';Image.fromarray(im).save(DEST/image);Image.fromarray(mask*255).save(DEST/target)
                        records.append({'id':key[:18],'split':split,'backgroundSource':row['source'],'backgroundSha256':row['sha256'],'image':image,'mask':target,'coveragePct':100*float(mask.mean()),'style':style,'seed':int(key[:8],16),'width':256,'height':256})
    d={'protocol':protocol,'records':records,'backgroundGroups':groups,'excludedNearMatches':excluded,'counts':{s:sum(r['split']==s for r in records)for s in groups},'scope':'Semi-synthetic digitally added support on real publisher-clean images. Not natural-soiling or physically calibrated panel-area validation; existing publisher class-test history disclosed.'}
    d['fingerprint']=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest();path.write_text(json.dumps(d,indent=2),encoding='utf-8');print('Controlled benchmark frozen',d['counts'],d['fingerprint'])
if __name__=='__main__':main()
