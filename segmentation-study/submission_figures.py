"""Scientific figures from saved results; no test-based model selection."""
import json
from pathlib import Path
import numpy as np,cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from geometry import rectify
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'submission/figures';OUT.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','figure.facecolor':'white','savefig.facecolor':'white'})
green='#2c5840';orange='#c87c4b';gray='#6f7c78'

def save(fig,name):fig.savefig(OUT/name,dpi=190,bbox_inches='tight');plt.close(fig)
def main():
    comp=json.loads((ROOT/'runs/pilot_v2/comparison.json').read_text());rows=comp['results'];labels=['U-Net\nResNet34','SegFormer\nB0','UPerNet\nConvNeXt V2','UPerNet\nMobileNetV4']
    fig,axes=plt.subplots(1,2,figsize=(10,3.3));x=np.arange(4)
    axes[0].bar(x-.17,[r['validationDice']for r in rows],.34,label='Validation',color=gray);axes[0].bar(x+.17,[r['test']['meanDice']for r in rows],.34,label='Source test',color=green);axes[0].set(ylim=(0,1),ylabel='Mean foreground Dice',xticks=x,xticklabels=labels);axes[0].legend(frameon=False,fontsize=8,loc='lower left');axes[0].set_title('Validation selects the architecture',fontsize=11)
    axes[1].bar(x,[r['test']['cropCoverageMAE_PP']for r in rows],color=[green,gray,gray,gray]);axes[1].set(ylabel='Coverage MAE (percentage points)',xticks=x,xticklabels=labels,ylim=(0,1.5));axes[1].set_title('21 source-photo test candidates',fontsize=11);fig.tight_layout();save(fig,'model-comparison.png')
    screen=json.loads((ROOT/'runs/screening_v1/results.json').read_text());s=screen['results']['selected']['publisherImageTest']
    fig,axes=plt.subplots(1,2,figsize=(9.3,3.3))
    for ax,key,title in zip(axes,['baseline','selected'],['Original U-Net','Selected screened system']):
        r=screen['results'][key]['publisherImageTest'];a=np.array([[r['tn'],r['fp']],[r['fn'],r['tp']]]);ax.imshow(a,cmap='Greens',vmin=0,vmax=141)
        for (y,x),v in np.ndenumerate(a):ax.text(x,y,str(v),ha='center',va='center',fontsize=20,color='white'if v>75 else green)
        ax.set(xticks=[0,1],xticklabels=['Clean','Dirty'],yticks=[0,1],yticklabels=['Clean','Dirty'],xlabel='Predicted image class',ylabel='Publisher class',title=title)
    fig.tight_layout();save(fig,'screening-confusion.png')
    ref=json.loads((ROOT/'runs/refinement_v1/results.json').read_text());b=ref['results']['screenedBaseline']['pairedSourcePixelTest'];s=ref['results']['selected']['pairedSourcePixelTest']
    fig,axes=plt.subplots(1,2,figsize=(9.4,3.2));x=np.arange(3)
    axes[0].bar(x-.17,[b['pixelRecall'],b['pixelPrecision'],b['meanDice']],.34,color=green,label='Balanced');axes[0].bar(x+.17,[s['pixelRecall'],s['pixelPrecision'],s['meanDice']],.34,color=orange,label='Sensitive');axes[0].set(xticks=x,xticklabels=['Pixel recall','Pixel precision','Mean Dice'],ylim=(0,1.08));axes[0].legend(frameon=False,fontsize=8,loc='lower left');axes[0].set_title('More recovered pixels, more false positives',fontsize=11)
    axes[1].bar(['Balanced','Sensitive'],[b['cropCoverageMAE_PP'],s['cropCoverageMAE_PP']],color=[green,orange],width=.55);axes[1].set(ylabel='Coverage MAE (percentage points)',ylim=(0,1.3),title='Coverage error increases');fig.tight_layout();save(fig,'sensitivity-tradeoff.png')
    panel=np.zeros((160,240,3),dtype='uint8');panel[:,:60]=[210,106,63];panel[:,60:]=[58,95,130]
    corners=np.array([[40,30],[330,100],[290,330],[90,270]],dtype='float32');src=np.array([[0,0],[239,0],[239,159],[0,159]],dtype='float32');photo=cv2.warpPerspective(panel,cv2.getPerspectiveTransform(src,corners),(400,400));out,g=rectify(photo,corners,False)
    fraction=float((out[:,:,0]>out[:,:,2]).mean());fig,axes=plt.subplots(1,3,figsize=(9.4,3.2))
    for ax,im,title in zip(axes,[panel,photo,out],['Known planar surface: 25%','Perspective photograph','Rectified: %.2f%%'%(100*fraction)]):ax.imshow(im);ax.axis('off');ax.set_title(title,fontsize=10)
    axes[1].plot(*np.vstack([corners,corners[0]]).T,color='#e9cb74',lw=1.5);fig.tight_layout();save(fig,'homography-oracle.png')
    # The example is chosen by median author-reference coverage, not visual success.
    m=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());test=sorted([r for r in m['records']if r['split']=='test'],key=lambda r:r['stainFraction']);r=test[len(test)//2]
    from PIL import Image
    fig,axes=plt.subplots(1,3,figsize=(9.2,3.4))
    for ax,path,title in zip(axes,[ROOT/'data/prepared_v2'/r['image'],ROOT/'data/prepared_v2'/r['mask'],ROOT/'runs/pilot_v2/unet_resnet34/overlays'/(r['id']+'.png')],['Author source-photo candidate','Supplied author mask','Selected U-Net overlay']):ax.imshow(Image.open(path),cmap='gray');ax.axis('off');ax.set_title(title,fontsize=10)
    fig.tight_layout();save(fig,'benchmark-example.png')
    print('Five submission figures written to',OUT)
if __name__=='__main__':main()
