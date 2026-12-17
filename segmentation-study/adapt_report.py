import json,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent;RUN=ROOT/'runs/adaptation_v1'
def main():
    p=json.loads((RUN/'results.json').read_text());data=json.loads((ROOT/'data/adaptation_v1/manifest.json').read_text())
    labels={'baseline':'Original selected U-Net','selectedAdaptation':'Validation-selected adaptation'if p['selectedEpoch']>0 else'Baseline retained (no adapted checkpoint selected)'}
    lines=['# Real-clean-negative adaptation study','',
      '## Why this stage was added','','The original four-model pixel pilot looked promising within its source domain, but its 50-image external diagnostic flagged every clean photo dirty. Those diagnostic images are not reused as a successful final test. This stage investigates whether public clean-image negatives reduce that failure without destroying stain localisation.','',
      '## Frozen design','','- Architecture: U-Net/ResNet34, selected by the original pixel-validation rule before this extension. Other architectures were not retuned in this stage.','- Training negatives: 128 publisher-labelled clean photos from the public PVSDL training split. Their all-zero masks are weak training labels conditional on the image label being correct, not independently drawn pixel references.','- Original 1,029 positive training pairs and author masks remain unchanged.','- New validation: 25 clean + 25 dirty photos from the publisher validation split.','- Fresh final test: 50 clean + 50 dirty publisher test photos, excluding the original diagnostic cohort and audited for exact/very-close perceptual matches across cohorts.','- Three adaptation epochs, 128 steps per epoch, each batch four positive author-mask images plus four clean negatives. Learning rate .00003; BatchNorm running statistics frozen.','- Original pixel threshold retained; dirty image rule remains >=0.5% predicted frame pixels. No threshold search on the new test.','- Among baseline and three adapted checkpoints, maximize new validation balanced accuracy subject to source validation Dice falling no more than .05 from baseline. Ties prefer source validation Dice and then the earlier checkpoint.','',
      f"Selected checkpoint: epoch **{p['selectedEpoch']}** (0 means baseline retained). Source validation Dice {p['selection']['sourceValidationDice']:.4f}; new image-validation balanced accuracy {p['selection']['imageValidationBalancedAccuracy']:.4f}.",'',
      '## Fresh image-label test','','| System | Balanced accuracy | Precision | Dirty recall | Clean specificity | F1 | ROC AUC |','|---|---:|---:|---:|---:|---:|---:|']
    for key,value in p['results'].items():
        r=value['freshImageTest'];lines.append(f"| {labels[key]} | {r['balancedAccuracy']:.4f} | {r['precision']:.4f} | {r['recall']:.4f} | {r['specificity']:.4f} | {r['f1']:.4f} | {r['ROC_AUC']:.4f} |")
    lines+=['','| System | Dirty TP | Clean TN | Clean FP | Dirty FN |','|---|---:|---:|---:|---:|']
    for key,value in p['results'].items():
        r=value['freshImageTest'];lines.append(f"| {labels[key]} | {r['tp']} | {r['tn']} | {r['fp']} | {r['fn']} |")
    lines+=['','## Paired source-pixel re-evaluation','','The same original 21-image source test is re-evaluated to describe the effect on localisation; it is not a new independent real-pixel benchmark.','','| System | Dice | IoU | Crop coverage MAE (pp) |','|---|---:|---:|---:|']
    for key,value in p['results'].items():
        r=value['sourceTest'];lines.append(f"| {labels[key]} | {r['meanDice']:.4f} | {r['meanIoU']:.4f} | {r['cropCoverageMAE_PP']:.3f} |")
    lines+=['','## What these results mean','','The fresh test measures agreement with publisher clean/dirty image labels under a fixed mask-area rule. It cannot prove that the predicted area is correct on those real images. The source-pixel metrics use a small, low-resolution, source-domain set with shared panel backgrounds. Physical-panel/site independence and image-label quality remain unverified.','',
      'This is an exploratory selected-system adaptation, not a final repeated-seed four-model superiority claim. Cleaning-review flags remain illustrative visual rules. Independent real stain masks, stronger geometry and energy/cleaning evidence are still needed for operational claims.','',
      '## Evidence and use','','![Fresh-test confusion matrices](runs/adaptation_v1/confusion.png)','','Source: https://huggingface.co/datasets/asdmd/PVSDL_DATASET . Revision, individual file hashes, split assignments and exclusions are in data/adaptation_v1/manifest.json. The initial diagnostic failure is preserved in STUDY_REPORT.md.','',
      'The local screen uses the validation-selected adaptation profile after this stage completes. Open http://127.0.0.1:4180 and choose “Try a held-out example”, or upload a photo. No brush labels are required. Masks/percentages on an uploaded photo are predictions, not known ground truth.']
    (ROOT/'ADAPTATION_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    fig,axes=plt.subplots(1,2,figsize=(9,4.2),layout='constrained')
    for ax,(key,value)in zip(axes,p['results'].items()):
        r=value['freshImageTest'];matrix=np.array([[r['tn'],r['fp']],[r['fn'],r['tp']]])
        ax.imshow(matrix,cmap='Greens',vmin=0,vmax=50)
        for i in range(2):
            for j in range(2):ax.text(j,i,str(matrix[i,j]),ha='center',va='center',fontsize=22,color='white'if matrix[i,j]>25 else'#203b2b')
        ax.set_xticks([0,1],['Predicted clean','Predicted dirty']);ax.set_yticks([0,1],['Label clean','Label dirty']);ax.set_title('Original selected U-Net'if key=='baseline'else f"Selected profile (epoch {p['selectedEpoch']})")
    fig.suptitle('Fresh image-label holdout: 50 clean + 50 dirty')
    fig.savefig(RUN/'confusion.png',dpi=170);plt.close(fig)
    with (RUN/'best.pt').open('rb')as handle:sha=hashlib.file_digest(handle,'sha256').hexdigest()
    (RUN/'evidence.json').write_text(json.dumps({'cohortFingerprint':data['fingerprint'],'checkpointSha256':sha,'selectedEpoch':p['selectedEpoch'],'selection':'Validation only','referenceTypes':'Author masks for source test; publisher image classes for fresh test; weak zero masks only for clean training.'},indent=2),encoding='utf-8')
    print('Saved ADAPTATION_REPORT.md, confusion plot and adaptation evidence.',flush=True)
if __name__=='__main__':main()
