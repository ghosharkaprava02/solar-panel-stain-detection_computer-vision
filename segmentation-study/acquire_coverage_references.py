"""Retrieve original CC BY 4.0 measurement data; never modify the source tables."""
import json,hashlib,zipfile
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parent;DEST=ROOT/'data/microscopy_rr2';DATASET='sss2jf7t9g'
def main():
    DEST.mkdir(parents=True,exist_ok=True);manifest=DEST/'manifest.json'
    if manifest.exists():
        d=json.loads(manifest.read_text())
        for r in d['records']:
            if hashlib.sha256((DEST/r['local']).read_bytes()).hexdigest()!=r['sha256']:raise RuntimeError('Reference checksum mismatch.')
        print('Frozen published measurement files verified:',len(d['records']));return
    headers={'Accept':'application/vnd.mendeley-public-dataset.1+json'}
    response=requests.get(f'https://data.mendeley.com/public-api/datasets/{DATASET}/folders/1',timeout=60);response.raise_for_status();folders=response.json();(DEST/'folders.json').write_text(json.dumps(folders,indent=2),encoding='utf-8')
    records=[]
    for folder in folders:
        if folder['name']not in ['Micrographs RR2','Tables RR2','ImageJ Methods','GreS_A']:continue
        response=requests.get(f'https://data.mendeley.com/public-api/datasets/{DATASET}/files',params={'folder_id':folder['id'],'version':1,'$start':0,'$limit':1000},headers=headers,timeout=60);response.raise_for_status()
        for r in response.json():
            if Path(r['filename']).suffix.lower()not in ['.bmp','.csv','.ijm','.txt','.pdf']:continue
            detail=r['content_details'];records.append({'name':r['filename'],'folder':folder['name'],'id':r['id'],'url':detail['download_url'],'sha256':detail['sha256_hash'],'bytes':detail['size'],'local':folder['id']+'/'+r['filename']})
    # The repository's official Download All route works anonymously even when
    # individual file routes return an interactive browser challenge.
    archive=DEST/'published-v1.zip'
    if not archive.exists():
        response=requests.get(f'https://data.mendeley.com/public-api/zip/{DATASET}/download/1',timeout=90);response.raise_for_status()
        if len(response.content)>100_000_000:raise RuntimeError('Unexpected reference archive size.')
        archive.write_bytes(response.content)
    with zipfile.ZipFile(archive)as z:
        for r in records:
            matches=[n for n in z.namelist()if Path(n).name==r['name']]
            if len(matches)!=1:raise RuntimeError('Ambiguous original file in reference ZIP: '+r['name'])
            if z.getinfo(matches[0]).file_size!=r['bytes']:raise RuntimeError('Reference file size changed.')
            raw=z.read(matches[0]);path=DEST/r['local'];path.parent.mkdir(exist_ok=True)
            if hashlib.sha256(raw).hexdigest()!=r['sha256']:raise RuntimeError('Published reference file changed: '+r['name'])
            path.write_bytes(raw)
    d={'source':'https://data.mendeley.com/datasets/sss2jf7t9g/1','doi':'10.17632/sss2jf7t9g.1','licence':'CC BY 4.0, publisher record','referenceScope':'Expert particle area measurements on eight real-glass dark-field micrographs; not RGB panel stain masks.','records':records}
    d['fingerprint']=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest();manifest.write_text(json.dumps(d,indent=2),encoding='utf-8');print('Published files downloaded and checksummed:',len(records),d['fingerprint'])
if __name__=='__main__':main()
