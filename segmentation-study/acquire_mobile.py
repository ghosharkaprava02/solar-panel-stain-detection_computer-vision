import json,hashlib
from pathlib import Path
import requests
from safetensors import safe_open
from models import build
import torch
root=Path(__file__).resolve().parent;dest=root/'.cache/mobilenetv4';dest.mkdir(parents=True,exist_ok=True)
repo='timm/mobilenetv4_conv_small.e2400_r224_in1k';file=dest/'model.safetensors'
revision='331fb803779522b685cf942e15f914fb6741c1eb'
expected='7a7102ec18f62bbfb555b6fe829bbb5af749516b84174926c29ffdfdfc03aec4'
if not file.exists():
    r=requests.get(f'https://huggingface.co/{repo}/resolve/{revision}/model.safetensors?download=true',timeout=60);r.raise_for_status();file.write_bytes(r.content)
    with safe_open(str(file),framework='pt')as f:assert len(list(f.keys()))>10
    (dest/'source.json').write_text(json.dumps({'repository':repo,'revision':revision,'sha256':hashlib.sha256(r.content).hexdigest(),'licence':'apache-2.0 as model card declares'},indent=2))
with file.open('rb')as handle:
    if hashlib.file_digest(handle,'sha256').hexdigest()!=expected:raise RuntimeError('MobileNetV4 checkpoint differs from frozen source.')
torch.set_num_threads(2);m=build('upernet_mobilenetv4',True).eval()
with torch.inference_mode():y=m(torch.zeros(2,3,128,128))
assert y.shape==(2,1,128,128) and torch.isfinite(y).all()
print('MobileNetV4 segmentation output verified',tuple(y.shape),sum(p.numel()for p in m.parameters()))
