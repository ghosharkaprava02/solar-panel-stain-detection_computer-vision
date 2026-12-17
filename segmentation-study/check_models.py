import os
from pathlib import Path
root=Path(__file__).resolve().parent
os.environ['TORCH_HOME']=str(root/'.cache/torch');os.environ['HF_HOME']=str(root/'.cache/huggingface')
import torch,json
from models import build,MODELS
torch.set_num_threads(2)
results=[]
for name in MODELS:
    print('Loading public pretrained weights:',name,flush=True)
    model=build(name,True).eval()
    with torch.inference_mode():out=model(torch.zeros(2,3,128,128))
    assert out.shape==(2,1,128,128) and torch.isfinite(out).all()
    results.append({'name':name,'shape':list(out.shape),'parameters':sum(p.numel() for p in model.parameters())});print(results[-1],flush=True)
    del model
(root/'model-checks.json').write_text(json.dumps(results,indent=2))
