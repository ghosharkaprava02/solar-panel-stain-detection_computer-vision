import json,platform,hashlib
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from policies import policy_agreement
ROOT=Path(__file__).resolve().parent;run=ROOT/'runs/pilot_v2'
p=json.loads((run/'comparison.json').read_text());e=json.loads((run/'external-classification.json').read_text())
names={'unet_resnet34':'U-Net / ResNet34','segformer_b0':'SegFormer-B0','upernet_convnextv2_atto':'UPerNet / ConvNeXt V2-Atto','upernet_mobilenetv4':'UPerNet / MobileNetV4'}
fig,axes=plt.subplots(1,2,figsize=(12,4.8),layout='constrained');labels=[names[r['model']]for r in p['results']]
x=np.arange(len(labels));colours=['#61788A','#17847D','#D78751','#745997']
for ax,key,title in [(axes[0],'meanDice','Stain Dice (held-out source-photo subset)'),(axes[1],'cropCoverageMAE_PP','Cropped-image coverage error')]:
    values=[r['test'][key]for r in p['results']];bars=ax.bar(x,values,color=colours);ax.set_xticks(x,labels,rotation=14,ha='right');ax.set_title(title)
    ax.bar_label(bars,labels=[f'{v:.3f}' if key=='meanDice' else f'{v:.2f} pp' for v in values],padding=5)
    ax.spines[['top','right']].set_visible(False);ax.set_axisbelow(True);ax.yaxis.grid(True,color='#E0E7EA')
    if key=='meanDice':ax.set_ylim(0,1)
fig.suptitle('Pixel segmentation pilot: six epochs, one seed, 128 px input',fontsize=15,fontweight='bold')
fig.supxlabel('21 source-photo candidates. Capture-day holdout. Not the authors’ independent external pixel test set.',fontsize=9)
fig.savefig(run/'comparison.png',dpi=160);plt.close(fig)
lines=['# Segmentation study report','','## Scope','','Initial single-seed, low-resolution pilot. Selection uses validation Dice, not test ranking. No new human labels were created.','',
 '## Pixel metrics on the released source-photo subset','','| Model | Validation Dice | Test Dice | Test IoU | Crop coverage MAE (pp) |','|---|---:|---:|---:|---:|']
for r in p['results']:lines.append(f"| {names[r['model']]} | {r['validationDice']:.4f} | {r['test']['meanDice']:.4f} | {r['test']['meanIoU']:.4f} | {r['test']['cropCoverageMAE_PP']:.2f} |")
lines+=['',f"Validation-selected model: **{names[p['selectedModel']]}**.",'','## External image classification stress test','','These are image-level publisher labels, not stain masks. Source: '+e['source']+'. Full-scene backgrounds may violate the cropped-panel training assumption. The policy is fixed at 0.5% predicted frame pixels. No external score selects a model or threshold.','',
 '| Model | Accuracy | Balanced accuracy | F1 | Clean specificity | ROC AUC |','|---|---:|---:|---:|---:|---:|']
for r in e['results']:lines.append(f"| {names[r['model']]} | {r['accuracy']:.4f} | {r['balancedAccuracy']:.4f} | {r['f1']:.4f} | {r['specificity']:.4f} | {r['ROC_AUC']:.4f} |")
lines+=['',f"Unique external images included: {e['overlapAudit']['uniqueIncluded']}. Site/near-duplicate independence remains unverified.",'','| Model | Dirty TP | Clean TN | Clean FP | Dirty FN |','|---|---:|---:|---:|---:|']
for r in e['results']:lines.append(f"| {names[r['model']]} | {r['tp']} | {r['tn']} | {r['fp']} | {r['fn']} |")
descriptive={}
lines+=['','## Descriptive coverage breakdown','','Bins were fixed before test scoring and describe crop coverage, not power-loss severity. These are small groups, not independent clinical/maintenance categories.','','| Model | Reference crop coverage | N | Mean Dice | Coverage MAE (pp) |','|---|---|---:|---:|---:|']
for r in p['results']:
    bins=[]
    for lower,upper in json.loads((ROOT/'candidates.json').read_text())['descriptiveCoverageBinsPct']:
        items=[v for v in r['test']['perImage'] if lower<=v['referenceCropCoveragePct']<upper]
        metrics={'lowerPct':lower,'upperPct':min(upper,100),'count':len(items),'meanDice':float(np.mean([v['dice']for v in items]))if items else None,'coverageMAE_PP':float(np.mean([v['coverageErrorPP']for v in items]))if items else None}
        bins.append(metrics)
        if items:lines.append(f"| {names[r['model']]} | {lower:g}–{min(upper,100):g}% | {len(items)} | {metrics['meanDice']:.4f} | {metrics['coverageMAE_PP']:.2f} |")
    descriptive[r['model']]=bins
