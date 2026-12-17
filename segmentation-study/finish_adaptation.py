import subprocess,sys,time
from pathlib import Path
from progress import refresh
ROOT=Path(__file__).resolve().parent
for step in range(120):
    refresh()
    if (ROOT/'runs/adaptation_v1/results.json').exists():break
    log=(ROOT/'adaptation-training.log').read_text(errors='replace')
    if 'Traceback (most recent call last)'in log[-10000:]:raise RuntimeError('Adaptation failed; inspect the log. No successful result claimed.')
    time.sleep(20)
else:raise RuntimeError('Adaptation monitoring window ended without completed results.')
subprocess.run([sys.executable,'adapt_report.py'],cwd=ROOT,check=True)
subprocess.run([sys.executable,'model_card.py'],cwd=ROOT,check=True)
subprocess.run([sys.executable,'freeze_evidence.py'],cwd=ROOT,check=True)
refresh();print('REAL_IMAGE_ADAPTATION_EVIDENCE_COMPLETE',flush=True)
