import json,re
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent
def refresh():
    lines=['# Live segmentation study status','',f'Updated: {datetime.now(timezone.utc).isoformat()}','','This is a pilot study. Training completion does not establish external-world validity.','']
    for filename,label in [('data/raw/structure.json','Downloaded pixel dataset'),('data/prepared_v2/manifest.json','Frozen prepared benchmark'),('data/external_pvsdl/manifest.json','External image-label cohort')]:
        path=ROOT/filename
        if path.exists():
            value=json.loads(path.read_text());summary={k:value[k] for k in ['pairs','families','counts','familyCounts'] if k in value}
            if label=='External image-label cohort':summary={'images':len(value['records']),'reference':'image-level only, no pixel masks'}
            lines.append(f'- {label}: {summary}')
    lines+=['','| Model | Completed epochs | Latest validation Dice | Status |','|---|---:|---:|---|']
    for name in ['unet_resnet34','segformer_b0','upernet_convnextv2_atto','upernet_mobilenetv4']:
        folder=ROOT/'runs'/('mobile_v1' if name=='upernet_mobilenetv4' else 'pilot_v2')/name;hist=folder/'history.json'
        history=json.loads(hist.read_text()) if hist.exists() else []
        status='Test results saved' if (folder/'results.json').exists() else 'Training complete' if (folder/'training.json').exists() else 'Started' if folder.exists() else 'Queued'
        lines.append(f"| {name} | {len(history)} | {history[-1]['valDice']:.4f} | {status} |" if history else f'| {name} | 0 | — | {status} |')
    adaptation=ROOT/'runs/adaptation_v1/history.json'
    if adaptation.exists():
        history=json.loads(adaptation.read_text());lines+=['','## Clean-negative adaptation','',f"Completed fine-tuning epochs: {max(r['epoch']for r in history)}/3. Latest source validation Dice: {history[-1]['sourceValidationDice']:.4f}; new image-validation balanced accuracy: {history[-1]['imageValidationBalancedAccuracy']:.4f}.",'','The first external 50-image test exposed false positives and is diagnostic. This stage uses 128 public clean training images as weak zero-mask negatives, 50 new image-validation labels and a fresh 100-image test. See adaptation-protocol.json.']
        if (ROOT/'runs/adaptation_v1/results.json').exists():lines+=['','Adaptation and fresh image-label test completed. See ADAPTATION_REPORT.md.']
    lines+=['','## Remaining evidence gaps','','- An independent high-resolution real-image pixel benchmark remains unverified.','- The source-camera candidates inside the generated release are not the paper’s external 100-image set.','- External clean/dirty labels evaluate image classification, not mask accuracy.','- Coverage measures a supplied cropped image, not independently calibrated whole-panel physical area.','- A cleaning flag is a stated policy, not verified maintenance economics.']
    (ROOT/'STATUS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
if __name__=='__main__':refresh()
