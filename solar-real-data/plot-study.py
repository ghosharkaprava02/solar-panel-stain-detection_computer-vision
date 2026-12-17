"""Create an exportable scientific comparison figure from saved metrics."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
root=Path(__file__).resolve().parent
report=json.loads((root/'runs/study_v1/comparison.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11})
fig,ax=plt.subplots(figsize=(10,5.5),layout='constrained')
fields=['AP50','precision','recall'];x=np.arange(3)
for j,(key,label,colour) in enumerate([('legacy_real_v1','Synthetic-trained segmentation → component boxes','#8B9DA8'),('yolo11n_real_v1','YOLO11n fine-tuned on public real-image boxes','#147E78')]):
    values=[100*report['results'][key]['test'][f] for f in fields]
    bars=ax.bar(x+(j-.5)*.34,values,.34,label=label,color=colour)
    ax.bar_label(bars,labels=[f'{v:.1f}%' for v in values],padding=4,fontsize=11)
ax.set_xticks(x,['Class-agnostic AP50','Precision at selected confidence','Recall at selected confidence'])
ax.set_ylim(0,100);ax.set_ylabel('Metric (%)');ax.spines[['top','right']].set_visible(False)
ax.set_axisbelow(True);ax.yaxis.grid(True,color='#E0E7EA')
ax.legend(loc='upper left',frameon=False,fontsize=10)
fig.suptitle('First real-data localisation experiment',fontsize=17,fontweight='bold',x=.06,ha='left')
fig.supxlabel('28 test images. Confidence selected on validation only. Box localisation, not pixel-area accuracy.\nAutomated similarity groups do not establish physical-panel or site independence.',fontsize=9,color='#526879')
fig.savefig(root/'runs/study_v1/comparison.png',dpi=170)
print('Saved runs/study_v1/comparison.png')
