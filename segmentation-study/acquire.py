"""Acquire authors' public research release; inspect archive before extraction."""
import hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
EXPECTED_SHA256='e727cb5132cba8c0df8e47942914f33e36f437de19d00c66d51f9e4674b4f6e3'
def main():
    import gdown
    raw=ROOT/'data/raw';raw.mkdir(parents=True,exist_ok=True)
    file=raw/'Translucent_Dataset.zip'
    if not file.exists():
        result=gdown.download(id='15JtNU2KmwBm5VF9tfTvfnc8i_zTbg1Yd',output=str(file),quiet=False,resume=True)
        if not result:raise RuntimeError('Public source download unavailable; no login/annotation workaround fabricated.')
    with file.open('rb')as handle:sha=hashlib.file_digest(handle,'sha256').hexdigest()
    if sha!=EXPECTED_SHA256:raise RuntimeError('Public archive differs from the frozen study version; do not silently mix releases.')
    with zipfile.ZipFile(file) as z:
        files=[{'path':i.filename,'bytes':i.file_size} for i in z.infolist() if not i.is_dir()]
        if any('..' in Path(r['path']).parts or Path(r['path']).is_absolute() for r in files):raise RuntimeError('Unsafe archive paths.')
    report={'source':'https://translucentdata.github.io/Tanslucentdata.github.io/',
        'paper':'https://doi.org/10.3390/electronics13244859','download':'https://drive.google.com/file/d/15JtNU2KmwBm5VF9tfTvfnc8i_zTbg1Yd/view',
        'bytes':file.stat().st_size,'sha256':sha,
        'description':'Authors describe generated translucent soiling images. Do not call these independent real observations.',
        'licence':'Authors public research release; inspect included terms. Article CC BY does not automatically establish archive redistribution rights.',
        'files':files}
    (raw/'archive-audit.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'bytes':report['bytes'],'files':len(files),'sample':files[:25]},indent=2))
if __name__=='__main__':main()
