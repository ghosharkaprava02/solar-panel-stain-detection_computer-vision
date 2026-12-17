"""Prepare a source-linked guide review from frozen experiment records."""
import json,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent;WORK=ROOT.parent;OUT=WORK/'output/guide-review-build'
def read(p):return json.loads((ROOT/p).read_text())
def main():
    OUT.mkdir(parents=True,exist_ok=True);d=read('runs/desolar_v1/results.json');m=read('data/desolar_v1/manifest.json');s=read('runs/soilingnet_v1/results.json');old=read('runs/pilot_v2/comparison.json')
    # Use the same original photograph as the formal-cover deck; no rasterized
    # slide or AI illustration stands in for a documentary photograph.
    cover=WORK/'solar-real-data/data/processed/images/ROI_96.jpg'
    if not cover.exists():raise FileNotFoundError('Original credited cover photograph is unavailable.')
    examples=[];key=d['selectedKey'];scores={r['id']:r for r in d['results'][key]['perImage']}
    for category in ['Dirt','Droppings','Branch','Leaves','Paper']:
        rows=sorted([r for r in m['records']if r['included']and r['split']=='test'and r['category']==category],key=lambda r:r['stainFraction']);row=rows[len(rows)//2];examples.append({'category':category,'image':str(ROOT/'data/desolar_v1'/row['image']),'mask':str(ROOT/'data/desolar_v1'/row['mask']),'referencePct':100*row['stainFraction'],'prediction':scores[row['id']],'id':row['id']})
    demo=examples[0];from real_data_model import load_uav_bundle
    from predict import infer_crop
    rgb=np.array(Image.open(demo['image']).convert('RGB'));mask=infer_crop(rgb,load_uav_bundle())['mask'];overlay=rgb.copy();overlay[mask]=(.5*overlay[mask]+.5*np.array([245,85,55])).astype('uint8');Image.fromarray(overlay).save(OUT/'demo-overlay.png');demo['overlay']=str(OUT/'demo-overlay.png')
    payload={'uav':d,'soil':s,'old':old,'cover':str(cover),'examples':examples,'demo':demo,'date':'14 December 2026'};(OUT/'guide-data.json').write_text(json.dumps(payload,indent=2),encoding='utf-8');print('Guide inputs prepared with frozen results and fixed-reference examples:',OUT)
if __name__=='__main__':main()
