"""Freeze original-photograph splits and binary existing author masks."""
import collections,hashlib,json,re
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from audit_split import signature
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/soilingnet_v1'

def restore_frozen(info):
    restored=0
    for r in info['records']:
        if all((DATA/r[k]).exists()for k in ['image','label','mask','panelMask']):continue
        image=DATA/r['image'];label=DATA/r['label']
        if not image.exists()or not label.exists():raise FileNotFoundError('Run acquire_soilingnet.py before restoring frozen masks.')
        if hashlib.sha256(image.read_bytes()).hexdigest()!=r['imageSha256']or hashlib.sha256(label.read_bytes()).hexdigest()!=r['labelSha256']:raise ValueError('Original SoilingNet bytes differ from the frozen source.')
        a=np.asarray(Image.open(label))[:,:,0]
        for key,binary in [('mask',a>=2),('panelMask',a>=1)]:
            target=DATA/r[key];target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():Image.fromarray(binary.astype('uint8')*255).save(target);restored+=1
    print('Frozen original-mask split unchanged; derived files restored:',restored)

def main():
    path=DATA/'manifest.json'
    if path.exists():restore_frozen(json.loads(path.read_text()));return
    source=json.loads((DATA/'acquisition.json').read_text());old=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());days=old['captureDaySplits'];rows=[]
    for r in source['records']:
        image=Image.open(DATA/r['image']).convert('RGB');label=np.asarray(Image.open(DATA/r['label']))
        if label.ndim!=3 or not np.all(label==label[:,:,:1]):raise ValueError('Ambiguous mask channels')
        label=label[:,:,0]
        if image.size!=(192,192)or label.shape!=(192,192)or not set(np.unique(label)).issubset(range(8)):raise ValueError('Invalid pair geometry/classes')
        mask=label>=2;roi=label>=1;day=re.search(r'^solar_([A-Za-z]{3}_[A-Za-z]{3}_\d+)_',r['id']).group(1)
        for folder in ['masks','panel_masks']:(DATA/folder).mkdir(exist_ok=True)
        key=hashlib.sha256(r['id'].encode()).hexdigest()[:18]
        for folder,binary in [('masks',mask),('panel_masks',roi)]:Image.fromarray(binary.astype('uint8')*255).save(DATA/folder/(key+'.png'))
        exact,phash=signature(DATA/r['image'])
        rows.append({**r,'key':key,'day':day,'split':days.get(day,'train'),'mask':'masks/'+key+'.png','panelMask':'panel_masks/'+key+'.png','width':192,'height':192,'stainFraction':float(mask.mean()),'referencePanelCoveragePct':100*float(mask.sum()/roi.sum()),'panelPixels':int(roi.sum()),'decodedSha256':exact,'perceptualHash63':''.join(str(int(x))for x in phash),'included':True})
    # A perceptual match alone is inadequate on a fixed camera: a clean panel
    # and a panel with a small new deposit can have the same global hash.
    # Confirm candidate pairs using both pixels and existing stain masks.
    rgb64=[np.asarray(Image.open(DATA/r['image']).convert('RGB').resize((64,64)),dtype='float32')for r in rows]
    binary=[np.asarray(Image.open(DATA/r['mask']))>0 for r in rows]
    parent=list(range(len(rows)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    close=[]
    for i,a in enumerate(rows):
        for j,b in enumerate(rows[:i]):
            distance=sum(x!=y for x,y in zip(a['perceptualHash63'],b['perceptualHash63']))
            if a['decodedSha256']==b['decodedSha256']or distance<=4:
                union=int((binary[i]|binary[j]).sum());mask_iou=float((binary[i]&binary[j]).sum()/union)if union else 1.
                mae=float(np.abs(rgb64[i]-rgb64[j]).mean());confirmed=a['decodedSha256']==b['decodedSha256']or(mae<=4 and mask_iou>=.95)
                if confirmed:parent[find(i)]=find(j)
                close.append({'a':a['key'],'b':b['key'],'hamming63':distance,'rgb64MAE255':mae,'referenceMaskIoU':mask_iou,'confirmed':confirmed,'crossSplit':a['split']!=b['split']})
    groups=collections.defaultdict(list)
    for i in range(len(rows)):groups[find(i)].append(i)
    priority={'train':0,'val':1,'test':2};removed=[]
    for group in groups.values():
        keep=max((rows[i]['split']for i in group),key=priority.get)
        for i in group:
            if rows[i]['split']!=keep:rows[i]['included']=False;rows[i]['exclusion']='Connected exact/very-close component retained in '+keep;removed.append(rows[i]['key'])
    oldfamilies={r['family']:r['split']for r in old['records']}
    audit={'nearPairRule':'Exact decoded image OR full-frame DCT hamming <=4 AND RGB64 MAE <=4/255 AND existing stain-mask IoU >=0.95. Connected components; remove lower-priority cross-split members before inference. Similar fixed-camera backgrounds alone are not duplicates.','closePairs':close,'excludedKeys':removed,'exactOriginalFilenameOverlap':dict(collections.Counter(oldfamilies[r['id']]for r in rows if r['id']in oldfamilies)),'oldTrainingDayOverlapInValOrTest':[r['key']for r in rows if r['included']and r['split']in ['val','test']and days.get(r['day'])=='train']}
    assert not audit['oldTrainingDayOverlapInValOrTest']
    info={'date':'2026-12-13','source':source['source'],'commit':source['commit'],'originalPairs':len(rows),'counts':dict(collections.Counter(r['split']for r in rows if r['included'])),'dayCounts':dict(collections.Counter(r['day']for r in rows if r['included'])),'labelRule':'class >=2 stain; class >=1 panel ROI. All original RGB label channels identical.','areaScope':'Primary visible stained fraction of full 192x192 photograph; author-panel-ROI fraction separately identified as known-denominator diagnostic.','scope':source['scope'],'rights':source['rights'],'audit':audit,'records':rows}
    info['fingerprint']=hashlib.sha256(json.dumps(info,sort_keys=True).encode()).hexdigest();path.write_text(json.dumps(info,indent=2),encoding='utf-8')
    selected=[r for r in rows if r['included']and r['split']=='train'];selected=sorted(selected,key=lambda r:r['stainFraction']);selected=[selected[round(i*(len(selected)-1)/11)]for i in range(12)]
    canvas=Image.new('RGB',(576*3,218*4),'white');draw=ImageDraw.Draw(canvas)
    for i,r in enumerate(selected):
        x=(i%3)*576;y=(i//3)*218;im=Image.open(DATA/r['image']).convert('RGB');mask=np.array(Image.open(DATA/r['mask']))>0;overlay=np.array(im).copy();overlay[mask]=(.4*overlay[mask]+.6*np.array([245,85,55])).astype('uint8');canvas.paste(im,(x,y+24));canvas.paste(Image.fromarray(mask.astype('uint8')*255).convert('RGB'),(x+192,y+24));canvas.paste(Image.fromarray(overlay),(x+384,y+24));draw.text((x+3,y+5),r['day']+' | stain '+str(round(100*r['stainFraction'],2))+'%',fill='black')
    canvas.save(ROOT.parent/'tmp/soilingnet-training-mask-audit.jpg');print(json.dumps({k:v for k,v in info.items()if k not in ['records','audit']},indent=2));print('Conservative exclusions:',len(removed),'original filename overlaps:',audit['exactOriginalFilenameOverlap'])
if __name__=='__main__':main()
