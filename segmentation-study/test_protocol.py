import unittest,json,re,tempfile
from pathlib import Path
import numpy as np
from unittest.mock import patch
from PIL import Image
from prepare import PATTERN
from policies import inspection_policy,policy_agreement
class ProtocolTests(unittest.TestCase):
    def test_equal_area_wrong_boundary_is_not_perfect_segmentation(self):
        # Independent 2x2 oracle: TP=1, FP=1, FN=1. Area error is zero,
        # but the mask is only half right. Both metrics are necessary.
        import benchmark
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);folder=root/'data/prepared_v2/masks';folder.mkdir(parents=True)
            Image.fromarray(np.array([[255,0],[0,255]],dtype='uint8')).save(folder/'oracle.png')
            with patch.object(benchmark,'ROOT',root):
                r=benchmark.measures([np.array([[1.,1.],[0.,0.]],dtype='float32')],[{'id':'oracle','mask':'masks/oracle.png','width':2,'height':2}],.5)
            self.assertAlmostEqual(r['meanDice'],.5)
            self.assertAlmostEqual(r['meanIoU'],1/3)
            self.assertEqual(r['cropCoverageMAE_PP'],0.)
    def test_blank_frame_abstains_without_loading_a_model(self):
        from predict import predict_image
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'blank.png';Image.new('RGB',(160,160),'white').save(path)
            result=predict_image(path,Path(tmp)/'out')
            self.assertEqual(result['status'],'abstained')
            self.assertNotIn('coveragePct',result)
    def test_policy_uses_unrounded_percentages_and_is_not_a_training_label(self):
        self.assertFalse(inspection_policy(9.999));self.assertTrue(inspection_policy(10.0))
        self.assertRaises(ValueError,inspection_policy,101)
        result=policy_agreement([{'referenceCropCoveragePct':12.,'predictedCropCoveragePct':9.}, {'referenceCropCoveragePct':3.,'predictedCropCoveragePct':2.}])
        self.assertEqual(result['fn'],1);self.assertEqual(result['tn'],1);self.assertEqual(result['agreement'],.5)
    def test_family_excludes_background_and_augmentation(self):
        one=PATTERN.fullmatch('panel2_solar_Fri_Jun_16_11__1__20_2017_L_0.8_I_0.55_24.jpg')
        two=PATTERN.fullmatch('solar_Fri_Jun_16_11__1__20_2017_L_0.8_I_0.55.jpg')
        self.assertEqual(one['base'],two['base']);self.assertEqual(one['aug'],'24')
    def test_capture_date_does_not_capture_timestamp(self):
        value='solar_Fri_Jun_16_11__1__20_2017_L_0.8_I_0.55'
        self.assertEqual(re.search(r'solar_([A-Za-z]{3}_[A-Za-z]{3}_\d{1,2})_',value)[1],'Fri_Jun_16')
    def test_frozen_split_has_no_family_day_or_exact_image_overlap(self):
        p=Path(__file__).resolve().parent/'data/prepared_v2/manifest.json'
        if not p.exists():self.skipTest('Data not prepared.')
        rows=json.loads(p.read_text())['records']
        for field in ['family','day','imageSha256']:
            groups={}
            for r in rows:groups.setdefault(r[field],set()).add(r['split'])
            self.assertTrue(all(len(v)==1 for v in groups.values()))
        self.assertGreaterEqual(sum(r['split']=='test' for r in rows),10)
        self.assertGreaterEqual(sum(r['split']=='val' for r in rows),10)
if __name__=='__main__':unittest.main()
