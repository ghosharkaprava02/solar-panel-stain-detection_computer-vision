"""Read-only manuscript audit against retained data, histories and measurements."""
import collections
import hashlib
import json
import math
import statistics
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
checks = []

def read(name):
    return json.loads((ROOT / name).read_text())

def check(name, condition, detail=None):
    assert condition, name
    checks.append({'check': name, 'status': 'passed', 'detail': detail})

def close(a, b):
    return abs(a - b) < 1e-9

old_audit = json.loads((HERE / 'evidence-audit.json').read_text())
for name, expected in old_audit['sourceHashes'].items():
    check('Frozen evidence hash: ' + name, hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected)

source = read('data/prepared_v2/manifest.json')
soil = read('data/soilingnet_v1/manifest.json')
uav = read('data/desolar_v1/manifest.json')
source_dates = collections.defaultdict(set)
for r in source['records']:
    source_dates[r['split']].add(r['day'])
check('Source capture dates disjoint', all(not source_dates[a] & source_dates[b] for a, b in [('train','val'),('train','test'),('val','test')]))
soil_train_days = {r['day'] for r in soil['records'] if r['included'] and r['split'] == 'train'}
check('Auxiliary dates exclude earlier validation and test dates', not soil_train_days & (source_dates['val'] | source_dates['test']))
check('Original source cohorts', source['familyCounts'] == {'train':49, 'val':14, 'test':21}, source['familyCounts'])
check('Original fitting count', sum(r['split']=='train' for r in source['records']) == 1029)
families = collections.defaultdict(collections.Counter)
for r in source['records']:
    if r['split']=='train':
        families[r['family']][r['kind']] += 1
check('Source-family sampling composition', len(families)==49 and all(v=={'generated':20,'source_camera_candidate':1} for v in families.values()))

tree = read('data/soilingnet_v1/source-tree.json')
for folder in ['images','labels']:
    for r in tree[folder]:
        blob = (ROOT/'data/soilingnet_v1'/folder/r['path']).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(blob)).encode()+b'\0'+blob).hexdigest()==r['sha']
check('All 368 SoilingNet originals match pinned source Git blobs', len(tree['images'])==184 and len(tree['labels'])==184)

reference_counts = {}
for dataset, manifest in [('desolar_v1', uav), ('soilingnet_v1', soil)]:
    count = 0
    for r in manifest['records']:
        if not r.get('included', True):
            continue
        with Image.open(ROOT / 'data' / dataset / r['mask']) as im:
            hist = im.convert('L').histogram()
            n = im.width * im.height
            positive = n - hist[0]
            assert sum(hist[1:255]) == 0
            assert im.size == (r['width'], r['height'])
            assert close(positive / n, r['stainFraction'])
        reference_counts[dataset, r.get('key',r['id'])] = (positive, n)
        count += 1
    check(dataset + ' native binary references and dimensions', True, {'images': count})

for r in soil['records']:
    if not r['included']:
        continue
    with Image.open(ROOT/'data/soilingnet_v1'/r['label']) as im:
        assert im.mode == 'RGB'
        values = list(im.getdata())
        assert all(a == b == c and 0 <= a <= 7 for a,b,c in values)
        foreground = sum(a >= 2 for a,b,c in values)
        panel = sum(a >= 1 for a,b,c in values)
    assert foreground == reference_counts['soilingnet_v1',r['key']][0]
    assert panel == r['panelPixels']
check('SoilingNet original eight-class remapping', True, {'images': 184})

for dataset, result in [('desolar_v1',read('runs/desolar_v1/results.json')), ('soilingnet_v1',read('runs/soilingnet_v1/results.json'))]:
    for key, v in result['results'].items():
        rows = v['perImage']
        for r in rows:
            truth, n = reference_counts[dataset,r['id']]
            assert (r['referenceStainedPixels'],r['assessedPixels']) == (truth,n)
            assert close(100*r['predictedStainedPixels']/n,r['coveragePct'])
            assert close(100*truth/n,r['referenceCoveragePct'])
            assert close(r['coveragePct']-r['referenceCoveragePct'],r['errorPP'])
            assert close(abs(r['errorPP']),r['absoluteErrorPP'])
            assert close(r['dice'],2*r['iou']/(1+r['iou']))
            # A reported Dice must admit a whole-pixel intersection.
            if truth+r['predictedStainedPixels']:
                intersection = r['dice']*(truth+r['predictedStainedPixels'])/2
                assert abs(intersection-round(intersection)) < 1e-7
        assert close(statistics.mean(r['absoluteErrorPP'] for r in rows),v['coverageMAE_PP'])
        assert close(statistics.mean(r['errorPP'] for r in rows),v['signedBiasPP'])
        assert close(statistics.mean(r['dice'] for r in rows),v['meanDice'])
        assert close(statistics.mean(r['iou'] for r in rows),v['meanIoU'])
        check(dataset + ' metrics: ' + key, True, {'testImages':len(rows)})

