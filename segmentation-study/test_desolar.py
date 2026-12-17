"""Independent data/measurement oracles for the real UAV coverage benchmark."""
import io,json,unittest,zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from prepare_desolar import largest_valid_rectangle
from train_desolar import measures,DATA

class UAVCoverageTests(unittest.TestCase):
    def test_ignored_border_is_never_silently_a_negative_stain_pixel(self):
        valid=np.ones((11,17),dtype=bool);valid[0]=False;valid[-1]=False;valid[:,:2]=False;valid[:,-2:]=False;l,t,r,b=largest_valid_rectangle(valid)
        self.assertTrue(valid[t:b,l:r].all());self.assertEqual((l,t,r,b),(2,1,15,10));self.assertGreater((r-l)*(b-t),0)
        self.assertEqual(largest_valid_rectangle(np.ones((5,9),dtype=bool)),(0,0,9,5));self.assertEqual(largest_valid_rectangle(np.zeros((5,9),dtype=bool)),(0,0,0,0))
    def test_group_separation_and_publisher_test_preservation(self):
        manifest=json.loads((DATA/'manifest.json').read_text());self.assertEqual(manifest['originalTypeSpecificPairs'],3145);seen={};counts={}
        for row in manifest['records']:
            if not row['included']:continue
            seen.setdefault(row['group'],set()).add(row['split']);counts[row['split']]=counts.get(row['split'],0)+1
            if row['split']=='test':self.assertEqual(row['publisherSplit'],'test')
            else:self.assertEqual(row['publisherSplit'],'train')
        self.assertTrue(all(len(s)==1 for s in seen.values()));self.assertEqual(counts,manifest['counts']);self.assertEqual(counts['test'],628)
        self.assertEqual(sum(not r['included']for r in manifest['records']),1014)
    def test_existing_source_labels_match_native_masks_and_geometry(self):
        manifest=json.loads((DATA/'manifest.json').read_text())
        # Check every original pair: no predicted or newly drawn mask is used.
        with zipfile.ZipFile(DATA/'solarPV.zip')as archive:
            for row in manifest['records']:
                label=np.array(Image.open(io.BytesIO(archive.read(row['sourceMask']))));l,t,r,b=row['validRectangle'];crop=label[t:b,l:r]
                self.assertFalse(np.any(crop==255));self.assertEqual(crop.shape,(row['height'],row['width']));mask=np.array(Image.open(DATA/row['mask']))>0;np.testing.assert_array_equal(mask,crop==row['positiveClassId']);self.assertAlmostEqual(mask.mean(),row['stainFraction'],places=12)
                expected=1 if row['category']in ['Leaves','Paper']else 2;self.assertEqual(row['positiveClassId'],expected)
    def test_native_oracle_is_exact_across_all_categories(self):
        manifest=json.loads((DATA/'manifest.json').read_text());rows=[]
        for category in ['Dirt','Droppings','Branch','Leaves','Paper']:rows.append(next(r for r in manifest['records']if r['included']and r['split']=='train'and r['category']==category))
        truth=[np.array(Image.open(DATA/r['mask']))>0 for r in rows];score=measures(truth,rows);self.assertEqual(score['coverageMAE_PP'],0.);self.assertEqual(score['categoryMacroCoverageMAE_PP'],0.);self.assertEqual(score['categoryMacroDice'],1.)
    def test_similarity_groups_define_macro_weights(self):
        manifest=json.loads((DATA/'manifest.json').read_text());row=next(r for r in manifest['records']if r['included']and r['split']=='train'and r['category']=='Dirt'and r['stainFraction']>0);truth=np.array(Image.open(DATA/row['mask']))>0;zero=np.zeros_like(truth)
        rows=[{**row,'id':'a','key':'a','group':'g1'},{**row,'id':'b','key':'b','group':'g1'},{**row,'id':'c','key':'c','group':'g2'}];score=measures([zero,zero,truth],rows);error=100*truth.mean()
        self.assertAlmostEqual(score['coverageMAE_PP'],2*error/3);self.assertAlmostEqual(score['categoryMacroCoverageMAE_PP'],error/2);self.assertEqual(score['perCategory']['Dirt']['similarityGroups'],2)

if __name__=='__main__':unittest.main()
