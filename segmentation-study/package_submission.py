"""Assemble a compact, checksummed academic review copy; never publish it."""
import hashlib,json,shutil,zipfile,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parent;WORK=ROOT.parent;DEST=WORK/'output/submission/SolarSight';STUDY=DEST/'segmentation-study'

def copy(path,relative=None):
    path=Path(path)
    if not path.is_file():raise FileNotFoundError(path)
    target=DEST/(relative or path.relative_to(WORK));target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)

def stage():
    DEST.mkdir(parents=True,exist_ok=True)
    for p in ROOT.iterdir():
        if p.is_file()and p.suffix in ['.py','.ps1','.md','.json','.txt','.mjs','.log']and p.name not in ['server.log']:copy(p)
    for p in (ROOT/'web').rglob('*'):
        if p.is_file():copy(p)
    for p in (ROOT/'submission').rglob('*'):
        if p.is_file():copy(p)
    for folder in ['prepared_v2','external_pvsdl','adaptation_v1','improvement_v2','screening_v1','verification']:
        for p in (ROOT/'data'/folder).glob('*.json'):copy(p)
    source=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());rows=sorted([r for r in source['records']if r['split']=='test'],key=lambda r:r['stainFraction']);example=rows[len(rows)//2]
    for field in ['image','mask']:copy(ROOT/'data/prepared_v2'/example[field])
    copy(ROOT/'data/external_pvsdl/daa0dda3db5bcf6d28134addbb7afb401738f121b61f9aecd74912e3bab0f999.jpg')
    copy(ROOT/'data/verification/clean.jpg')
    for p in (ROOT/'runs').rglob('*'):
        if not p.is_file():continue
        rel=p.relative_to(ROOT/'runs')
        if rel.parts[0]in ['app','pilot_v1','example']:continue
        if p.suffix in ['.json','.md']:copy(p)
        elif p.suffix=='.png'and len(rel.parts)==2:copy(p)
        elif p.name=='best.pt'and rel.parts[0]=='pilot_v2':copy(p)
        elif p.name=='classifier.joblib'and rel.parts[0]in ['pixel_model_v1','screening_v1']:copy(p)
    for file in ['model.safetensors','source.json']:copy(ROOT/'.cache/mobilenetv4'/file)
    copy(WORK/'PROJECT_TRACKER.md');copy(WORK/'output/pdf/SolarSight_Technical_Report.pdf')
    (DEST/'START_HERE.md').write_text('''# SolarSight submission package

Author: Arkaprava Ghosh. WCTE / master\'s computer-vision project. 9 December 2026.

1. Read output/pdf/SolarSight_Technical_Report.pdf and segmentation-study/USER_GUIDE.md.
2. On a new Windows computer install Python 3.12, then run segmentation-study/setup-solarsight.ps1 once with Internet access.
3. Run segmentation-study/start-solarsight.ps1 and open http://127.0.0.1:4180 . Included trained models do not need retraining.
4. Choose a photograph or example, analyse the entire image, or optionally select four corners of one flat panel for perspective-corrected coverage.
5. See segmentation-study/RUNBOOK.md for full public-data restoration, training, evaluation and tests. Most original photographs are omitted from this compact review package; frozen manifests/checksums are retained.

Both operating profiles are validated research settings, not guarantees for arbitrary photographs. Source-domain pixel metrics and public real-image class metrics have different scopes. Independent true stain-area accuracy on new real photographs is unresolved. The technical report is a dissertation-support draft; university-specific format, required length and declarations remain unconfirmed.

Earlier synthetic U-Net and real UAV YOLO work remains preserved separately in the original project workspace; this portable package contains the current segmentation study. Third-party sources/rights are documented in segmentation-study/NOTICE_DATA_AND_MODELS.md. This package was prepared locally, not publicly published.
''',encoding='utf-8')
    print('Staged application:',DEST)

def seal():
    files=[]
    for p in sorted(DEST.rglob('*')):
        relative=p.relative_to(DEST)
        transient='__pycache__'in relative.parts or relative.parts[:3]==('segmentation-study','runs','app')
        if p.is_file()and p.name!='PACKAGE_MANIFEST.json'and not transient:
            with p.open('rb')as handle:sha=hashlib.file_digest(handle,'sha256').hexdigest()
            files.append({'path':p.relative_to(DEST).as_posix(),'bytes':p.stat().st_size,'sha256':sha})
    manifest={'author':'Arkaprava Ghosh','prepared':'2026-12-09','scope':'Local academic software/evidence review; no public publication. Independent real-photo stain-area accuracy remains unverified.','files':files}
    (DEST/'PACKAGE_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    archive=DEST.parent/'SolarSight_Submission.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5)as z:
        for record in files:z.write(DEST/record['path'],'SolarSight/'+record['path'])
        z.write(DEST/'PACKAGE_MANIFEST.json','SolarSight/PACKAGE_MANIFEST.json')
    with zipfile.ZipFile(archive)as z:
        bad=z.testzip()
        if bad:raise RuntimeError('ZIP CRC failure: '+bad)
        assert len(z.infolist())==len(files)+1
        for record in files:
            if hashlib.sha256(z.read('SolarSight/'+record['path'])).hexdigest()!=record['sha256']:raise RuntimeError('ZIP member checksum mismatch: '+record['path'])
    with archive.open('rb')as h:sha=hashlib.file_digest(h,'sha256').hexdigest()
    audit={'archive':archive.name,'bytes':archive.stat().st_size,'sha256':sha,'files':len(files)+1,'zipCRC':'passed'}
    (DEST.parent/'PACKAGE_CHECK.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seal',action='store_true');args=p.parse_args()
    if args.seal:seal()
    else:stage()
