"""Actual running-app tests: default image, point geometry, saved reruns and errors."""
import json,io,base64,urllib.request,urllib.error,unittest,os
from pathlib import Path
from PIL import Image
import numpy as np
BASE=os.environ.get('SOLARSIGHT_TEST_URL','http://127.0.0.1:4180');ROOT=Path(__file__).resolve().parent
def post(body):
    request=urllib.request.Request(BASE+'/api/predict',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Origin':BASE},method='POST')
    with urllib.request.urlopen(request,timeout=90)as response:return json.load(response)
def get(path):
    with urllib.request.urlopen(BASE+path,timeout=15)as response:return response.read()
class AssessmentTests(unittest.TestCase):
    def check_pixels(self,response):
        p=response['prediction'];self.assertEqual(p['status'],'experimental_prediction');mask=np.asarray(Image.open(io.BytesIO(get('/outputs/'+response['outputId']+'/mask.png'))))>0
        self.assertEqual(int(mask.sum()),p['stainPixels']);self.assertEqual(mask.size,p['assessedPixels']);self.assertAlmostEqual(100*mask.mean(),p['coveragePct'],places=8)
        record=json.loads(get('/outputs/'+response['outputId']+'/assessment.json'));self.assertEqual(record['prediction']['coveragePct'],p['coveragePct'])
    def test_default_assesses_entire_image(self):
        response=post({'exampleId':'source_panel'});self.check_pixels(response);p=response['prediction'];self.assertEqual(p['assessmentMode'],'image');self.assertIsNone(p['geometry']);self.assertEqual(p['assessedSize'],p['originalSize'])
        with urllib.request.urlopen(BASE+'/?result='+response['outputId'],timeout=10)as page:self.assertEqual(page.status,200)
    def test_four_corners_rectify_and_preserve_reference_geometry(self):
        response=post({'exampleId':'source_panel','assessmentMode':'four_points','cornersNormalized':[[.1,.1],[.9,.15],[.8,.9],[.15,.8]]});self.check_pixels(response);p=response['prediction'];self.assertIsNotNone(p['geometry']);self.assertEqual(len(p['geometry']['homography']),3);self.assertIn('reference',response)
        mask=Image.open(io.BytesIO(get('/outputs/'+response['outputId']+'/reference-mask.png')));self.assertEqual(list(mask.size),p['assessedSize'])
        saved=post({'previousOutputId':response['outputId'],'assessmentMode':'image'});self.check_pixels(saved);self.assertEqual(saved['prediction']['originalSize'],p['originalSize'])
        self.assertIn('reference',saved);self.assertEqual(saved['reference']['id'],response['reference']['id'])
    def test_invalid_corners_and_thresholds_are_rejected(self):
        cases=[{'assessmentMode':'four_points','cornersNormalized':[[0,0],[.3,0],[.5,0],[1,0]]},{'assessmentMode':'four_points'},{'threshold':101},{'previousOutputId':'../bad'}]
        for case in cases:
            with self.subTest(case=case):
                body=case if 'previousOutputId'in case else{'exampleId':'source_panel',**case}
                with self.assertRaises(urllib.error.HTTPError)as error:post(body)
                self.assertEqual(error.exception.code,400)
    def test_real_uploaded_bytes_and_exif_orientation(self):
        im=Image.new('RGB',(200,100),(20,40,120));a=np.asarray(im).copy();a[:,:50]=[160,130,70];im=Image.fromarray(a);exif=Image.Exif();exif[274]=6;buffer=io.BytesIO();im.save(buffer,format='JPEG',exif=exif)
        response=post({'image':base64.b64encode(buffer.getvalue()).decode(),'assessmentMode':'image'});self.check_pixels(response);self.assertEqual(response['prediction']['originalSize'],[100,200])
    def test_deployed_profiles_match_frozen_evaluation(self):
        fingerprints=[]
        for profile,run,group in [('balanced','screening_v1','selected'),('sensitive','refinement_v1','selected')]:
            response=post({'exampleId':'source_panel','detectionProfile':profile});self.check_pixels(response);p=response['prediction'];fingerprints.append(p['profileFingerprint'])
            if p['profile']=='coverage_assisted':run='coverage_extension_v1'
            frozen=json.loads((ROOT/'runs'/run/'results.json').read_text())['results'][group]['pairedSourcePixelTest']['perImage']
            expected=next(r for r in frozen if r['id']==response['reference']['id'])
            self.assertAlmostEqual(p['coveragePct'],expected.get('predictedCropCoveragePct',expected.get('coveragePct')),places=7)
            self.assertEqual(p['detectionProfile'],profile);self.assertEqual(len(p['screening']['headSha256']),64)
        self.assertNotEqual(*fingerprints)
    def test_suppressed_clean_example_preserves_raw_mask(self):
        path=ROOT/'data/verification/clean.jpg'
        if not path.exists():self.skipTest('Optional public clean verification image unavailable; run acquisition/packaging first.')
        response=post({'image':base64.b64encode(path.read_bytes()).decode()});self.check_pixels(response);p=response['prediction']
        self.assertTrue(p['screening']['maskSuppressed']);self.assertEqual(p['coveragePct'],0);self.assertGreater(p['rawCoveragePct'],.5);self.assertTrue(p['screeningDisagreement'])
        self.assertFalse(p['coverageReportable']);self.assertIsNone(p['reportableCoveragePct']);self.assertIsNone(p['inspectionPolicy']['flagForCleaningReview'])
        raw=np.asarray(Image.open(io.BytesIO(get('/outputs/'+response['outputId']+'/raw-mask.png'))))>0
        self.assertAlmostEqual(100*raw.mean(),p['rawCoveragePct'],places=8)
    def test_automatic_stability_matches_identity_and_range(self):
        response=post({'exampleId':'source_panel'});p=response['prediction'];q=p['stability'];self.assertEqual(len(q['variants']),4)
        self.assertAlmostEqual(q['variants'][0]['coveragePct'],p['coveragePct'],places=9)
        values=[r['coveragePct']for r in q['variants']];self.assertEqual(q['transformationRangePct'],[min(values),max(values)]);self.assertAlmostEqual(q['spreadPP'],max(values)-min(values));self.assertIn('Not a confidence interval',q['interpretation'])
        without=post({'exampleId':'source_panel','checkStability':False})['prediction'];self.assertNotIn('stability',without);self.assertEqual(without['coveragePct'],p['coveragePct']);self.assertEqual(without['profileFingerprint'],p['profileFingerprint'])
    def test_real_published_reference_is_identified_as_raster_diagnostic(self):
        response=post({'exampleId':'real_reference'});self.check_pixels(response);self.assertIn('Published Figure 16 raster reference',response['reference']['scope']);self.assertIn('stability',response['prediction'])
        truth=np.asarray(Image.open(io.BytesIO(get('/outputs/'+response['outputId']+'/reference-mask.png'))))>0;self.assertAlmostEqual(100*truth.mean(),response['reference']['coveragePct'],places=8)
    def test_known_false_zero_is_withheld_instead_of_reported_clean(self):
        response=post({'exampleId':'real_disagreement'});p=response['prediction'];self.assertGreater(response['reference']['coveragePct'],30);self.assertEqual(p['coveragePct'],0);self.assertFalse(p['coverageReportable']);self.assertIsNone(p['reportableCoveragePct']);self.assertIsNone(p['inspectionPolicy']['flagForCleaningReview']);self.assertTrue(p['stability']['reviewRecommended'])
if __name__=='__main__':unittest.main()
