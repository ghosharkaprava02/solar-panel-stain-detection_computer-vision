"""Audit supplied archive labels, pairing and original published split before fitting."""
import collections,hashlib,io,json,random,zipfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/desolar_v1'
def paired_mask(n):return n.replace('_imgs/','_gt/').removesuffix('.png')+'_Mask.png'

def main():
    report={};canvas=Image.new('RGB',(6*320,4*320),'white');draw=ImageDraw.Draw(canvas)
    with zipfile.ZipFile(DATA/'solarPV.zip')as z:
        names=set(z.namelist());print('ZIP CRC validation starting',flush=True);bad=z.testzip()
        if bad:raise ValueError('ZIP CRC failure '+bad)
        for category in ['Multi_Model','Dirt','Droppings','Branch','Leaves','Paper']:
            stats={};hist=collections.Counter();sizes=collections.Counter();samples=[]
            for split in ['train','test']:
                images=sorted(n for n in names if n.startswith(f'solarPV/{category}/{split}_imgs/')and not n.endswith('/'))
                masks=sorted(n for n in names if n.startswith(f'solarPV/{category}/{split}_gt/')and not n.endswith('/'));missing=[]
                for n in images:
                    mask=paired_mask(n)
                    if mask not in names:missing.append(n);continue
                    y=Image.open(io.BytesIO(z.read(mask)));a=np.array(y);vals,counts=np.unique(a,return_counts=True);hist.update({int(v):int(c)for v,c in zip(vals,counts)});sizes[str(y.size)]+=1
                stats[split]={'images':len(images),'masks':len(masks),'missingSameNamePairs':missing,'examples':[Path(n).name for n in images[:8]]}
                if split=='train':
                    for n in random.Random(194).sample(images,min(4,len(images))):
                        im=Image.open(io.BytesIO(z.read(n))).convert('RGB');mask=Image.open(io.BytesIO(z.read(paired_mask(n))));samples.append((n,im.copy(),np.array(mask)))
            report[category]={'splits':stats,'labelPixelCounts':dict(hist),'maskDimensions':dict(sizes)}
            print(category,json.dumps(report[category]),flush=True)
            # Show original photo beside the unmodified class-index raster.
            column=['Multi_Model','Dirt','Droppings','Branch','Leaves','Paper'].index(category)
            palette=np.array([[0,0,0],[220,70,50],[40,180,70],[60,100,235],[230,190,30],[200,60,220],[30,200,200]],dtype='uint8')
            for i,(name,im,a)in enumerate(samples):
                tile=Image.new('RGB',(320,320),'white');im.thumbnail((158,286));colored=Image.fromarray(palette[np.minimum(a if a.ndim==2 else a[:,:,0],6)]);colored.thumbnail((158,286));tile.paste(im,(0,24));tile.paste(colored,(160,24));ImageDraw.Draw(tile).text((3,5),category+'/'+Path(name).name,fill='black');canvas.paste(tile,(column*320,i*320))
    (DATA/'archive-audit.json').write_text(json.dumps(report,indent=2));canvas.save(ROOT.parent/'tmp/desolar-label-audit.jpg');print('Archive/reference audit saved; no model predictions.',flush=True)
if __name__=='__main__':main()
