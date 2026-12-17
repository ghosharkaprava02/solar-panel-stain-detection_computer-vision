"""Procedural training augmentation; never an independent real annotation source."""
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont

MEAN=np.array([.485,.456,.406],dtype='float32')
STD=np.array([.229,.224,.225],dtype='float32')

def translucent_dust(rgb,author_mask,rng):
    h,w=author_mask.shape
    field=cv2.resize(rng.random((5,5)).astype('float32'),(w,h),interpolation=cv2.INTER_CUBIC)
    field=cv2.GaussianBlur(field,(0,0),max(2,min(h,w)/18))
    cutoff=float(np.quantile(field,rng.uniform(.18,.65)))
    scale=max(float(field.max()-cutoff),1e-5)
    opacity=float(rng.uniform(.2,.7))
    alpha=np.clip((field-cutoff)/scale,0,1)*opacity
    alpha=np.clip(alpha*rng.uniform(.85,1.15,(h,w)),0,.8).astype('float32')
    colour=np.array([rng.uniform(150,205),rng.uniform(133,185),rng.uniform(95,155)],dtype='float32')
    result=np.clip(rgb.astype('float32')*(1-alpha[...,None])+colour*alpha[...,None],0,255).astype('uint8')
    # The support definition is an explicit simulation convention, not dust mass.
    target=np.logical_or(author_mask>0,alpha>=.06).astype('float32')
    return result,target

def distractors(rgb,rng):
    if rng.random()>.65:return rgb
    h,w=rgb.shape[:2];layer=Image.new('RGBA',(w,h));draw=ImageDraw.Draw(layer)
    font_path='C:/Windows/Fonts/arial.ttf'
    try:font=ImageFont.truetype(font_path,max(9,int(w*rng.uniform(.07,.14))))
    except OSError:font=ImageFont.load_default()
    for _ in range(int(rng.integers(1,5))):
        draw.text((int(rng.integers(-w//5,w)),int(rng.integers(0,h))),str(rng.choice(['SAMPLE','PV IMAGE','EXAMPLE'])),font=font,fill=(245,245,245,int(rng.integers(35,95))))
    im=Image.alpha_composite(Image.fromarray(rgb).convert('RGBA'),layer).convert('RGB')
    return np.asarray(im).copy()

def normalize(rgb):
    return ((rgb.astype('float32')/255-MEAN)/STD).transpose(2,0,1).copy()
