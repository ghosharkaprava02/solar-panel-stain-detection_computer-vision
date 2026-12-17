"""Actual native-mask and saved-geometry checks for the optional UAV profile."""
import io,json,unittest,urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
from test_assessment_api import post,get
ROOT=Path(__file__).resolve().parent

class UAVAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=ROOT/'runs/desolar_v1/results.json'
        if not path.exists():raise unittest.SkipTest('Complete target held-out evaluation first.')
        cls.frozen=json.loads(path.read_text())
        if not cls.frozen['selection']['targetResearchProfileEligible']:raise unittest.SkipTest('No candidate passed target-validation guard; optional profile unavailable.')
    def check_counts(self,response):
        p=response['prediction'];mask=np.array(Image.open(io.BytesIO(get('/outputs/'+response['outputId']+'/mask.png'))))>0;truth=np.array(Image.open(io.BytesIO(get('/outputs/'+response['outputId']+'/reference-mask.png'))))>0
        self.assertEqual(p['stainPixels'],int(mask.sum()));self.assertEqual(p['assessedPixels'],mask.size);self.assertAlmostEqual(p['coveragePct'],100*mask.mean(),places=8);self.assertAlmostEqual(response['reference']['coveragePct'],100*truth.mean(),places=8);self.assertTrue(p['coverageReportable']);self.assertEqual(p['coveragePct'],p['reportableCoveragePct']);self.assertIn('De-Solar',p['trainingScope']);self.assertEqual(p['profile'],'uav_area_study');self.assertEqual(p['detectionProfile'],'uav');self.assertEqual(p['validationSelection']['key'],self.frozen['selectedKey']);self.assertEqual(p['modelSha256'],self.frozen['selection']['selected']['checkpointSha256']);self.assertIsNone(p['screening'])
    def test_native_uav_matches_frozen_heldout_prediction(self):
        response=post({'exampleId':'real_uav','detectionProfile':'uav'});self.check_counts(response);p=response['prediction'];self.assertEqual(len(p['stability']['variants']),4);self.assertIn('not a confidence interval',p['stability']['interpretation'].lower());self.assertIn('De-Solar existing author mask',response['reference']['scope']);expected=next(r for r in self.frozen['results'][self.frozen['selectedKey']]['perImage']if r['id']==response['reference']['id']);self.assertAlmostEqual(p['coveragePct'],expected['coveragePct'],delta=100/p['assessedPixels']);self.assertAlmostEqual(response['reference']['coveragePct'],expected['referenceCoveragePct'],places=8)
    def test_uav_four_corners_and_saved_reference_restoration(self):
        response=post({'exampleId':'real_uav','detectionProfile':'uav','assessmentMode':'four_points','cornersNormalized':[[.1,.1],[.9,.1],[.9,.9],[.1,.9]],'checkStability':False});self.check_counts(response);self.assertIsNotNone(response['prediction']['geometry']);saved=post({'previousOutputId':response['outputId'],'detectionProfile':'uav','checkStability':False});self.check_counts(saved);self.assertEqual(saved['reference']['id'],response['reference']['id']);self.assertEqual(saved['prediction']['assessmentMode'],'image')
    def test_evidence_summary_preserves_separate_metrics(self):
        evidence=json.loads(get('/api/results'))['uavCoverage'];self.assertTrue(evidence['available']);self.assertEqual(evidence['counts']['test'],628);selected=evidence['results'][evidence['selectedKey']];self.assertEqual(selected['testOrValidationGroups'],159);self.assertEqual(set(selected['perCategory']),{'Dirt','Droppings','Branch','Leaves','Paper'});self.assertNotIn('perImage',selected);self.assertIn('component',selected['primaryWeighting'])

if __name__=='__main__':unittest.main()
