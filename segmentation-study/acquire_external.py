"""Acquire a small independent public image-label cohort, never pixel ground truth."""
import hashlib,json,random,re
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parent
REVISION='adb5be58b27d58f3631496df187817380b0b75de'
def main():
    dest=ROOT/'data/external_pvsdl';dest.mkdir(parents=True,exist_ok=True)
    if (dest/'manifest.json').exists():
        frozen=json.loads((dest/'manifest.json').read_text())
        if frozen['revision']!=REVISION:raise RuntimeError('External cohort revision changed.')
        for row in frozen['records']:
            path=dest/row['file']
            if not path.exists():
                response=requests.get(f"https://huggingface.co/datasets/asdmd/PVSDL_DATASET/resolve/{REVISION}/{row['source']}",timeout=60);response.raise_for_status()
                if hashlib.sha256(response.content).hexdigest()!=row['sha256']:raise RuntimeError('Frozen external image checksum mismatch.')
                path.write_bytes(response.content)
            if hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:raise RuntimeError('External image content changed; preserve the frozen cohort.')
        print('Frozen external cohort verified:',len(frozen['records']),flush=True);return
    api='https://huggingface.co/api/datasets/asdmd/PVSDL_DATASET/revision/'+REVISION
    session=requests.Session();response=session.get(api,timeout=45);response.raise_for_status();metadata=response.json()
    revision=metadata['sha'];files=[r['rfilename'] for r in metadata.get('siblings',[])]
    candidates={0:[],1:[]}
    for name in files:
        label=re.search(r'_([01])\.(?:jpg|jpeg|png)$',name,re.I)
        if label and name.startswith('test/'):candidates[int(label[1])].append(name)
    print('Available labelled test images:',{k:len(v)for k,v in candidates.items()},flush=True)
    if not all(candidates.values()):raise RuntimeError('No suitable test images with filename labels. Do not infer labels from appearance.')
    if revision!=REVISION:raise RuntimeError('Unexpected publisher revision.')
    rows=[]
    for label,names in candidates.items():
        random.Random(42+label).shuffle(names)
        for name in names[:25]:
            url=f'https://huggingface.co/datasets/asdmd/PVSDL_DATASET/resolve/{revision}/{name}'
            r=session.get(url,timeout=60);r.raise_for_status();data=r.content
            key=hashlib.sha256(data).hexdigest();local=key+Path(name).suffix.lower()
            (dest/local).write_bytes(data);rows.append({'source':name,'file':local,'label':label,'sha256':key})
    manifest={'source':'https://huggingface.co/datasets/asdmd/PVSDL_DATASET','revision':revision,'license':'Dataset card declares MIT; individual-image provenance not independently verified.',
       'labelSource':'Publisher filename convention: 0 clean, 1 dirty. No independent pixel masks.',
       'role':'External image-level stress test only. Do not use for training, mask ground truth, model selection or cleaning economics.',
       'records':rows}
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2));(dest/'publisher-metadata.json').write_text(json.dumps(metadata,indent=2))
    print('Downloaded external image-label cohort:',len(rows),flush=True)
if __name__=='__main__':main()
