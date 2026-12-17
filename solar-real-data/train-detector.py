"""Train an exploratory detector using existing public box labels only."""
import os
os.environ.setdefault('YOLO_CONFIG_DIR', os.path.join(os.path.dirname(__file__), '.cache', 'ultralytics'))
os.environ.setdefault('OMP_NUM_THREADS', '4')
os.environ.setdefault('MKL_NUM_THREADS', '4')
import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

def main():
    import torch
    import ultralytics
    from ultralytics import YOLO
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument('--epochs', type=int, default=20)
    parser.add_argument('--name', default='yolo11n_real_v1')
    args = parser.parse_args()
    torch.set_num_threads(4)
    torch.set_num_interop_threads(2)
    data = root/'data/experiments/detection_v1'
    split = json.loads((data/'split.json').read_text())
    run_dir = root/'runs'/args.name
    if run_dir.exists():
        raise RuntimeError('Run already exists. Use a new name to preserve provenance.')
    model_path = root/'models/yolo11n.pt'
    model_path.parent.mkdir(exist_ok=True)
    model = YOLO(str(model_path))
    model_hash = hashlib.sha256(model_path.read_bytes()).hexdigest()
    run_dir.mkdir(parents=True)
    provenance = {'model':'YOLO11n, COCO pretrained, real-box fine-tuning',
        'pretrained_sha256': model_hash, 'split_fingerprint':split['fingerprint'],
        'torch':torch.__version__,'ultralytics':ultralytics.__version__,
        'python':sys.version,'platform':platform.platform(),'device':'cpu',
        'seed':42,'epochs_requested':args.epochs,'image_size':640,
        'label_source':'Public author-supplied dust/bird bounding boxes only',
        'limits':split['claim'],'test_used_during_training':False}
    (run_dir/'provenance.json').write_text(json.dumps(provenance,indent=2))
    print(json.dumps(provenance),flush=True)
    result = model.train(data=str(data/'dataset.yaml'),epochs=args.epochs,imgsz=640,batch=4,
        device='cpu',workers=0,seed=42,deterministic=True,optimizer='AdamW',lr0=0.001,
        patience=7,project=str(root/'runs'),name=args.name,exist_ok=True,
        pretrained=True,plots=True,save=True,cache=False,amp=False,
        mosaic=0.5,close_mosaic=5,degrees=10,translate=0.1,scale=0.3,fliplr=0.5,
        hsv_h=0.015,hsv_s=0.4,hsv_v=0.3,mixup=0.0,val=True)
    summary={'status':'training_complete','best_checkpoint':str(run_dir/'weights/best.pt'),
        'last_checkpoint':str(run_dir/'weights/last.pt'),'validation_results':result.results_dict,
        'split_fingerprint':split['fingerprint'],
        'coverage_claim':'Detector boxes locate stains. No verified real-pixel percentage accuracy implied.'}
    (run_dir/'training-summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary),flush=True)

if __name__ == '__main__':
    main()
