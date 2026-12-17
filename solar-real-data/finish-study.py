"""Wait for this run to finish, then evaluate/export without manual labels."""
import json,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent
summary=root/'runs/yolo11n_real_v1/training-summary.json'
for attempt in range(240):
    if summary.exists():break
    log=(root/'runs-training.log').read_text(errors='replace')
    if 'Traceback (most recent call last)' in log[-12000:]:raise RuntimeError('Training failed; inspect runs-training.log.')
    if attempt%12==0:print('Waiting for training to complete before final evaluation.',flush=True)
    time.sleep(5)
else:raise RuntimeError('Training completion timed out. No evaluation was run.')
record=json.loads(summary.read_text())
if record['status']!='training_complete':raise RuntimeError('No completed training run.')
for command in [[sys.executable,'-u','evaluate-detector.py'],['node','compare-detection.mjs'],[sys.executable,'plot-study.py'],['node','detect.mjs','--image','data/processed/images/ROI_1.jpg','--out','runs/js-example']]:
    print('Running:',command,flush=True)
    subprocess.run(command,cwd=root,check=True)
print('STUDY_COMPLETE: trained weights, test metrics, comparison, ONNX export and JavaScript inference are saved.',flush=True)
