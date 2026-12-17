"""Separate warmed CPU forward timing from image I/O and metric computation."""
import json,time,platform,statistics
from pathlib import Path
import numpy as np,torch
from models import build
ROOT=Path(__file__).resolve().parent
def main():
    torch.set_num_threads(4);torch.set_num_interop_threads(2)
    run=ROOT/'runs/pilot_v2';selection=json.loads((run/'selection.json').read_text());rows=[]
    for candidate in selection['candidates']:
        name=candidate['model'];model=build(name,False);model.load_state_dict(torch.load(run/name/'best.pt',weights_only=True));model.eval()
        x=torch.zeros(1,3,128,128)
        with torch.inference_mode():
            for _ in range(5):model(x)
            times=[]
            for _ in range(30):
                start=time.perf_counter();model(x);times.append(1000*(time.perf_counter()-start))
        rows.append({'model':name,'medianForwardMs':statistics.median(times),'p95ForwardMs':float(np.percentile(times,95)),
            'parameters':sum(p.numel()for p in model.parameters()),'checkpointMiB':(run/name/'best.pt').stat().st_size/1048576,'samplesMs':times})
        del model
    report={'scope':'CPU-only warmed forward pass, batch 1, float32, 128x128; 4 intra-op/2 inter-op threads, 5 warmups and 30 timed calls. Excludes I/O, preprocessing, resizing, thresholding, model load and scoring. Hardware/environment-specific; not drone end-to-end performance.',
        'platform':platform.platform(),'processor':platform.processor(),'torch':torch.__version__,'results':rows}
    (run/'latency.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('Saved independent forward timing.',flush=True)
if __name__=='__main__':main()
