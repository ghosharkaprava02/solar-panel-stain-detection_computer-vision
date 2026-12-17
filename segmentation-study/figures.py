"""Coverage-ordered examples, never selected for visually favourable predictions."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
def main():
    run=ROOT/'runs/pilot_v2';comparison=json.loads((run/'comparison.json').read_text());manifest=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text())
    rows=sorted([r for r in manifest['records']if r['split']=='test'],key=lambda r:r['stainFraction'])
    selected=[rows[i]for i in np.linspace(0,len(rows)-1,6).round().astype(int)]
    results=comparison['results'];names=['U-Net','SegFormer','ConvNeXt V2','MobileNetV4']
    fig,axes=plt.subplots(6,6,figsize=(12,13),layout='constrained')
    for i,row in enumerate(selected):
        im=Image.open(ROOT/'data/prepared_v2'/row['image']).convert('RGB');truth=Image.open(ROOT/'data/prepared_v2'/row['mask'])
        axes[i,0].imshow(im);axes[i,0].set_ylabel(f"Reference {100*row['stainFraction']:.2f}%",fontsize=9)
        axes[i,1].imshow(truth,cmap='gray',vmin=0,vmax=255)
        for j,result in enumerate(results):
            axes[i,j+2].imshow(Image.open(run/result['model']/'overlays'/(row['id']+'.png')))
            score=next(r for r in result['test']['perImage']if r['id']==row['id'])
            axes[i,j+2].set_xlabel(f"Dice {score['dice']:.2f} | {score['predictedCropCoveragePct']:.2f}%",fontsize=8)
    for ax in axes.flat:ax.set_xticks([]);ax.set_yticks([])
    for ax,title in zip(axes[0],['Image','Author mask']+names):ax.set_title(title,fontsize=10)
    fig.suptitle('Held-out examples ordered by reference stain coverage',fontsize=15)
    fig.supxlabel('Six evenly spaced coverage ranks from 21 test source-photo candidates. Red = predicted stain; native images 127x131 px.',fontsize=9)
    fig.savefig(run/'qualitative.png',dpi=150);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4.4),layout='constrained')
    for r,label in zip(results,names):
        h=r['history'];axes[0].plot([v['epoch']for v in h],[v['loss']for v in h],label=label,marker='.')
        axes[1].plot([v['epoch']for v in h],[v['valDice']for v in h],label=label,marker='.')
    for ax,title in zip(axes,['Training loss','Validation Dice at pixel threshold 0.5']):
        ax.set_title(title);ax.set_xlabel('Epoch');ax.spines[['top','right']].set_visible(False);ax.grid(alpha=.2)
    axes[1].set_ylim(0,1);axes[1].legend(fontsize=9)
    fig.suptitle('Training histories: short, single-seed pilot')
    fig.savefig(run/'training-curves.png',dpi=150);plt.close(fig)
    print('Saved coverage-ordered examples and training curves.')
if __name__=='__main__':main()
