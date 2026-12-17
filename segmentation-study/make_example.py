"""Fixed median-coverage example; not chosen for a favourable model prediction."""
import json
from pathlib import Path
from predict import predict_image
ROOT=Path(__file__).resolve().parent
def main():
    manifest=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text())
    samples=sorted([r for r in manifest['records']if r['split']=='test'],key=lambda r:r['stainFraction'])
    sample=samples[len(samples)//2];dest=ROOT/'runs/example'
    report=predict_image(ROOT/'data/prepared_v2'/sample['image'],dest,True)
    (dest/'reference-mask.png').write_bytes((ROOT/'data/prepared_v2'/sample['mask']).read_bytes())
    (dest/'reference.json').write_text(json.dumps({'id':sample['id'],'coveragePct':100*sample['stainFraction'],'selection':'Median reference coverage in the held-out source-photo candidate subset, not model performance.'},indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
