"""Existing author masks -> complete-label panel crops and audited split groups.

Use the five type-specific releases: their panel/obstruction IDs are explicit.
The Multi_Model folder is NOT assumed to have the same indexing or used twice.
"""
import collections,hashlib,io,json,random,zipfile
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/desolar_v1'
CATEGORIES=['Dirt','Droppings','Branch','Leaves','Paper']

def largest_valid_rectangle(valid):
    """Largest centred, aspect-preserving all-valid rectangle (not global max).

    Integral-image queries avoid a Python loop over millions of image pixels.
    Only the author validity mask is used, never stain presence or predictions.
    """
    h,w=valid.shape;integral=cv2.integral((~valid).astype('uint8'))
    def rectangle(scale):
        width=max(1,w*scale//10000);height=max(1,h*scale//10000);left=(w-width)//2;top=(h-height)//2
        return left,top,left+width,top+height
    def usable(rect):
        l,t,r,b=rect;return integral[b,r]-integral[t,r]-integral[b,l]+integral[t,l]==0
    if not usable(rectangle(0)):return(0,0,0,0)
    lo,hi=0,10000
    while lo<hi:
        mid=(lo+hi+1)//2
        if usable(rectangle(mid)):lo=mid
        else:hi=mid-1
    return rectangle(lo)

def phash(rgb):
    gray=cv2.cvtColor(cv2.resize(rgb,(32,32)),cv2.COLOR_RGB2GRAY).astype('float32');dct=cv2.dct(gray)[:8,:8].ravel()[1:];return int(''.join(str(int(x))for x in dct>np.median(dct)),2)

def restore_frozen(info):
    missing=[r for r in info['records']if not(DATA/r['image']).exists()or not(DATA/r['mask']).exists()]
    if not missing:print('Frozen De-Solar split unchanged; all derived files present.');return
    path=DATA/'solarPV.zip'
    if not path.exists():raise FileNotFoundError('Run acquire_desolar.py before restoring frozen crops.')
    with path.open('rb')as handle:sha=hashlib.file_digest(handle,'sha256').hexdigest()
    if sha!=info['source']['sha256']:raise ValueError('Original UAV archive differs from the frozen source.')
    with zipfile.ZipFile(path)as archive:
        for r in missing:
            image_bytes=archive.read(r['sourceImage']);label_bytes=archive.read(r['sourceMask'])
            if hashlib.sha256(image_bytes).hexdigest()!=r['sourceImageSha256']or hashlib.sha256(label_bytes).hexdigest()!=r['sourceMaskSha256']:raise ValueError('Frozen original pair checksum mismatch.')
            im=np.asarray(Image.open(io.BytesIO(image_bytes)).convert('RGB'));label=np.asarray(Image.open(io.BytesIO(label_bytes)));l,t,right,b=r['validRectangle'];rgb=im[t:b,l:right];binary=label[t:b,l:right]==r['positiveClassId']
            if (right-l,b-t)!=(r['width'],r['height'])or np.any(label[t:b,l:right]==255):raise ValueError('Frozen crop geometry changed.')
            for key,a in [('image',rgb),('mask',binary.astype('uint8')*255)]:
                target=DATA/r[key];target.parent.mkdir(parents=True,exist_ok=True)
                if not target.exists():Image.fromarray(a).save(target)
    print('Frozen UAV split unchanged; restored paired crops:',len(missing))

def main():
    output=DATA/'manifest.json'
    if output.exists():restore_frozen(json.loads(output.read_text()));return
    rows=[];signatures=[];maskbits=[]
    for folder in ['images','masks']:(DATA/folder).mkdir(exist_ok=True)
    with zipfile.ZipFile(DATA/'solarPV.zip')as z:
        names=set(z.namelist())
        for category in CATEGORIES:
            positive=1 if category in ['Leaves','Paper']else 2;panel=0 if category in ['Leaves','Paper']else 1
            for source_split in ['train','test']:
                prefix=f'solarPV/{category}/{source_split}_imgs/'
                for name in sorted(n for n in names if n.startswith(prefix)and n.endswith('.png')):
                    label_name=name.replace('_imgs/','_gt/').removesuffix('.png')+'_Mask.png';image_bytes=z.read(name);label_bytes=z.read(label_name);im=Image.open(io.BytesIO(image_bytes)).convert('RGB');label=np.array(Image.open(io.BytesIO(label_bytes)))
                    if label.ndim!=2 or label.shape!=(im.height,im.width)or not set(np.unique(label)).issubset({panel,positive,255}):raise ValueError('Invalid mask geometry/class '+name)
                    valid=label!=255;rect=largest_valid_rectangle(valid);left,top,right,bottom=rect
                    if right-left<16 or bottom-top<16:raise ValueError('No usable fully labelled panel region '+name)
                    rgb=np.array(im)[top:bottom,left:right];binary=label[top:bottom,left:right]==positive
                    assert valid[top:bottom,left:right].all()
                    key=hashlib.sha256(name.encode()).hexdigest()[:18];image=DATA/'images'/(key+'.png');mask=DATA/'masks'/(key+'.png');Image.fromarray(rgb).save(image);Image.fromarray(binary.astype('uint8')*255).save(mask)
                    normalized=cv2.resize(binary.astype('uint8'),(32,64),interpolation=cv2.INTER_NEAREST)>0;bits=int.from_bytes(np.packbits(normalized).tobytes(),'big');signature=phash(rgb)
                    row={'id':key,'key':key,'category':category,'publisherSplit':source_split,'sourceImage':name,'sourceMask':label_name,'sourceImageSha256':hashlib.sha256(image_bytes).hexdigest(),'sourceMaskSha256':hashlib.sha256(label_bytes).hexdigest(),'image':'images/'+key+'.png','mask':'masks/'+key+'.png','width':right-left,'height':bottom-top,'nativeSize':[im.width,im.height],'validRectangle':list(rect),'retainedImageFraction':rgb.shape[0]*rgb.shape[1]/label.size,'retainedStainFraction':float(binary.sum()/max(1,int((label==positive).sum()))),'stainFraction':float(binary.mean()),'sourceStainPixels':int((label==positive).sum()),'sourceValidPixels':int(valid.sum()),'positiveClassId':positive,'panelClassId':panel,'decodedImageSha256':hashlib.sha256(str(rgb.shape).encode()+rgb.tobytes()).hexdigest(),'phash63':format(signature,'016x'),'included':True}
                    rows.append(row);signatures.append(signature);maskbits.append(bits)
            print('Prepared category',category,flush=True)
    parent=list(range(len(rows)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    exact=collections.defaultdict(list)
    for i,r in enumerate(rows):exact[r['decodedImageSha256']].append(i)
    edges=[]
    for group in exact.values():
        for i in group[1:]:parent[find(i)]=find(group[0]);edges.append({'a':rows[i]['id'],'b':rows[group[0]]['id'],'reason':'exact decoded crop'})
    for category in CATEGORIES:
        indices=[i for i,r in enumerate(rows)if r['category']==category]
        for k,i in enumerate(indices):
            for j in indices[:k]:
                distance=(signatures[i]^signatures[j]).bit_count()
                if distance>8:continue
                union=(maskbits[i]|maskbits[j]).bit_count();iou=(maskbits[i]&maskbits[j]).bit_count()/union if union else 1.
                if iou>=.85:parent[find(i)]=find(j);edges.append({'a':rows[i]['id'],'b':rows[j]['id'],'reason':'perceptual image and normalized obstruction mask','hamming63':distance,'maskIoU32x64':iou})
    groups=collections.defaultdict(list)
    for i in range(len(rows)):groups[find(i)].append(i)
    group_rows=[]
    # Preserve author test membership. Any related training frame is excluded,
    # rather than moved into test or used to fit validation choices.
    for group in groups.values():
        gid=min(rows[i]['id']for i in group);has_test=any(rows[i]['publisherSplit']=='test'for i in group)
        for i in group:
            rows[i]['group']=gid
            if has_test:
                rows[i]['split']='test'
                if rows[i]['publisherSplit']=='train':rows[i]['included']=False;rows[i]['exclusion']='Near-duplicate component also occurs in publisher test'
            else:rows[i]['split']='train'
        group_rows.append({'id':gid,'category':rows[group[0]]['category'],'totalImages':len(group),'testRelated':has_test,'includedPublisherTest':sum(rows[i]['publisherSplit']=='test'for i in group)})
    # Select complete remaining training groups for validation, by fixed seed;
    # never randomly scatter frames of a group over train and validation.
    for category in CATEGORIES:
        available=sorted([g for g in group_rows if not g['testRelated']and g['category']==category],key=lambda g:g['id']);random.Random(13026).shuffle(available)
        if len(available)<2:continue
        target=max(1,round(sum(g['totalImages']for g in available)*.2));chosen=set();count=0
        for group in available[:-1]:
            if count>=target:break
            chosen.add(group['id']);count+=group['totalImages']
        for r in rows:
            if r['group']in chosen:r['split']='val'
    fingerprint=hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
    info={'date':'2026-12-13','source':json.loads((DATA/'source.json').read_text()),'fingerprint':fingerprint,'originalTypeSpecificPairs':len(rows),'counts':dict(collections.Counter(r['split']for r in rows if r['included'])),'categoryCounts':{c:dict(collections.Counter(r['split']for r in rows if r['included']and r['category']==c))for c in CATEGORIES},'groupCounts':dict(collections.Counter(('testRelated'if g['testRelated']else'development')for g in group_rows)),'groups':group_rows,'excludedTrainRelatedToTest':sum(not r['included']for r in rows),'groupRule':'Same-category phash63 hamming<=8 AND 32x64 normalized obstruction mask IoU>=0.85, OR exact decoded crop across categories. Transitive connected components. Approximate similarity groups, not verified capture sessions or physical-panel IDs.','areaScope':'Largest centred aspect-preserving fully labelled rectangle derived automatically from the existing author valid-label mask (255 excluded). Native stain count / every pixel of that rectangle. This is an author-ROI-assisted panel-crop benchmark, not automatic full-scene panel extraction or metric area. Cropping can remove edge deposits; retained area and stain fractions are recorded.','labelRule':'Dirt/Droppings/Branch: 1 panel, 2 obstruction; Leaves/Paper: 0 panel, 1 obstruction; 255 ignored. No uniform threshold applied across different folder conventions.','limits':'Same installation/repeated configurations can remain correlated beyond the recorded similarity rule. Publisher test preserved; training matches excluded. Test components, not frame count, define uncertainty clusters. No multi-site generalization claim.','records':rows}
    output.write_text(json.dumps(info,indent=2),encoding='utf-8');(DATA/'group-audit.json').write_text(json.dumps({'edges':edges,'groups':group_rows},indent=2));print(json.dumps({k:v for k,v in info.items()if k not in ['records','groups','source']},indent=2),flush=True)
if __name__=='__main__':main()
