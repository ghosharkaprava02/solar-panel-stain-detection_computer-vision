"""Publication figures from the frozen extension outputs, with distinct scopes."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'submission/coverage-figures';OUT.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'white'})
GREEN='#315d43';ORANGE='#bb7447';GRAY='#657775'
def read(p):return json.loads((ROOT/p).read_text())
def save(fig,name):fig.savefig(OUT/name,dpi=190,bbox_inches='tight');plt.close(fig)
def main():
    f=read('runs/published_figure_v1/results.json');m=read('data/figure_reference_v1/manifest.json');names=['U-Net','SegFormer','ConvNeXt V2','MobileNetV4','Screened\nBalanced','Screened\nSensitive'];systems=list(f['results'])
    fig,axes=plt.subplots(1,2,figsize=(10,3.2));x=np.arange(6)
    axes[0].bar(x,[f['results'][s]['coverageMAE_PP']for s in systems],color=[GRAY]*4+[GREEN,ORANGE]);axes[0].set(xticks=x,xticklabels=names,ylabel='Coverage MAE (percentage points)',title='Seven published real-panel examples');axes[0].tick_params(axis='x',labelsize=8)
    rows=f['results']['deployed_balanced']['perImage'];a=np.arange(7);ref=np.array([r['referenceCoveragePct']for r in rows]);pred=np.array([r['coveragePct']for r in rows]);low=np.array([r['referenceRasterSensitivityPct'][0]for r in m['records']]);high=np.array([r['referenceRasterSensitivityPct'][1]for r in m['records']])
    axes[1].errorbar(a,ref,yerr=[ref-low,high-ref],fmt='o',color=GRAY,capsize=3,label='Raster reference + sensitivity');axes[1].plot(a,pred,'s',color=GREEN,label='Forced-rule Balanced');axes[1].set(xticks=a,xticklabels=[str(i+1)for i in a],xlabel='Published example',ylabel='Image-fraction coverage (%)',ylim=(-5,110));axes[1].legend(fontsize=7,frameon=True);fig.tight_layout();save(fig,'published-real-panel-results.png')
    # Predetermined low/median/high reference coverage; no visual-success selection.
    selected=sorted(m['records'],key=lambda r:r['referenceCoveragePct']);selected=[selected[0],selected[len(selected)//2],selected[-1]]
    fig,axes=plt.subplots(3,3,figsize=(8.4,8.8))
    for y,row in enumerate(selected):
        paths=[ROOT/'data/figure_reference_v1'/row['image'],ROOT/'data/figure_reference_v1'/row['mask'],ROOT/'runs/published_figure_v1/deployed_balanced'/(row['id']+'-overlay.png')]
        for x,path in enumerate(paths):axes[y,x].imshow(Image.open(path),cmap='gray');axes[y,x].axis('off')
        axes[y,0].set_title(row['id'],fontsize=9);axes[y,1].set_title(f"Reference {row['referenceCoveragePct']:.1f}%",fontsize=9)
        prediction=next(r for r in rows if r['id']==row['id']);axes[y,2].set_title(f"Forced mask {prediction['coveragePct']:.1f}%",fontsize=9)
    fig.suptitle('Published photograph / existing raster reference / frozen-system output',fontsize=11);fig.tight_layout();save(fig,'published-pairs.png')
    c=read('runs/coverage_extension_v1/results.json');fig,axes=plt.subplots(1,2,figsize=(10,3.2));candidates=c['candidates']
    axes[0].scatter([r['sourceValidationDice']for r in candidates],[r['controlledValidationMAE_PP']for r in candidates],c=[GREEN if r['activationEligible']else GRAY for r in candidates],s=28);axes[0].axvline(c['baselineValidation']['source']['meanDice']-.02,color=ORANGE,ls='--',lw=1,label='Source Dice guard');axes[0].axhline(.8*c['baselineValidation']['controlled']['coverageMAE_PP'],color=GREEN,ls=':',lw=1,label='Required 20% MAE gain');axes[0].set(xlabel='Source validation Dice',ylabel='Controlled validation MAE (pp)',title='Validation tradeoff, 25 candidates');axes[0].legend(fontsize=7)
    test=c['results']['baseline']['controlledTest']['perImage'];colours={'clean':GRAY,'diffuse':GREEN,'opaque_spots':ORANGE}
    for style in colours:
        group=[r for r in test if r['style']==style];axes[1].scatter([r['referencePct']for r in group],[r['coveragePct']for r in group],s=14,alpha=.7,c=colours[style],label=style)
    axes[1].plot([0,100],[0,100],ls='--',c=GRAY,lw=1);axes[1].set(xlim=(-2,102),ylim=(-2,102),xlabel='Digitally added support (%)',ylabel='Predicted image fraction (%)',title='136 controlled test composites');axes[1].legend(fontsize=7);fig.tight_layout();save(fig,'controlled-coverage-results.png')
    micro=read('runs/microscopy_rr2/results.json');fig,ax=plt.subplots(figsize=(9.4,3.4));x=np.arange(8);med=np.array([r['referenceMedianPct']for r in micro['perImage']]);lo=np.array([r['referenceMinPct']for r in micro['perImage']]);hi=np.array([r['referenceMaxPct']for r in micro['perImage']]);ax.errorbar(x,med,yerr=[med-lo,hi-med],fmt='o',color=GRAY,capsize=4,label='Expert median + observed range (not CI)')
    for method,col,mark in [('Otsu',GREEN,'s'),('Triangle',ORANGE,'^')]:ax.plot(x,[r['methods'][method]['coveragePct']for r in micro['perImage']],mark,color=col,label=method)
    ax.set(xticks=x,xticklabels=['Australia','Qatar','USA','Algeria','Chile','Jordan','Cape Verde','Morocco'],ylabel='Particle area coverage (%)',title='Independent real-glass microscopy measurements, eight images');ax.legend(fontsize=8);fig.tight_layout();save(fig,'real-glass-measurements.png')
    s=read('runs/coverage_stability_v1/results.json');source=[r for r in s['perImage']if r['scope']=='paired_source'];source.sort(key=lambda r:r['referenceCoveragePct']);x=np.arange(len(source));low=np.array([r['stability']['transformationRangePct'][0]for r in source]);high=np.array([r['stability']['transformationRangePct'][1]for r in source]);pred=np.array([r['coveragePct']for r in source])
    fig,axes=plt.subplots(1,2,figsize=(10,3.3));axes[0].vlines(x,low,high,color=ORANGE,lw=2,label='Orientation range (not CI)');axes[0].plot(x,pred,'o',ms=3,c=GREEN,label='Identity prediction');axes[0].plot(x,[r['referenceCoveragePct']for r in source],'x',ms=4,c=GRAY,label='Existing source reference');axes[0].set(xlabel='Source test cases, sorted by reference area',ylabel='Coverage (%)',title='Consistency does not establish accuracy');axes[0].legend(fontsize=7)
    real=[r for r in s['perImage']if r['scope']=='publisher_class_only'];axes[1].hist([r['stability']['spreadPP']for r in real],bins=[0,1,5,10,25,50,100],color=GREEN,edgecolor='white');axes[1].set(xlabel='Orientation coverage spread (pp)',ylabel='Photographs',title='32 real-photo class diagnostics');fig.tight_layout();save(fig,'orientation-stability.png')
    print('Five coverage-validation figures saved.')
if __name__=='__main__':main()
