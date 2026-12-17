"""Download the authors' anonymous public Box release; no accounts or labels."""
import hashlib,json,time
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/desolar_v1'
SHARED='89l7w5g5geeuhg9578wsc7998pdogjlu'
EXPECTED_SHA256='9713789620249a44ce915e2471b5089e9d91ec343a77173227332bbd1cd70be2'

def main():
    DATA.mkdir(exist_ok=True);path=DATA/'solarPV.zip';expected=766573515
    if path.exists():
        with path.open('rb')as handle:cached_sha=hashlib.file_digest(handle,'sha256').hexdigest()
        if path.stat().st_size!=expected or cached_sha!=EXPECTED_SHA256:raise ValueError('Existing archive differs from the pinned release; preserve it and use a new dataset version rather than silently replacing inputs.')
        print('Original De-Solar ZIP already present; pinned size and SHA-256 verified.');return
    url='https://uark.box.com/index.php'
    params={'rm':'box_download_shared_file','shared_name':SHARED,'file_id':'f_1871848734970'}
    with requests.get(url,params=params,stream=True,timeout=(20,180))as response:
        response.raise_for_status();print('Public Box download response',response.status_code,response.headers.get('Content-Type'),flush=True)
        if 'text/'in response.headers.get('Content-Type',''):raise ValueError('Public download did not return an archive; no login or access gate will be bypassed.')
        sha=hashlib.sha256();size=0;started=time.time();last=0;part=path.with_suffix('.zip.part')
        with part.open('wb')as handle:
            for chunk in response.iter_content(1024*1024):
                if not chunk:continue
                handle.write(chunk);sha.update(chunk);size+=len(chunk)
                if size-last>=50*1024*1024:print('Downloaded',round(size/1024**2),'MiB; seconds',round(time.time()-started),flush=True);last=size
        if size!=expected:raise ValueError('Size does not match public folder metadata: '+str(size))
        if sha.hexdigest()!=EXPECTED_SHA256:raise ValueError('Archive differs from the pinned release SHA-256. No frozen dataset overwritten.')
        with part.open('rb')as handle:signature=handle.read(4)
        if signature!=b'PK\x03\x04':raise ValueError('Invalid ZIP signature')
        part.rename(path)
        record={'date':'2026-12-13','repository':'https://github.com/UARK-AICV/SolarFormerPlusPlus','commit':'96b6980f44d1875f65ff70d25c98e770e11b2148','sharedFolder':'https://uark.box.com/s/'+SHARED,'publicFileId':'1871848734970','file':'solarPV.zip','bytes':size,'sha256':sha.hexdigest(),'scope':'Author public UAV obstruction dataset. Counts, class definitions, source grouping and camera provenance must be audited before training.','rights':'No explicit dataset redistribution licence identified yet; local academic analysis with attribution. Do not bundle source data in a public package without clarifying terms.'}
        (DATA/'source.json').write_text(json.dumps(record,indent=2));print('DE_SOLAR_DOWNLOAD_COMPLETE',size,sha.hexdigest(),flush=True)
if __name__=='__main__':main()
