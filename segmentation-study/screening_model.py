"""Image-level screening. Its score is not a pixel reference or calibrated area."""
from pathlib import Path
import numpy as np,torch,timm
from PIL import Image
from safetensors.torch import load_file
ROOT=Path(__file__).resolve().parent
def load_encoder():
    model=timm.create_model('mobilenetv4_conv_small.e2400_r224_in1k',pretrained=False,num_classes=0)
    state=load_file(str(ROOT/'.cache/mobilenetv4/model.safetensors'));state.pop('classifier.weight',None);state.pop('classifier.bias',None)
    status=model.load_state_dict(state,strict=False)
    if status.missing_keys or status.unexpected_keys:raise RuntimeError(f'Unexpected screening checkpoint keys: {status}')
    model.eval()
    for p in model.parameters():p.requires_grad_(False)
    return model
def tensor(rgb):
    x=np.asarray(Image.fromarray(rgb).resize((224,224),Image.Resampling.BILINEAR)).astype('float32')/255
    x=(x-np.array([.485,.456,.406],dtype='float32'))/np.array([.229,.224,.225],dtype='float32')
    return torch.from_numpy(x.transpose(2,0,1).copy())
def score(rgb,encoder,classifier):
    with torch.inference_mode():embedding=encoder(tensor(rgb)[None]).numpy()
    return float(classifier.predict_proba(embedding)[0,1])