(run/'coverage-breakdown.json').write_text(json.dumps(descriptive,indent=2),encoding='utf-8')
latency=run/'latency.json'
if latency.exists():
    timing=json.loads(latency.read_text());lines+=['','## Size and CPU forward timing','',timing['scope'],'','| Model | Parameters (M) | Median forward (ms) | p95 (ms) |','|---|---:|---:|---:|']
    for r in timing['results']:lines.append(f"| {names[r['model']]} | {r['parameters']/1e6:.2f} | {r['medianForwardMs']:.1f} | {r['p95ForwardMs']:.1f} |")
policies={r['model']:policy_agreement(r['test']['perImage'],10.) for r in p['results']}
(run/'inspection-policy-agreement.json').write_text(json.dumps(policies,indent=2),encoding='utf-8')
lines+=['','## Experimental inspection policy','','The 10% crop-coverage rule is prespecified for demonstration. Agreement is computed against the same rule applied to author masks; it does not establish an economically correct cleaning decision.','']
for name,metrics in policies.items():lines.append(f"- {names[name]}: rule agreement {100*metrics['agreement']:.1f}%, TP={metrics['tp']}, TN={metrics['tn']}, FP={metrics['fp']}, FN={metrics['fn']}.")
lines+=['','## Inference example','','See `runs/example/prediction.json`, `mask.png` and `overlay.png`. A 10% visual-coverage policy flags an image for cleaning review. It is not a verified maintenance or energy-loss label.','',
 '## Interpretation and remaining work','','- The Translucent release is primarily generated data. Source-camera candidate names and appearance are not independent acquisition verification.','- 42,840 pairs correspond to only 84 source families. The pilot uses 49 training families, 14 validation and 21 test families separated by capture dates.','- No exact decoded source-image or binary-mask overlap crosses splits, but 37 perceptual similarity candidates were flagged. Physical-panel/site independence is not established; see DATA_REGISTER.md.','- Masks originate with the public authors, with JPEG artefacts thresholded at 128. No hand masks or automatic proposal masks from the previous study are used.','- Coverage is a fraction of the supplied cropped image. Independently annotated glass boundaries and calibrated geometry are not available.','- This is a system comparison with different backbones/pretraining. It does not isolate decoder effects or establish a statistically final winner.','- Stronger claims need more seeds, higher-quality real pixel references, clean negatives, longer convergence checks and validation of automatic panel-region extraction.','- Neither soiling presence nor a coverage threshold alone proves that cleaning is economically required.','',
 '## Provenance','','Translucent authors: https://translucentdata.github.io/Tanslucentdata.github.io/ ; paper: https://doi.org/10.3390/electronics13244859 . Model implementations: segmentation-models-pytorch 0.5.0, timm 1.0.22. ConvNeXt V2 official weights carry separate terms. Do not assume the article licence covers dataset redistribution.']
lines+=['','## Figures and reproducibility','','![Model comparison](runs/pilot_v2/comparison.png)','','![Coverage-ordered test examples](runs/pilot_v2/qualitative.png)','','![Training curves](runs/pilot_v2/training-curves.png)','','See RUNBOOK.md for test commands, DATA_REGISTER.md for sources, EXPERIMENT_LOG.md for decisions/failures and DISSERTATION_NOTES.md for the evidence-to-chapter map. Raw scores, model checkpoints and evidence hashes are preserved under runs/pilot_v2/.']
(ROOT/'STUDY_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Saved STUDY_REPORT.md and comparison figure.')
