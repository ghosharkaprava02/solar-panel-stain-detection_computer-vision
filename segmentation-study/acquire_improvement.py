"""Add real dirty training labels and reserve an unused publisher-test cohort."""
import concurrent.futures,hashlib,json,random,re,time
from pathlib import Path
import requests
from acquire_adaptation import signature,close
ROOT=Path(__file__).resolve().parent;DEST=ROOT/'data/improvement_v2'
def main():
    DEST.mkdir(parents=True,exist_ok=True);config=json.loads((ROOT/'improvement-protocol.json').read_text())
    if (DEST/'manifest.json').exists():
        m=json.loads((DEST/'manifest.json').read_text())
        for r in m['records']:
            if hashlib.sha256((ROOT/r['image']).read_bytes()).hexdigest()!=r['sha256']:raise ValueError('Frozen image checksum changed.')
        print('Improvement data already frozen and verified.',flush=True);return
    prior=json.loads((ROOT/'data/adaptation_v1/manifest.json').read_text());diagnostic=json.loads((ROOT/'data/external_pvsdl/manifest.json').read_text());source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());meta=json.loads((ROOT/'data/external_pvsdl/publisher-metadata.json').read_text())
    if meta['sha']!=config['revision']:raise ValueError('Publisher revision mismatch.')
    used_names={r['source']for r in prior['records']+diagnostic['records']};seen=[];rows=[];excluded=[]
    for manifest,base in [(prior,ROOT/'data/adaptation_v1'),(diagnostic,ROOT/'data/external_pvsdl')]:
        for r in manifest['records']:seen.append(signature((base/r['file']).read_bytes()))
    # Check every original prepared image, not only source-camera candidates.
    source_hashes=set()
    for r in source['records']:
        sig=signature((ROOT/'data/prepared_v2'/r['image']).read_bytes());source_hashes.add(sig[0])
        if r['kind']=='source_camera_candidate':seen.append(sig)
    for r in prior['records']:
        if r['split'] in ['train_negative','val_classification']:
            rows.append({**r,'image':str(Path('data/adaptation_v1')/r['file']),'split':'train_clean'if r['split']=='train_negative'else'val_classification'})
    def download(name):
        for attempt in range(3):
            try:
                url=f"https://huggingface.co/datasets/asdmd/PVSDL_DATASET/resolve/{config['revision']}/{name}"
                response=requests.get(url,timeout=60);response.raise_for_status();data=response.content;sha=hashlib.sha256(data).hexdigest();local=DEST/(sha+Path(name).suffix.lower());local.write_bytes(data)
                return name,local,sha,signature(data)
            except requests.RequestException:
                if attempt==2:raise
                time.sleep(1+attempt)
    groups=[('fresh_test','test',0,config['freshTestPerClass']),('fresh_test','test',1,config['freshTestPerClass']),('train_dirty','train',1,config['realDirtyTrainingImages'])]
    for index,(split,prefix,label,target)in enumerate(groups):
        candidates=[r['rfilename']for r in meta['siblings']if r['rfilename'].startswith(prefix+'/')and re.search(fr'_{label}\.(?:jpg|jpeg|png)$',r['rfilename'],re.I)and r['rfilename']not in used_names]
        random.Random(config['seed']+index).shuffle(candidates);count=0;cursor=0
        while count<target and cursor<len(candidates):
            batch=candidates[cursor:cursor+16];cursor+=len(batch)
            with concurrent.futures.ThreadPoolExecutor(max_workers=6)as pool:downloads=list(pool.map(download,batch))
            for name,local,sha,sig in downloads:
                if count>=target:break
                if sig[0]in source_hashes or any(close(sig,s)for s in seen):excluded.append({'source':name,'reason':'Exact/close image match to another cohort.'});continue
                seen.append(sig);used_names.add(name);rows.append({'source':name,'image':str(local.relative_to(ROOT)),'sha256':sha,'decodedSha256':sig[0],'split':split,'label':label});count+=1
            print(split,label,count,'/',target,flush=True)
        if count!=target:raise RuntimeError(f'Insufficient independent unused {prefix}/{label} images: {count}/{target}; no fabricated holdout.')
    out={'revision':config['revision'],'source':'https://huggingface.co/datasets/asdmd/PVSDL_DATASET','config':config,'records':rows,'excluded':excluded,'scope':'Publisher image labels; source/site independence and label accuracy unverified. New test excludes prior diagnostic and test cohorts.'}
    out['fingerprint']=hashlib.sha256(json.dumps(out,sort_keys=True).encode()).hexdigest();(DEST/'manifest.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('IMPROVEMENT_DATA_FROZEN',out['fingerprint'],flush=True)
if __name__=='__main__':main()
