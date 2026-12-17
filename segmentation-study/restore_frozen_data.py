"""Restore public files at frozen paths without changing any split or labels.

The compact submission includes inference examples and manifests, not the full
public corpora. Run this before retraining/evaluating all original cases.
"""
import concurrent.futures,hashlib,io,json,zipfile
from pathlib import Path
import requests,numpy as np
from PIL import Image
from acquire import main as acquire_archive
ROOT=Path(__file__).resolve().parent

def checked_path(relative):
    path=(ROOT/relative).resolve()
    if not path.is_relative_to(ROOT.resolve()):raise ValueError('Manifest path leaves the study folder.')
    path.parent.mkdir(parents=True,exist_ok=True);return path

def main():
    # Acquisition verifies the original archive SHA-256 before any restoration.
    acquire_archive()
    prepared=ROOT/'data/prepared_v2';manifest=json.loads((prepared/'manifest.json').read_text())
    with zipfile.ZipFile(ROOT/'data/raw/Translucent_Dataset.zip')as archive:
        for row in manifest['records']:
            image=checked_path('data/prepared_v2/'+row['image']);mask=checked_path('data/prepared_v2/'+row['mask'])
            raw=archive.read(row['sourceImage'])
            if hashlib.sha256(raw).hexdigest()!=row['imageSha256']:raise RuntimeError('Source photograph changed.')
            if not image.exists():Image.open(io.BytesIO(raw)).convert('RGB').save(image)
            binary=np.asarray(Image.open(io.BytesIO(archive.read(row['sourceImage'].replace('/Image/','/Mask/')))).convert('L'))>=128
            if hashlib.sha256((binary.astype('uint8')*255).tobytes()).hexdigest()!=row['maskSha256']:raise RuntimeError('Frozen binary mask differs.')
            if not mask.exists():Image.fromarray(binary.astype('uint8')*255).save(mask)
    tasks={}
    for folder,prefix in [('external_pvsdl','data/external_pvsdl/'),('adaptation_v1','data/adaptation_v1/'),('improvement_v2',''),('screening_v1','')]:
        path=ROOT/'data'/folder/'manifest.json'
        if not path.exists():continue
        data=json.loads(path.read_text());revision=data.get('revision','adb5be58b27d58f3631496df187817380b0b75de')
        for row in data['records']:
            relative=prefix+row['file']if prefix else row['image']
            tasks[relative]=(row['source'],row['sha256'],revision)
    def download(item):
        relative,(source,sha,revision)=item;path=checked_path(relative)
        if path.exists()and hashlib.sha256(path.read_bytes()).hexdigest()==sha:return
        response=requests.get(f'https://huggingface.co/datasets/asdmd/PVSDL_DATASET/resolve/{revision}/{source}',timeout=90);response.raise_for_status()
        if hashlib.sha256(response.content).hexdigest()!=sha:raise RuntimeError('Publisher file checksum changed: '+source)
        path.write_bytes(response.content)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:list(pool.map(download,tasks.items()))
    print('Restored frozen source pairs and',len(tasks),'public image paths; no split or label changed.')
if __name__=='__main__':main()
