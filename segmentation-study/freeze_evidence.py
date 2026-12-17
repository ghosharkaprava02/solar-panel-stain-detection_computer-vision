"""Hashes for the delivered evidence. Code snapshot reflects final delivered scripts."""
import hashlib,json,platform,shutil
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent
def digest(path):
    with path.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    run=ROOT/'runs/pilot_v2';selection=json.loads((run/'selection.json').read_text());snapshot=run/'delivered-code';snapshot.mkdir(exist_ok=True)
    code=[]
    for pattern in ['*.py','*.ps1','*.json','*.md','requirements.lock.txt','web/*.html','web/*.js','web/*.mjs','test-*.mjs']:
        for path in ROOT.glob(pattern):
            if not path.is_file():continue
            target=snapshot/path.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
            code.append({'file':str(path.relative_to(ROOT)),'sha256':digest(path)})
    manifest=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());archive=json.loads((ROOT/'data/raw/archive-audit.json').read_text())
    report={'recordedUtc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
      'splitFingerprint':manifest['fingerprint'],'rawArchiveSha256':archive['sha256'],'selectedModel':selection['selectedModel'],
      'checkpoints':[{'model':r['model'],'sha256':digest(run/r['model']/'best.pt')}for r in selection['candidates']],
      'pretrainedWeights':[{'file':str(path.relative_to(ROOT)),'sha256':digest(path)}for path in list((ROOT/'.cache/torch/hub/checkpoints').glob('*'))+list((ROOT/'.cache/mobilenetv4').glob('*.safetensors'))if path.is_file()],
      'deliveredCode':code,'snapshotScope':'Final delivered source; EXPERIMENT_LOG.md records changes during execution. Model training protocol/history is separately saved per run. Frozen dependency versions are requirements.lock.txt.'}
    adaptation=ROOT/'runs/adaptation_v1'
    if (adaptation/'results.json').exists():
        report['adaptation']={'checkpointSha256':digest(adaptation/'best.pt'),'resultsSha256':digest(adaptation/'results.json'),'cohortManifestSha256':digest(ROOT/'data/adaptation_v1/manifest.json')}
    (run/'evidence.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('Saved evidence hashes and final-source snapshot.')
if __name__=='__main__':main()
