"""Merge the predeclared fourth candidate, selecting on validation only."""
import json, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def merge():
    base=ROOT/'runs/pilot_v2'; extra=ROOT/'runs/mobile_v1'
    a=json.loads((base/'comparison.json').read_text());b=json.loads((extra/'comparison.json').read_text())
    for key in ['epochs','seed','inputSize','effectiveBatch','splitFingerprint','optimizer','loss','selection']:
        if a['protocol'][key]!=b['protocol'][key]:raise ValueError(f'Incompatible protocols: {key}')
    declared=json.loads((ROOT/'candidates.json').read_text())['models']
    all_results={r['model']:r for r in a['results']+b['results']}
    if set(all_results)!=set(declared):raise ValueError('Unexpected or missing candidates')
    if not (base/'comparison-core3.json').exists():shutil.copy2(base/'comparison.json',base/'comparison-core3.json')
    for r in b['results']:
        shutil.copytree(extra/r['model'],base/r['model'],dirs_exist_ok=True)
    a['results']=[all_results[name]for name in declared]
    a['selectedModel']=max(a['results'],key=lambda r:r['validationDice'])['model']
    a['protocol']['modelsEvaluated']=declared
    a['protocol']['executionNote']='Fourth candidate predeclared in candidates.json before core test scoring; separate run, matched configuration. Final selection remains validation only.'
    (base/'comparison.json').write_text(json.dumps(a,indent=2),encoding='utf-8')
    (base/'selection.json').write_text(json.dumps({'selectedModel':a['selectedModel'],'selectionData':'validation only','candidates':[{k:v for k,v in r.items()if k not in ['test','batchInferenceMsPerImage']} for r in a['results']]},indent=2),encoding='utf-8')
    lines=['# Four-model pixel segmentation pilot','','Selection uses validation only. Full results and limitations: ../../STUDY_REPORT.md','','| Model | Test Dice | Test IoU | Crop coverage MAE (pp) |','|---|---:|---:|---:|']
    for r in a['results']:lines.append(f"| {r['model']} | {r['test']['meanDice']:.4f} | {r['test']['meanIoU']:.4f} | {r['test']['cropCoverageMAE_PP']:.2f} |")
    (base/'RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('MERGED FOUR CANDIDATES; selected using validation:',a['selectedModel'],flush=True)
if __name__=='__main__':merge()
