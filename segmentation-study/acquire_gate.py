"""Pinned publisher corpus for supervised clean/dirty screening, no new labels."""
import concurrent.futures,json,re,hashlib,time
from pathlib import Path
import requests
from acquire_adaptation import signature,close
ROOT=Path(__file__).resolve().parent;DEST=ROOT/'data/screening_v1'
def main():
    DEST.mkdir(parents=True,exist_ok=True)
    if (DEST/'manifest.json').exists():print('Screening manifest already frozen.');return
    config=json.loads((ROOT/'gate-protocol.json').read_text());meta=json.loads((ROOT/'data/external_pvsdl/publisher-metadata.json').read_text());previous=set();known={}
    for path,base in [('data/external_pvsdl/manifest.json','data/external_pvsdl'),('data/adaptation_v1/manifest.json','data/adaptation_v1'),('data/improvement_v2/manifest.json',None)]:
        m=json.loads((ROOT/path).read_text())
        for r in m['records']:
            image=ROOT/r['image']if base is None else ROOT/base/r['file'];known[r['source']]=image
            if r.get('split')in ['test_classification','fresh_test']or base=='data/external_pvsdl':previous.add(r['source'])
    candidates=[]
    for r in meta['siblings']:
        name=r['rfilename'];label=re.search(r'_([01])\.(?:jpg|jpeg|png)$',name,re.I);split=name.split('/')[0]
        if label and split in ['train','val','test']:candidates.append((name,split,int(label[1])))
    def get(item):
        name,split,label=item
        if name in known:path=known[name];data=path.read_bytes()
        else:
            for attempt in range(3):
                try:
                    response=requests.get(f"https://huggingface.co/datasets/asdmd/PVSDL_DATASET/resolve/{config['revision']}/{name}",timeout=60);response.raise_for_status();data=response.content;break
                except requests.RequestException:
                    if attempt==2:raise
                    time.sleep(1+attempt)
            sha=hashlib.sha256(data).hexdigest();path=DEST/(sha+Path(name).suffix.lower());path.write_bytes(data)
        return {'source':name,'split':split,'label':label,'image':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(data).hexdigest(),'previouslyEvaluated':name in previous},signature(data)
    downloaded=[]
    for start in range(0,len(candidates),60):
        with concurrent.futures.ThreadPoolExecutor(max_workers=6)as pool:downloaded.extend(pool.map(get,candidates[start:start+60]))
        print('Screening photos available',len(downloaded),'/',len(candidates),flush=True)
    # Freeze evaluation priority before training, retaining test then validation then train.
    rows=[];excluded=[];seen=[]
    for split in ['test','val','train']:
        for row,sig in sorted(downloaded,key=lambda p:p[0]['source']):
            if row['split']!=split:continue
            matches=[prior for prior,old in seen if close(sig,old)]
            if matches:excluded.append({'source':row['source'],'matches':matches[:3],'reason':'Exact or very-close image across/within publisher cohorts.'});continue
            rows.append(row);seen.append((row['source'],sig))
    source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());source_rows=[r for r in source['records']if r['kind']=='source_camera_candidate']
    for original in source_rows:
        im=(ROOT/'data/prepared_v2'/original['image']).read_bytes();sig=signature(im)
        matches=[r['source']for r,old in downloaded if close(sig,old)]
        if matches:raise ValueError('Source pixel benchmark overlaps the screening corpus; audit before fitting.')
    out={'source':'https://huggingface.co/datasets/asdmd/PVSDL_DATASET','revision':config['revision'],'records':rows,'excluded':excluded,'previouslyEvaluatedSourceNames':sorted(previous),'scope':'Publisher classes only. Prior test use disclosed. Same physical site independence not established.'}
    out['fingerprint']=hashlib.sha256(json.dumps(out,sort_keys=True).encode()).hexdigest();(DEST/'manifest.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('SCREENING_DATA_FROZEN',out['fingerprint'],flush=True)
if __name__=='__main__':main()
