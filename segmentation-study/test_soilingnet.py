"""Scientific invariants: source integrity, temporal separation and area units."""
import hashlib,json,tempfile,unittest
from pathlib import Path
import numpy as np
from PIL import Image
from train_soilingnet import metrics
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/soilingnet_v1'

class RealMaskTests(unittest.TestCase):
    def test_original_pairs_and_temporal_separation(self):
        info=json.loads((DATA/'manifest.json').read_text());self.assertEqual(info['originalPairs'],184);self.assertEqual(info['counts'],{'train':121,'test':27,'val':36});seen={};ids=set()
        old=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text())['captureDaySplits']
        for r in info['records']:
            self.assertNotIn(r['id'],ids);ids.add(r['id']);self.assertIn(r['split'],['train','val','test']);self.assertEqual(r['split'],old.get(r['day'],'train'));self.assertNotIn('AugmentedDataset',r['image']);seen.setdefault(r['day'],set()).add(r['split'])
        self.assertTrue(all(len(s)==1 for s in seen.values()));self.assertFalse(info['audit']['oldTrainingDayOverlapInValOrTest'])
        self.assertFalse(any(p['confirmed']and p['crossSplit']for p in info['audit']['closePairs']))
    def test_original_bytes_and_existing_class_mapping(self):
        info=json.loads((DATA/'manifest.json').read_text());classes=set()
        for r in info['records']:
            self.assertEqual(hashlib.sha256((DATA/r['image']).read_bytes()).hexdigest(),r['imageSha256']);self.assertEqual(hashlib.sha256((DATA/r['label']).read_bytes()).hexdigest(),r['labelSha256'])
            label=np.array(Image.open(DATA/r['label']));self.assertEqual(label.shape,(192,192,3));self.assertTrue(np.all(label==label[:,:,:1]));classes.update(np.unique(label));mask=np.array(Image.open(DATA/r['mask']))>0;roi=np.array(Image.open(DATA/r['panelMask']))>0
            np.testing.assert_array_equal(mask,label[:,:,0]>=2);np.testing.assert_array_equal(roi,label[:,:,0]>=1);self.assertAlmostEqual(mask.mean(),r['stainFraction'],places=12)
        self.assertEqual(classes,set(range(8)))
    def test_image_and_known_panel_denominators_differ(self):
        with tempfile.TemporaryDirectory()as temp:
            folder=Path(temp);truth=np.array([[255,0],[0,0]],dtype='uint8');roi=np.array([[255,255],[0,0]],dtype='uint8');Image.fromarray(truth).save(folder/'mask.png');Image.fromarray(roi).save(folder/'roi.png')
            r={'id':'oracle','mask':'mask.png','panelMask':'roi.png','day':'day1'};result=metrics([truth>0],[r],folder);v=result['perImage'][0]
            self.assertEqual(v['coveragePct'],25.);self.assertEqual(v['knownPanelReferenceCoveragePct'],50.);self.assertEqual(result['coverageMAE_PP'],0);self.assertEqual(result['meanDice'],1.)
            # A false pixel outside the known panel must still penalise the
            # primary full-image mask even if the oracle ROI clips it away.
            pred=truth>0;pred[1,1]=True;wrong=metrics([pred],[r],folder)['perImage'][0];self.assertEqual(wrong['absoluteErrorPP'],25.);self.assertEqual(wrong['knownPanelAbsoluteErrorPP'],0.);self.assertEqual(wrong['predictedStainPixelsOutsideAuthorPanel'],1)
    def test_empty_case_and_signed_percentage_point_error(self):
        with tempfile.TemporaryDirectory()as temp:
            folder=Path(temp);Image.fromarray(np.zeros((2,2),dtype='uint8')).save(folder/'mask.png');row={'id':'clean','day':'d','mask':'mask.png'};good=metrics([np.zeros((2,2),dtype=bool)],[row],folder);self.assertEqual(good['meanDice'],1.);self.assertEqual(good['coverageMAE_PP'],0.)
            bad=metrics([np.ones((2,2),dtype=bool)],[row],folder);self.assertEqual(bad['signedBiasPP'],100.);self.assertEqual(bad['coverageMAE_PP'],100.);self.assertEqual(bad['meanDice'],0.)
    def test_global_background_similarity_does_not_alone_remove_stain_cases(self):
        info=json.loads((DATA/'manifest.json').read_text());pairs=info['audit']['closePairs'];self.assertTrue(any(p['crossSplit']and p['hamming63']<=4 and p['referenceMaskIoU']<.5 and not p['confirmed']for p in pairs))

if __name__=='__main__':unittest.main()
