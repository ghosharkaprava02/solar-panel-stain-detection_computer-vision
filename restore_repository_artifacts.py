"""Restore original trained weights from versioned binary parts (no retraining)."""
import argparse,hashlib,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def restore(only=None):
    manifest=json.loads((ROOT/'MODEL_ARTIFACTS.json').read_text())
    for record in manifest['models']:
        if only and record['path'] not in only:continue
        target=(ROOT/record['path']).resolve()
        if not target.is_relative_to(ROOT):raise ValueError('Invalid model path')
        if target.exists() and sha(target)==record['sha256']:continue
        target.parent.mkdir(parents=True,exist_ok=True);temporary=target.with_name(target.name+'.restore-part')
        try:
            with temporary.open('wb') as out:
                for part in record['parts']:
                    source=(ROOT/part['path']).resolve()
                    if not source.is_relative_to(ROOT) or sha(source)!=part['sha256']:raise ValueError('Missing or changed model part: '+part['path'])
                    with source.open('rb') as f:
                        while data:=f.read(1024*1024):out.write(data)
            if temporary.stat().st_size!=record['bytes'] or sha(temporary)!=record['sha256']:raise ValueError('Reassembled checkpoint mismatch: '+record['path'])
            os.replace(temporary,target);print('Restored',record['path'])
        finally:
            if temporary.exists():temporary.unlink()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--app-only',action='store_true');a=p.parse_args()
    restore({'segmentation-study/runs/pilot_v2/unet_resnet34/best.pt','segmentation-study/runs/desolar_v1/segformer_b0_bce_dice_area/best.pt','segmentation-study/.cache/mobilenetv4/model.safetensors'} if a.app_only else None)
