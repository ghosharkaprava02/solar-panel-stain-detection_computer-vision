"""Build a small frozen, family/day-separated pixel benchmark without annotation."""
import hashlib,io,json,re,zipfile,collections,random
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent
PATTERN=re.compile(r'^(?P<prefix>panel\d+_)?(?P<base>solar_.+?_L_[-+eE\d.]+_I_[-+eE\d.]+)(?:_(?P<aug>\d+))?\.jpg$')
def main():
    dest=ROOT/'data/prepared_v2';dest.mkdir(parents=True,exist_ok=True)
    if (dest/'manifest.json').exists():print('Frozen manifest exists; not changing its split.');return
    with zipfile.ZipFile(ROOT/'data/raw/Translucent_Dataset.zip') as z:
        files=set(z.namelist());names=sorted(n for n in files if '/Image/' in n and n.endswith('.jpg'))
        families=collections.defaultdict(list)
        for name in names:
            m=PATTERN.fullmatch(Path(name).name)
            if not m:raise ValueError(name)
            if name.replace('/Image/','/Mask/') not in files:raise ValueError('Missing mask '+name)
            families[m['base']].append((name,m['prefix'] or '',m['aug']))
        days=sorted(set(re.search(r'solar_([A-Za-z]{3}_[A-Za-z]{3}_\d{1,2})_',f).group(1) for f in families))
        random.Random(42).shuffle(days)
        if len(days)<3:raise ValueError('Need at least three capture-day groups.')
        # Split capture days before selecting any generated variants or source photos.
        day_counts=collections.Counter(re.search(r'solar_([A-Za-z]{3}_[A-Za-z]{3}_\d{1,2})_',f).group(1) for f in families)
        assignment={d:'train' for d in days}; remaining=list(days)
        for target in ['test','val']:
            count=0
            while count<13:
                day=remaining.pop(0);assignment[day]=target;count+=day_counts[day]
        rows=[];sizes=collections.Counter();sampled=[]
        for base,variants in sorted(families.items()):
            day=re.search(r'solar_([A-Za-z]{3}_[A-Za-z]{3}_\d{1,2})_',base).group(1);split=assignment[day]
            source=[v for v in variants if not v[1] and v[2] is None]
            if len(source)!=1:raise ValueError('Expected one source-camera candidate per family.')
            selected=source[:]
            if split=='train':
                # Deterministic generated examples cover all backgrounds without hundreds
                # of correlated variants overwhelming each original source family.
                for prefix in sorted(set(v[1] for v in variants if v[1])):
                    options=sorted(v for v in variants if v[1]==prefix)
                    selected.append(options[0]);selected.append(options[len(options)//2])
            for name,prefix,aug in selected:
                im=Image.open(io.BytesIO(z.read(name))).convert('RGB')
                rawmask=Image.open(io.BytesIO(z.read(name.replace('/Image/','/Mask/')))).convert('L')
                if im.size!=rawmask.size:raise ValueError('Image/mask geometry mismatch.')
                sizes[str(im.size)]+=1;mask=(np.asarray(rawmask)>=128).astype('uint8')*255
                key=hashlib.sha256(name.encode()).hexdigest()[:18]
                for folder in ['images','masks']:(dest/folder).mkdir(exist_ok=True)
                im.save(dest/'images'/f'{key}.png');Image.fromarray(mask).save(dest/'masks'/f'{key}.png')
                row={'id':key,'family':base,'day':day,'split':split,'kind':'generated' if prefix else 'source_camera_candidate',
                     'image':f'images/{key}.png','mask':f'masks/{key}.png','sourceImage':name,
                     'imageSha256':hashlib.sha256(z.read(name)).hexdigest(),'maskSha256':hashlib.sha256(mask.tobytes()).hexdigest(),
                     'width':im.width,'height':im.height,'stainFraction':float((mask>0).mean())}
                rows.append(row)
                if len(sampled)<12:sampled.append(row)
    for key in ['family','day','imageSha256']:
        groups=collections.defaultdict(set)
        for r in rows:groups[r[key]].add(r['split'])
        if any(len(v)>1 for v in groups.values()):raise ValueError(f'{key} crosses splits.')
    info={'schemaVersion':1,'seed':42,'captureDaySplits':assignment,'records':rows,
        'counts':dict(collections.Counter(r['split'] for r in rows)), 'familyCounts':dict(collections.Counter(assignment[re.search(r'solar_([A-Za-z]{3}_[A-Za-z]{3}_\d{1,2})_',f).group(1)] for f in families)),
        'resolutionCounts':dict(sizes),'maskRule':'Authors supplied JPEG mask >=128. Interpolation nearest-neighbour for training. White pixels are stain.',
        'scope':'Pilot. Source-camera subset is identified by filename and inspected appearance, not verified against original camera files. It is not the authors independent 100-image external test set.',
        'areaScope':'Mask fraction of the supplied cropped image. No independently annotated glass mask, metric geometry, or validated economic cleaning threshold.',
        'negativeScope':'No confirmed clean negative source photos. Clean specificity/classification accuracy is not estimable from this pilot.',
        'source':'https://translucentdata.github.io/Tanslucentdata.github.io/'}
    info['fingerprint']=hashlib.sha256(json.dumps(info,sort_keys=True).encode()).hexdigest()
    (dest/'manifest.json').write_text(json.dumps(info,indent=2))
    print(json.dumps({k:v for k,v in info.items() if k!='records'},indent=2))
if __name__=='__main__':main()

