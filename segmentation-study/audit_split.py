"""Additional independent leakage checks. Similarity flags are not duplicate proof."""
import hashlib,json,collections
from pathlib import Path
import cv2,numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent
def signature(path):
    rgb=Image.open(path).convert('RGB')
    a=np.asarray(rgb)
    exact=hashlib.sha256(str(rgb.size).encode()+a.tobytes()).hexdigest()
    gray=np.asarray(rgb.convert('L').resize((32,32),Image.Resampling.LANCZOS),dtype='float32')
    dct=cv2.dct(gray)[:8,:8].ravel()[1:]
    return exact,dct>np.median(dct)
def main():
    manifest=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text())
    source=[r for r in manifest['records']if r['kind']=='source_camera_candidate']
    sig={r['id']:signature(ROOT/'data/prepared_v2'/r['image']) for r in source}
    close=[];exact=[]
    for i,a in enumerate(source):
        for b in source[i+1:]:
            if a['split']==b['split']:continue
            if sig[a['id']][0]==sig[b['id']][0]:exact.append([a['id'],b['id']])
            distance=int(np.count_nonzero(sig[a['id']][1]!=sig[b['id']][1]))
            if distance<=4:close.append({'a':a['id'],'b':b['id'],'splits':[a['split'],b['split']],'hamming63':distance})
    mask_groups=collections.defaultdict(set)
    for r in manifest['records']:mask_groups[r['maskSha256']].add(r['split'])
    cohort=json.loads((ROOT/'data/external_pvsdl/manifest.json').read_text())
    external=[(r,signature(ROOT/'data/external_pvsdl'/r['file'])) for r in cohort['records']]
    source_hash={s[0]for s in sig.values()}
    report={'splitFingerprint':manifest['fingerprint'],'crossSplitExactDecodedSourceImages':exact,
      'crossSplitExactMaskGroups':sum(len(s)>1 for s in mask_groups.values()),'crossSplitSourcePhashCandidates':close,
      'externalDecodedImageMatchesToSourceSubset':[r['source']for r,s in external if s[0]in source_hash],
      'limits':'63-bit DCT similarity flags require interpretation; homogeneous panels can look similar. Same physical-panel identity may span capture days. This split tests held-out dates/pattern families, not established unseen-site or unseen-panel generalization.'}
    (ROOT/'data/prepared_v2/leakage-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if exact or report['crossSplitExactMaskGroups']:raise ValueError('Exact content leakage detected; results must not be reported as a clean split.')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
