"""Complete current work after training; keep human-readable progress current."""
import json,subprocess,sys,time
from pathlib import Path
from progress import refresh
ROOT=Path(__file__).resolve().parent
for i in range(240):
    refresh()
    if all((ROOT/f'runs/{run}/comparison.json').exists() for run in ['pilot_v2','mobile_v1']):break
    for filename in ['benchmark-v2.log','mobile-benchmark.log']:
        log=(ROOT/filename).read_text(errors='replace') if (ROOT/filename).exists() else ''
        if 'Traceback (most recent call last)' in log[-12000:]:raise RuntimeError(f'Training failed. See {filename}. No final results fabricated.')
    if i%3==0:print('Training continues; STATUS.md refreshed.',flush=True)
    time.sleep(20)
else:raise RuntimeError('No completed comparison within the monitoring window.')
subprocess.run([sys.executable,'-u','merge_runs.py'],cwd=ROOT,check=True)
subprocess.run([sys.executable,'-u','evaluate_external.py'],cwd=ROOT,check=True)
subprocess.run([sys.executable,'-u','make_example.py'],cwd=ROOT,check=True)
subprocess.run([sys.executable,'figures.py'],cwd=ROOT,check=True)
subprocess.run([sys.executable,'measure_latency.py'],cwd=ROOT,check=True)
subprocess.run([sys.executable,'summarise.py'],cwd=ROOT,check=True)
subprocess.run([sys.executable,'model_card.py'],cwd=ROOT,check=True)
subprocess.run([sys.executable,'freeze_evidence.py'],cwd=ROOT,check=True)
refresh();print('SEGMENTATION_PILOT_COMPLETE',flush=True)
