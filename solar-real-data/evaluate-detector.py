"""Evaluate frozen best weights; no annotation or user interaction required."""
import os
os.environ.setdefault('YOLO_CONFIG_DIR',os.path.join(os.path.dirname(__file__),'.cache','ultralytics'))
import argparse,json,hashlib
from pathlib import Path
import numpy as np

def json_value(value):
    if isinstance(value,np.ndarray):return value.tolist()
    if isinstance(value,np.generic):return value.item()
    raise TypeError(f'Unsupported JSON value: {type(value).__name__}')

def main():
    import torch
    from ultralytics import YOLO
    torch.set_num_threads(4)
    root=Path(__file__).resolve().parent
    parser=argparse.ArgumentParser();parser.add_argument('--run',default='yolo11n_real_v1');args=parser.parse_args()
    run=root/'runs'/args.run
    weights=run/'weights/best.pt'
    model=YOLO(str(weights))
    split=json.loads((root/'data/experiments/detection_v1/split.json').read_text())
    metrics={}
    for name in ['val','test']:
        result=model.val(data=str(root/'data/experiments/detection_v1/dataset.yaml'),split=name,imgsz=640,
            batch=4,device='cpu',workers=0,plots=True,conf=.001,iou=.7,max_det=100,
            project=str(run/'evaluation'),name=name,exist_ok=True)
        metrics[name]={'aggregate':result.results_dict,'perClass':result.summary(),'speed':result.speed}
    images=[]
    for r in split['records']:
        if r['split']=='train':continue
        image=root/'data/experiments/detection_v1/images'/r['split']/(r['id']+'.jpg')
        result=model.predict(str(image),imgsz=640,device='cpu',conf=.001,iou=.7,max_det=100,verbose=False)[0]
        boxes=result.boxes
        predictions=[{'x1':float(x[0]),'y1':float(x[1]),'x2':float(x[2]),'y2':float(x[3]),'score':float(score),'classId':int(cls)} for x,score,cls in zip(boxes.xyxyn.tolist(),boxes.conf.tolist(),boxes.cls.tolist())]
        truth=[{'x1':b['x']-b['width']/2,'y1':b['y']-b['height']/2,'x2':b['x']+b['width']/2,'y2':b['y']+b['height']/2,'classId':b['classId']} for b in r['boxes']]
        images.append({'id':r['id'],'split':r['split'],'group':r['group'],'truth':truth,'predictions':predictions,'speed':result.speed})
        # Qualitative outputs are generated after training/model selection, not used to tune test performance.
        if r['split']=='test':
            dest=run/'test-overlays';dest.mkdir(exist_ok=True)
            result.save(str(dest/(r['id']+'.jpg')))
    (run/'metrics.json').write_text(json.dumps(metrics,indent=2,default=json_value))
    (run/'predictions.json').write_text(json.dumps({'modelSha256':hashlib.sha256(weights.read_bytes()).hexdigest(),'splitFingerprint':split['fingerprint'],'images':images},indent=2))
    exported=model.export(format='onnx',imgsz=640,opset=17,simplify=False,dynamic=False,nms=False,device='cpu')
    (run/'export.json').write_text(json.dumps({'onnx':str(exported),'sha256':hashlib.sha256(Path(exported).read_bytes()).hexdigest()},indent=2))
    print(json.dumps(metrics,indent=2,default=json_value))

if __name__=='__main__':main()
