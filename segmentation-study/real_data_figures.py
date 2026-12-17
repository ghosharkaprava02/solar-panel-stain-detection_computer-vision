"""Scientific figures from saved matched real-image experiments, no new fitting."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from train_desolar import model_bundle,probabilities
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/desolar_v1';OUT=ROOT/'submission/real-data-figures';OUT.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':220})
GREEN='#315e48';GRAY='#6e7f80';ORANGE='#bb7445'

def read(p):return json.loads((ROOT/p).read_text())
def label(key):
    fixed={'previous_deployed_balanced':'Earlier complete\nBalanced','previous_raw_unet_resnet34':'Earlier raw\nU-Net','previous_raw_segformer_b0':'Earlier raw\nSegFormer'}
    return fixed.get(key,('U-Net'if key.startswith('unet')else'SegFormer')+('\n+ area loss'if key.endswith('_area')else'\nstandard loss'))
def save(fig,name):fig.savefig(OUT/name,bbox_inches='tight',facecolor='white');plt.close(fig)

def main():
    d=read('runs/desolar_v1/results.json');manifest=read('data/desolar_v1/manifest.json');soil=read('runs/soilingnet_v1/results.json');selected=d['selectedKey'];keys=list(d['results']);colours=[GREEN if k==selected else ORANGE if k.startswith('previous')else GRAY for k in keys]
    fig,axes=plt.subplots(1,2,figsize=(10,3.1));x=np.arange(len(keys));axes[0].bar(x,[d['results'][k]['categoryMacroCoverageMAE_PP']for k in keys],color=colours);axes[0].set_ylabel('Coverage MAE (percentage points)');axes[0].set_title('Matched real UAV test: lower is better');axes[1].bar(x,[d['results'][k]['categoryMacroDice']for k in keys],color=colours);axes[1].set_ylim(0,1);axes[1].set_ylabel('Foreground Dice');axes[1].set_title('Overlap guard prevents area-only success')
    for ax in axes:ax.set_xticks(x,[label(k)for k in keys],fontsize=7);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
    fig.suptitle('628 existing-mask panel crops; 159 similarity groups\nEqual category weight, then equal group weight',fontsize=10);fig.tight_layout();save(fig,'uav-comparison.png')
    fig,ax=plt.subplots(figsize=(8.5,2.6));counts=manifest['counts'];ax.bar(['Excluded train\nrelated to test','Eligible train','Validation','Publisher test'],[manifest['excludedTrainRelatedToTest'],counts['train'],counts['val'],counts['test']],color=[ORANGE,GREEN,GRAY,'#465d84']);ax.set_ylabel('Original paired crops');ax.set_title('3,145 type-specific pairs; combined-folder copies not counted twice')
    for i,v in enumerate([manifest['excludedTrainRelatedToTest'],counts['train'],counts['val'],counts['test']]):ax.text(i,v+20,str(v),ha='center')
    ax.set_ylim(0,1400);fig.tight_layout();save(fig,'uav-data-audit.png')
    if selected:
        result=d['results'][selected];base=d['results']['previous_deployed_balanced'];fig,axes=plt.subplots(1,2,figsize=(9,3.4),sharex=True,sharey=True)
        palette={'Dirt':GREEN,'Droppings':ORANGE,'Branch':GRAY,'Leaves':'#8c9249','Paper':'#625c91'}
        for ax,system,title in [(axes[0],base,'Earlier complete Balanced'),(axes[1],result,'Validation-selected UAV model')]:
            # Plot one fixed representative per group, not every correlated frame.
            groups={r['group']:[]for r in system['perImage']}
            for r in system['perImage']:groups[r['group']].append(r)
            points=[sorted(rr,key=lambda r:r['id'])[0]for rr in groups.values()]
            for category,colour in palette.items():
                rr=[r for r in points if r['category']==category];ax.scatter([r['referenceCoveragePct']for r in rr],[r['coveragePct']for r in rr],s=16,alpha=.7,c=colour,label=category)
            ax.plot([0,100],[0,100],'--',color=GRAY,lw=.8);ax.set_title(title);ax.set_xlabel('Existing-mask coverage (%)');ax.set_xlim(0,100);ax.set_ylim(0,100)
        axes[0].set_ylabel('Predicted coverage (%)');axes[1].legend(fontsize=7);fig.suptitle('One fixed representative per test similarity group',fontsize=10);fig.tight_layout();save(fig,'uav-area-scatter.png')
        rows=[]
        for category in ['Dirt','Droppings','Branch','Leaves','Paper']:
            rr=sorted([r for r in manifest['records']if r['included']and r['split']=='test'and r['category']==category],key=lambda r:r['stainFraction']);rows.append(rr[len(rr)//2])
        spec=d['selection']['selected'];bundle=model_bundle(spec['model'],ROOT/spec['checkpoint'],spec['threshold']);probs=probabilities(bundle[0],rows)
        fig,axes=plt.subplots(3,5,figsize=(9,7))
        for column,(row,prob)in enumerate(zip(rows,probs)):
            im=np.array(Image.open(DATA/row['image']).convert('RGB'));truth=np.array(Image.open(DATA/row['mask']))>0;pred=prob>=spec['threshold'];overlay=im.copy();overlay[pred]=(.45*overlay[pred]+.55*np.array([245,85,55])).astype('uint8')
            for line,array in enumerate([im,truth,overlay]):axes[line,column].imshow(array,cmap='gray'if line==1 else None);axes[line,column].axis('off')
            axes[0,column].set_title(row['category']);axes[1,column].set_title(f'Reference {100*truth.mean():.2f}%',fontsize=8);axes[2,column].set_title(f'Estimate {100*pred.mean():.2f}%',fontsize=8)
        fig.suptitle('Median-reference test case per category; selection ignores prediction quality\nAuthor images/masks: De-Solar, UARK-AICV; crops and overlays: this project',fontsize=9);fig.tight_layout();save(fig,'uav-examples.png');del bundle
    fig,axes=plt.subplots(1,2,figsize=(9,3));colours=['#315e48','#6e7f80','#bb7445','#625c91']
    for colour,c in zip(colours,d['selection']['candidates']):
        h=read('runs/desolar_v1/'+c['key']+'/history.json');axes[0].plot([r['epoch']for r in h],[r['bestValidation']['categoryMacroCoverageMAE_PP']for r in h],'-o',ms=3,label=label(c['key']).replace('\n',' '),color=colour);axes[1].plot([r['epoch']for r in h],[r['bestValidation']['categoryMacroDice']for r in h],'-o',ms=3,color=colour)
    axes[0].set_ylabel('Validation coverage MAE (pp)');axes[1].set_ylabel('Validation foreground Dice');axes[1].axhline(.6,color=GRAY,ls='--',lw=.8);axes[0].legend(fontsize=7)
    for ax in axes:ax.set_xlabel('Epoch');ax.set_xticks(range(1,7))
    fig.suptitle('All operating-point choices use validation; test predictions follow the selection lock',fontsize=9);fig.tight_layout();save(fig,'uav-validation.png')
    keys2=list(soil['results']);fig,ax=plt.subplots(figsize=(8.5,2.8));ax.bar(range(len(keys2)),[soil['results'][k]['coverageMAE_PP']for k in keys2],color=[GREEN if k==soil['selectedKey']else GRAY for k in keys2]);ax.set_xticks(range(len(keys2)),[k.replace('previous_deployed_balanced','Earlier complete Balanced').replace('previous_raw_','Earlier raw ').replace('unet_resnet34','U-Net').replace('segformer_b0','SegFormer').replace('_seed','\nseed ')for k in keys2],fontsize=7);ax.set_ylabel('Full-photo coverage MAE (pp)');ax.set_title('Separate 27-photo / three-date SoilingNet test; not an independent field-site result');fig.tight_layout();save(fig,'soilingnet-comparison.png')
    print('Real-data scientific figures generated from frozen results.')
if __name__=='__main__':main()