pilot = read('runs/pilot_v2/comparison.json')
check('Source model selected by validation', max(pilot['results'],key=lambda r:r['validationDice'])['model'] == pilot['selectedModel'] == 'unet_resnet34')
for r in pilot['results']:
    test = r['test']
    assert len(test['perImage']) == 21
    assert close(statistics.mean(v['dice'] for v in test['perImage']),test['meanDice'])
    assert close(statistics.mean(v['iou'] for v in test['perImage']),test['meanIoU'])
    assert close(statistics.mean(v['coverageErrorPP'] for v in test['perImage']),test['cropCoverageMAE_PP'])
    assert len(r['history']) == 6
check('All four source test tables and six-epoch histories', True)

target = read('runs/desolar_v1/results.json')
def rank(r):
    return (not r['eligible'],r['categoryMacroCoverageMAE_PP'] if r['eligible'] else -r['categoryMacroDice'], -r['categoryMacroDice'] if r['eligible'] else r['categoryMacroCoverageMAE_PP'],abs(r['threshold']-.5))
for r in target['selection']['candidates']:
    history = read('runs/desolar_v1/'+r['key']+'/history.json')
    assert len(history) == 6
    assert [h['encoderFrozen'] for h in history] == [True,True,False,False,False,False]
    candidates = [{**t,'epoch':h['epoch']} for h in history for t in h['thresholds']]
    best = min(candidates,key=rank)
    assert best['epoch'] == r['epoch'] and best['threshold'] == r['threshold']
    assert close(best['categoryMacroCoverageMAE_PP'],r['categoryMacroCoverageMAE_PP'])
    assert close(best['categoryMacroDice'],r['categoryMacroDice'])
check('All target checkpoint/threshold choices reconstructed from validation histories', True)
check('Target system selected by validation', min(target['selection']['candidates'],key=rank)['key'] == target['selectedKey'] == 'segformer_b0_bce_dice_area')
check('Global promotion correctly refused', target['selection']['acceptedForDefault'] is False, target['selection']['activationChecks'])

selection = read('runs/soilingnet_v1/selection.json')
chosen = min(selection['candidates'],key=lambda r:(r['coverageMAE_PP'],-r['meanDice'],abs(r['threshold']-.5),r['model'],r['seed']))
check('SoilingNet system chosen on validation', (chosen['model'],chosen['seed'],chosen['epoch'],chosen['threshold']) == ('segformer_b0',42,11,.7))

deployment = read('runs/desolar_v1/deployment-verification.json')
check('Retained native deployment parity evidence', deployment['status']=='passed' and deployment['n']==628 and deployment['maximumAbsolutePixelDifference']==0 and deployment['previousBaselineWithheldCases']==578)

selected = target['results'][target['selectedKey']]
for key in ['unet_resnet34_bce_dice','unet_resnet34_bce_dice_area','segformer_b0_bce_dice','segformer_b0_bce_dice_area']:
    clean = [r for r in target['results'][key]['perImage'] if r['referenceStainedPixels']==0]
    assert len(clean)==24 and all(r['predictedStainedPixels']==0 for r in clean)
check('Clean-crop statement for all four systems', True)
check('Bootstrap interpretation and stored interval', selected['coverageMAE_clusterBootstrap']['resamples']==2000 and selected['coverageMAE_clusterBootstrap']['percentile95'][0]<selected['categoryMacroCoverageMAE_PP']<selected['coverageMAE_clusterBootstrap']['percentile95'][1], selected['coverageMAE_clusterBootstrap'])

rows = selected['perImage']
coverages = [r['referenceCoveragePct'] for r in rows]
check('Expanded coverage-range statements', round(min(coverages),2)==0 and round(max(coverages),2)==19.66 and round(statistics.median(coverages),2)==4.82 and sum(v>=10 for v in coverages)==147 and not any(v>=20 for v in coverages))
check('Expanded per-frame tail-error counts', sum(r['absoluteErrorPP']>1 for r in rows)==117 and sum(r['absoluteErrorPP']>5 for r in rows)==34)
check('Clean-reference category composition', collections.Counter(r['category'] for r in rows if not r['referenceStainedPixels'])=={'Paper':23,'Leaves':1})
check('Configured parameter-count table', {r['model']:r['parameters'] for r in pilot['results']}=={'unet_resnet34':24436369,'segformer_b0':3451361,'upernet_convnextv2_atto':5581497,'upernet_mobilenetv4':4511201})
check('Scatter image matches frozen evidence figure', (HERE/'images/scatter.png').read_bytes()==(ROOT/'submission/real-data-figures/uav-area-scatter.png').read_bytes())

report = {'date':'2026-12-17','status':'passed','checks':checks,'limits':'Reference counts and saved metric arithmetic verified. This audit does not independently re-annotate mask boundaries, establish site independence, rerun training, or prove generalisation. Retained deployment checks were inspected rather than rerun.'}
(HERE/'TECHNICAL_REVIEW.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'status':report['status'],'checks':len(checks),'nativeMasksChecked':len(reference_counts),'modelResultsChecked':len(target['results'])+len(read('runs/soilingnet_v1/results.json')['results'])+len(pilot['results'])},indent=2))
