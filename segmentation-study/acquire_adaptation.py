"""Public clean negatives, new validation and fresh image-label test, no new drawing."""
import concurrent.futures,hashlib,io,json,random,re,time
from pathlib import Path
import requests,cv2,numpy as np
from PIL import Image,ImageOps
ROOT=Path(__file__).resolve().parent;DEST=ROOT/'data/adaptation_v1'
def signature(data):
    im=ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert('RGB');im.load()
    exact=hashlib.sha256(str(im.size).encode()+im.tobytes()).hexdigest()
    gray=np.asarray(im.convert('L').resize((32,32),Image.Resampling.LANCZOS),dtype='float32')/255
    dct=cv2.dct(gray)[:8,:8].ravel()[1:];bits=dct>np.median(dct)
    return exact,bits,gray
def close(a,b):
    return a[0]==b[0]or(np.count_nonzero(a[1]!=b[1])<=2 and np.sqrt(np.mean((a[2]-b[2])**2))<=.03)
def main():
    DEST.mkdir(parents=True,exist_ok=True)
    if (DEST/'manifest.json').exists():
        m=json.loads((DEST/'manifest.json').read_text())
        for row in m['records']:
            if hashlib.sha256((DEST/row['file']).read_bytes()).hexdigest()!=row['sha256']:raise ValueError('Frozen adaptation file changed.')
        print('Frozen adaptation cohort verified.',flush=True);return
    config=json.loads((ROOT/'adaptation-protocol.json').read_text());revision=config['revision']
    metadata=json.loads((ROOT/'data/external_pvsdl/publisher-metadata.json').read_text())
    if metadata['sha']!=revision:raise ValueError('Wrong publisher revision.')
    diagnostic=json.loads((ROOT/'data/external_pvsdl/manifest.json').read_text())
    source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text())
    signatures=[signature((ROOT/'data/external_pvsdl'/r['file']).read_bytes())for r in diagnostic['records']]
    signatures += [signature((ROOT/'data/prepared_v2'/r['image']).read_bytes())for r in source['records']if r['kind']=='source_camera_candidate']
    diagnostic_names={r['source']for r in diagnostic['records']};names=[r['rfilename']for r in metadata['siblings']];rows=[];excluded=[]
    def download(name):
        for attempt in range(3):
            try:
                url=f'https://huggingface.co/datasets/asdmd/PVSDL_DATASET/resolve/{revision}/{name}'
                response=requests.get(url,timeout=60);response.raise_for_status();data=response.content
                sig=signature(data);sha=hashlib.sha256(data).hexdigest();file=sha+Path(name).suffix.lower();(DEST/file).write_bytes(data)
                return name,file,sha,sig
            except requests.RequestException:
                if attempt==2:raise
                time.sleep(1+attempt)
    groups=[('test_classification','test',0,50),('test_classification','test',1,50),('val_classification','val',0,25),('val_classification','val',1,25),('train_negative','train',0,128)]
    for index,(split,publisher_split,label,target)in enumerate(groups):
        candidates=[n for n in names if n.startswith(publisher_split+'/')and re.search(fr'_{label}\.(?:jpg|jpeg|png)$',n,re.I)and n not in diagnostic_names]
        random.Random(config['seed']+index).shuffle(candidates);count=0;cursor=0
        while count<target and cursor<len(candidates):
            batch=candidates[cursor:cursor+24];cursor+=len(batch)
            with concurrent.futures.ThreadPoolExecutor(max_workers=6)as pool:downloads=list(pool.map(download,batch))
            for name,file,sha,sig in downloads:
                if count>=target:break
                if any(close(sig,prior)for prior in signatures):excluded.append({'source':name,'reason':'Exact decoded or close perceptual match to an earlier cohort/source image.'});continue
                signatures.append(sig);rows.append({'source':name,'file':file,'sha256':sha,'decodedSha256':sig[0],'split':split,'label':label,'labelSource':'Publisher filename clean/dirty class; not a positive stain mask.'});count+=1
            print(split,'label',label,'accepted',count,'of',target,flush=True)
        if count<target:raise RuntimeError(f'Not enough independent candidates for {split}/{label}: {count}/{target}. Do not invent samples.')
    manifest={'source':'https://huggingface.co/datasets/asdmd/PVSDL_DATASET','revision':revision,'protocol':config,'records':rows,'excluded':excluded,
      'scope':'Fresh image-label holdout and weak clean-negative training masks. Same-site independence and publisher label correctness are not independently established.'}
    manifest['fingerprint']=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
    (DEST/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');print('ADAPTATION_DATA_FROZEN',manifest['fingerprint'],flush=True)
if __name__=='__main__':main()
