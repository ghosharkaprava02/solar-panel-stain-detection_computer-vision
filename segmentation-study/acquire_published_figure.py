"""Acquire the existing open-access figure; no new masks are drawn."""
import json,hashlib
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parent;DEST=ROOT/'data/figure_reference_v1'
URL='https://mdpi-res.com/electronics/electronics-13-04859/article_deploy/html/images/electronics-13-04859-g016.png'
EXPECTED='b3617d62ee612982ccc948e11528622cbda66df13aa3e5b6e3af3d618b9031a4'
def main():
    DEST.mkdir(parents=True,exist_ok=True);path=DEST/'published-figure16.png'
    if not path.exists():
        response=requests.get(URL,timeout=90);response.raise_for_status()
        if len(response.content)>20_000_000:raise RuntimeError('Unexpected published figure size.')
        path.write_bytes(response.content)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=EXPECTED:raise RuntimeError('Published figure differs from the frozen diagnostic.')
    meta={'doi':'10.3390/electronics13244859','article':'https://www.mdpi.com/2079-9292/13/24/4859','figure':16,'url':URL,'sha256':EXPECTED,'licence':'Article CC BY 4.0; attribution applies to the published figure, not automatically its separately hosted archive.','scope':'Seven author-selected figure examples only, image and existing ground-truth rows. Not the complete 100-image external test set. Never used for training or threshold selection.'}
    if not (DEST/'source.json').exists():(DEST/'source.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    print('Published figure verified:',EXPECTED)
if __name__=='__main__':main()
