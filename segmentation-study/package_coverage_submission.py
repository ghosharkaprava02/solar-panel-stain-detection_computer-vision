"""Build a separately named review package, preserving the 9 December ZIP."""
import argparse,hashlib,json,zipfile
from pathlib import Path
import package_submission as base
ROOT=Path(__file__).resolve().parent
NAME='SolarSight_Coverage_Validation_2026-12-11'
DEST=ROOT.parent/'output/submission'/NAME

def configure():
    base.DEST=DEST;base.STUDY=DEST/'segmentation-study'

def stage():
    configure();base.stage()
    for file in (ROOT/'data/figure_reference_v1').rglob('*'):
        if file.is_file():base.copy(file)
    folder=ROOT/'data/microscopy_rr2'
    for file in ['manifest.json','folders.json']:base.copy(folder/file)
    for row in json.loads((folder/'manifest.json').read_text())['records']:base.copy(folder/row['local'])
    base.copy(ROOT/'data/controlled_coverage_v1/manifest.json')
    base.copy(ROOT/'runs/coverage_extension_v1/classifier.joblib')
    base.copy(ROOT.parent/'output/pdf/SolarSight_Coverage_Validation_Addendum.pdf')
    (DEST/'START_HERE.md').write_text('''# SolarSight: coverage-validation review copy

Arkaprava Ghosh | Walmart Center for Tech Excellence (WCTE) | 11 December 2026

1. Read output/pdf/SolarSight_Coverage_Validation_Addendum.pdf first, alongside the preserved earlier technical report. The addendum is the current account of real-reference coverage validation, failures and reporting changes.
2. On a new Windows computer install Python 3.12, then run segmentation-study/setup-solarsight.ps1 once with Internet access. Run segmentation-study/start-solarsight.ps1 and open http://127.0.0.1:4180 . Included checkpoints do not require retraining.
3. Try the source benchmark, published real-panel reference and known model-disagreement demos. Four-corner selection is optional; the default assesses the whole photograph. The quality card reports transformation sensitivity, not confidence bounds. Disputed screening/segmentation results have their percentage withheld.
4. Read segmentation-study/USER_GUIDE.md and COVERAGE_VALIDATION_RUNBOOK.md. Official API measurement is reportableCoveragePct when coverageReportable is true; legacy coveragePct alone is not a reportable measurement.
5. Frozen manifests, selected reference data, trained artifacts, rejected-candidate evidence and scientific figures are included. Full original source/PVSDL corpora and the 816 regenerable composites are omitted. Restore the original photographs and run the frozen preparation script before full-cohort reproduction. New tests and local extracted-copy checks do not constitute a fresh-machine dependency-install test.

Evidence: seven published raster references (Balanced forced-rule MAE 17.51 pp, limited selected examples); 136 rendered-support test cases on eight backgrounds (29.92 pp); eight separate microscopy expert-reference comparisons (fixed Otsu 5.80 pp). These do not establish reliable area accuracy on arbitrary field photographs. The newly trained pixel component was rejected by validation safeguards; original neural/screening weights remain unchanged. Reporting refusal was added after diagnosing the publication false-zero case and is not an independent selective-accuracy claim.

See segmentation-study/NOTICE_DATA_AND_MODELS.md for attribution, licences and provenance limits. No public publication or account upload was performed. The original 9 December ZIP remains separate and unchanged. University-specific dissertation requirements remain unconfirmed.
''',encoding='utf-8')
    print('Coverage extension staged:',DEST)

def seal():
    files=[]
    for path in sorted(DEST.rglob('*')):
        rel=path.relative_to(DEST)
        if not path.is_file() or path.name=='PACKAGE_MANIFEST.json' or '__pycache__'in rel.parts or rel.parts[:3]==('segmentation-study','runs','app'):continue
        with path.open('rb')as h:digest=hashlib.file_digest(h,'sha256').hexdigest()
        files.append({'path':rel.as_posix(),'bytes':path.stat().st_size,'sha256':digest})
    manifest={'author':'Arkaprava Ghosh','prepared':'2026-12-11','scope':'Local academic coverage-validation extension. Limited published raster references, rendered-support stress test and separate microscopy measurements; broad real-field accuracy unresolved.','files':files}
    mp=DEST/'PACKAGE_MANIFEST.json';mp.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    archive=DEST.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5)as z:
        for row in files:z.write(DEST/row['path'],NAME+'/'+row['path'])
        z.write(mp,NAME+'/PACKAGE_MANIFEST.json')
    with zipfile.ZipFile(archive)as z:
        if z.testzip():raise RuntimeError('ZIP CRC failure')
        assert len(z.infolist())==len(files)+1
        for row in files:
            assert hashlib.sha256(z.read(NAME+'/'+row['path'])).hexdigest()==row['sha256'],row['path']
    with archive.open('rb')as h:digest=hashlib.file_digest(h,'sha256').hexdigest()
    old=DEST.parent/'SolarSight_Submission.zip'
    with old.open('rb')as h:old_digest=hashlib.file_digest(h,'sha256').hexdigest()
    assert old_digest=='3dbbdcbcddcf0de16069179b97fe38d53f149d8c0240e69760f394e2f05b004c','Original archive changed'
    audit={'archive':archive.name,'bytes':archive.stat().st_size,'sha256':digest,'files':len(files)+1,'zipCRC':'passed','allMemberSHA256':'passed','original20261209ArchiveUnchanged':True}
    (DEST.parent/(NAME+'_PACKAGE_CHECK.json')).write_text(json.dumps(audit,indent=2),encoding='utf-8');print(json.dumps(audit,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--seal',action='store_true');args=parser.parse_args()
    seal()if args.seal else stage()
