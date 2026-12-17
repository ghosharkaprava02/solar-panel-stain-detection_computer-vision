"""Acquire original existing masks at a pinned Git commit, never upstream code."""
import concurrent.futures,hashlib,json,time
from pathlib import Path
from urllib.parse import quote
import requests
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data/soilingnet_v1'

def download(item,commit):
    folder,row=item;relative=folder+'/'+row['path'];path=DATA/relative
    def valid(blob):return hashlib.sha1(b'blob '+str(len(blob)).encode()+b'\0'+blob).hexdigest()==row['sha']
    if path.exists()and valid(path.read_bytes()):return
    url='https://raw.githubusercontent.com/ThomasGust/SoilingNet/'+commit+'/Dataset/'+quote(relative)
    for attempt in range(4):
        try:
            response=requests.get(url,timeout=45);response.raise_for_status();blob=response.content
            if not valid(blob):raise ValueError('Git blob checksum mismatch: '+relative)
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(blob);return
        except (requests.RequestException,ValueError):
            if attempt==3:raise
            time.sleep(1+attempt)

def main():
    source=json.loads((DATA/'source-tree.json').read_text());commit=source['commit']
    items=[(folder,row)for folder in ['images','labels']for row in source[folder]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8)as pool:list(pool.map(lambda item:download(item,commit),items))
    records=[]
    for row in source['images']:
        name=row['path'];mask=Path(name).stem+'_label_ground-truth.png'
        image=DATA/'images'/name;label=DATA/'labels'/mask
        if not label.exists():raise ValueError('Missing paired mask: '+mask)
        records.append({'id':Path(name).stem,'image':'images/'+name,'label':'labels/'+mask,'imageSha256':hashlib.sha256(image.read_bytes()).hexdigest(),'labelSha256':hashlib.sha256(label.read_bytes()).hexdigest()})
    result={'date':'2026-12-13','source':source['repository'],'commit':commit,'originalPairs':len(records),'upstreamStatement':'184 original images hand annotated by the dataset author; 1104 augmented copies are NOT counted as originals or downloaded.','scope':'Real-camera controlled-deposition DeepSolarEye photographs; not naturally accumulated multi-site field soiling. Shared original source with Translucent demands leakage audit.','rights':'Public repository has no explicit dataset licence identified. Local academic analysis only; do not silently relicense or bundle original image/mask files for public redistribution. Original DeepSolarEye terms remain applicable.','records':records}
    (DATA/'acquisition.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('Acquired',len(records),'original photograph/mask pairs; all 368 Git blob hashes verified.',flush=True)
if __name__=='__main__':main()
