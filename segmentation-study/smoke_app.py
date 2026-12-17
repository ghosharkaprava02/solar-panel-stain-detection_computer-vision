"""Integration check of the actual local server, outputs and abstention behaviour."""
import base64,io,json,urllib.request,urllib.error
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent;BASE='http://127.0.0.1:4180'
def get(path):
    with urllib.request.urlopen(BASE+path,timeout=120)as response:return response.read()
def post(path,body,origin=BASE):
    req=urllib.request.Request(BASE+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Origin':origin},method='POST')
    with urllib.request.urlopen(req,timeout=180)as response:return json.loads(response.read())
def main():
    current=json.loads(get('/api/results'))
    assert current['status']=='complete','Wait for the full four-model study.'
    comparison=current['comparison'];assert len(comparison['results'])==4
    example=post('/api/example',{});prediction=example['prediction'];assert prediction['status']=='experimental_prediction'
    path='/outputs/'+example['outputId']+'/'
    mask=np.asarray(Image.open(io.BytesIO(get(path+'mask.png'))).convert('L'))
    assert set(np.unique(mask))<=set([0,255])
    measured=100*float((mask>0).mean());assert abs(measured-prediction['coveragePct'])<1e-10
    if prediction.get('profile')=='coverage_assisted':
        per_image=current['controlledCoverage']['results']['selected']['pairedSourcePixelTest']['perImage']
    elif prediction.get('detectionProfile')=='sensitive' and current.get('refinement',{} ) and current['refinement'].get('accepted'):
        per_image=current['refinement']['results']['selected']['pairedSourcePixelTest']['perImage']
    elif current.get('screening',{}) and current['screening'].get('accepted'):
        per_image=current['screening']['results']['selected']['pairedSourcePixelTest']['perImage']
    elif current.get('adaptation'):
        per_image=current['adaptation']['results']['selectedAdaptation']['sourceTest']['perImage']
    else:
        result=next(r for r in comparison['results']if r['model']==prediction['model']);per_image=result['test']['perImage']
    reference=next(r for r in per_image if r['id']==example['reference']['id'])
    delta=abs(reference.get('predictedCropCoveragePct',reference.get('coveragePct'))-prediction['coveragePct'])
    assert delta<.02,'Deployed preprocessing/mask output diverges from the benchmark.'
    stream=io.BytesIO();Image.new('RGB',(160,160),'white').save(stream,format='PNG')
    abstention=post('/api/predict',{'image':base64.b64encode(stream.getvalue()).decode(),'panelCrop':False,'threshold':10.})
    assert abstention['prediction']['status']=='abstained'
    assert 'coveragePct'not in abstention['prediction']
    try:post('/api/example',{},'https://unrelated-origin.example')
    except urllib.error.HTTPError as error:assert error.code==403
    else:raise AssertionError('Cross-origin prediction request was accepted.')
    report={'status':'passed','checks':['four-model metrics served','example prediction and supplied reference','binary output coverage equals JSON percentage','example agrees with benchmark within 0.02 percentage points','blank uncropped frame abstains without a percentage','cross-origin browser requests rejected'],
        'exampleId':example['reference']['id'],'predictedCropCoveragePct':prediction['coveragePct'],'referenceCropCoveragePct':example['reference']['coveragePct'],'benchmarkCoverageDifferencePP':delta}
    (ROOT/'runs/pilot_v2/app-test-results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
