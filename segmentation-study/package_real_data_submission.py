"""A separately dated local review copy; preserve both earlier archives."""
import argparse,hashlib,json,zipfile
from pathlib import Path
import package_coverage_submission as prior
ROOT=Path(__file__).resolve().parent;NAME='SolarSight_Real_Images_2026-12-14';DEST=ROOT.parent/'output/submission'/NAME

def read(p):return json.loads(Path(p).read_text())
def stage():
    prior.DEST=DEST;prior.NAME=NAME;prior.stage();copy=prior.base.copy
    for folder in ['soilingnet_v1','desolar_v1']:
        for file in (ROOT/'data'/folder).glob('*.json'):copy(file)
        for file in (ROOT/'data'/folder).glob('author-config-*.txt'):copy(file)
    result=read(ROOT/'runs/desolar_v1/results.json')
    for candidate in result['selection']['candidates']:copy(ROOT/candidate['checkpoint'])
    soil=read(ROOT/'runs/soilingnet_v1/selection.json');copy(ROOT/soil['selected']['checkpoint'])
    manifest=read(ROOT/'data/desolar_v1/manifest.json');rows=sorted([r for r in manifest['records']if r['included']and r['split']=='test'and r['category']=='Dirt'],key=lambda r:r['stainFraction']);demo=rows[len(rows)//2]
    # A single credited, derived pair supports local academic software review.
    # Full author corpora/ZIPs are deliberately not bundled or publicly uploaded.
    for key in ['image','mask']:copy(ROOT/'data/desolar_v1'/demo[key])
    copy(ROOT.parent/'output/pdf/SolarSight_Real_Image_Validation_Addendum.pdf')
    copy(ROOT.parent/'output/pdf/SolarSight_Guide_Explanation_2026-12-14.pdf')
    copy(ROOT.parent/'output/presentations/SolarSight_Guide_Review_2026-12-14.pptx')
    (DEST/'START_HERE.md').write_text('''# SolarSight: real-image coverage review

Arkaprava Ghosh | WCTE | 14 December 2026

1. Read output/pdf/SolarSight_Real_Image_Validation_Addendum.pdf first. Earlier reports are preserved as historical stages.
2. On a new Windows computer install Python3.12, run segmentation-study/setup-solarsight.ps1 once with Internet access, then segmentation-study/start-solarsight.ps1. Open http://127.0.0.1:4180 . No retraining or Anaconda is required for inference.
3. Choose Try real UAV panel, then Analyse photograph. This demonstration selects the optional Real UAV panel coverage (research) profile and compares with an existing author mask. To compare the same photo using the earlier model, choose Balanced in Detection options and analyse again.
4. For uploads use a close panel view, or optionally select four outer corners of a flat panel. No brush labels are required. An uploaded image has no invented reference percentage. Check the overlay and orientation sensitivity; these are not confidence limits. Cleaning review thresholds remain illustrative.
5. See segmentation-study/USER_GUIDE.md, RUNBOOK.md, REAL_DATA_PROGRESS.json and the model/data cards. Full source data and most regenerable crops are omitted. The supplied acquisition and preparation scripts restore missing derived files from the frozen source/manifests without changing splits. Science tests requiring all data need that restoration; quick app API tests use the included examples/models.

The real UAV study audits3,145 existing pairs, excludes1,014 related training frames, and evaluates628 publisher-test crops in159 approximate groups. These are author-ROI-assisted panel crops with residual sequence/configuration correlation, not628 independent installations. The optional profile is target-validated research; global guard failures are retained and the earlier defaults remain available. The separate184-photo SoilingNet study shares DeepSolarEye origin with earlier data.

Source masks and imagery remain attributed to their authors. This is a local academic review copy, not a blanket source-data redistribution licence. See segmentation-study/NOTICE_DATA_AND_MODELS.md. No public publication or external upload was performed. The9 and11 December ZIPs remain unchanged. Package verification uses the existing Python environment and is not a fresh-machine pip-install certification. University-specific dissertation requirements remain unconfirmed.
''',encoding='utf-8');print('Real-image review copy staged:',DEST)

def seal():
    files=[]
    for path in sorted(DEST.rglob('*')):
        rel=path.relative_to(DEST)
        if not path.is_file()or path.name=='PACKAGE_MANIFEST.json'or'__pycache__'in rel.parts or rel.parts[:3]==('segmentation-study','runs','app'):continue
        with path.open('rb')as handle:digest=hashlib.file_digest(handle,'sha256').hexdigest()
        files.append({'path':rel.as_posix(),'bytes':path.stat().st_size,'sha256':digest})
    manifest={'author':'Arkaprava Ghosh','prepared':'2026-12-14','studyStarted':'2026-12-13','scope':'Local academic review of existing-mask real UAV coverage. Cropped framing, approximate grouping, global guard failures and source rights remain explicit.','files':files};mp=DEST/'PACKAGE_MANIFEST.json';mp.write_text(json.dumps(manifest,indent=2),encoding='utf-8');archive=DEST.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5)as z:
        for row in files:z.write(DEST/row['path'],NAME+'/'+row['path'])
        z.write(mp,NAME+'/PACKAGE_MANIFEST.json')
    with zipfile.ZipFile(archive)as z:
        assert z.testzip()is None;assert len(z.infolist())==len(files)+1
        for row in files:assert hashlib.sha256(z.read(NAME+'/'+row['path'])).hexdigest()==row['sha256'],row['path']
    previous={}
    for file,expected in [('SolarSight_Submission.zip','3dbbdcbcddcf0de16069179b97fe38d53f149d8c0240e69760f394e2f05b004c'),('SolarSight_Coverage_Validation_2026-12-11.zip','af998ecd5258bf90d65d502357ea419256628cd75a9b122dbdda9189e03d5656')]:
        with (DEST.parent/file).open('rb')as handle:sha=hashlib.file_digest(handle,'sha256').hexdigest()
        assert sha==expected,'Earlier archive changed: '+file;previous[file]=sha
    with archive.open('rb')as handle:sha=hashlib.file_digest(handle,'sha256').hexdigest()
    audit={'archive':archive.name,'bytes':archive.stat().st_size,'sha256':sha,'files':len(files)+1,'zipCRC':'passed','allMemberSHA256':'passed','earlierArchivesUnchanged':previous};(DEST.parent/(NAME+'_PACKAGE_CHECK.json')).write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--seal',action='store_true');args=parser.parse_args();seal()if args.seal else stage()
