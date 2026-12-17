"""Independent oracles for added-support labels, fractions and stability behaviour."""
import unittest,json,csv,hashlib
from pathlib import Path
import numpy as np,torch
from prepare_controlled_coverage import render
from microscopy_coverage import segment
from predict import infer_crop,stability_check
ROOT=Path(__file__).resolve().parent

class ValidationTests(unittest.TestCase):
    def test_renderer_exact_area_and_zero_case(self):
        im=np.full((40,50,3),70,dtype='uint8')
        for style in ['diffuse','opaque_spots']:
            out,mask=render(im,.15,style,9);self.assertEqual(int(mask.sum()),300);self.assertFalse(np.any(out[mask==0]!=im[mask==0]));self.assertTrue(np.any(out[mask>0]!=im[mask>0]))
        out,mask=render(im,0,'clean',9);np.testing.assert_array_equal(out,im);self.assertFalse(mask.any())
    def test_fixed_microscopy_threshold_counts_known_bright_half(self):
        image=np.array([[0,255],[0,255]],dtype='uint8')
        for method in ['Otsu','Triangle','IsoData']:
            mask,_=segment(image,method);self.assertEqual(float(mask.mean()),.5)
    def test_orientation_equivariant_model_is_stable(self):
        class Equivariant(torch.nn.Module):
            def forward(self,x):return x[:,0:1]*5
        rgb=np.zeros((128,128,3),dtype='uint8');rgb[:,:32,0]=255;bundle=(Equivariant(),'oracle',.5,'0'*64);result=infer_crop(rgb,bundle);self.assertEqual(int(result['mask'].sum()),4096)
        quality=stability_check(rgb,bundle,result);self.assertFalse(quality['reviewRecommended']);self.assertEqual(quality['spreadPP'],0);self.assertEqual(quality['minimumSubstantialMaskIoU'],1)
    def test_same_percentage_with_moving_mask_requires_review(self):
        class FixedLeft(torch.nn.Module):
            def forward(self,x):
                result=torch.full((1,1,128,128),-10.);result[:,:,:,:32]=10.;return result
        quality=stability_check(np.zeros((128,128,3),dtype='uint8'),(FixedLeft(),'oracle',.5,'0'*64));self.assertEqual(quality['spreadPP'],0);self.assertEqual(quality['minimumSubstantialMaskIoU'],0);self.assertTrue(quality['reviewRecommended'])
    def test_frozen_backgrounds_do_not_cross_partitions(self):
        path=ROOT/'data/controlled_coverage_v1/manifest.json'
        if not path.exists():self.skipTest('Controlled data not prepared.')
        d=json.loads(path.read_text());groups={}
        for row in d['records']:groups.setdefault(row['backgroundSha256'],set()).add(row['split'])
        self.assertTrue(all(len(s)==1 for s in groups.values()));self.assertEqual(d['counts'],{'test':136,'val':136,'train':544})
        for split,rows in d['backgroundGroups'].items():self.assertTrue(all(r['split']==split for r in rows))
    def test_published_fraction_unit_and_file_integrity(self):
        folder=ROOT/'data/microscopy_rr2';path=folder/'manifest.json'
        if not path.exists():self.skipTest('Published references not downloaded.')
        d=json.loads(path.read_text())
        for r in d['records']:self.assertEqual(hashlib.sha256((folder/r['local']).read_bytes()).hexdigest(),r['sha256'])
        row=next(r for r in d['records']if r['name']=='01_M.csv')
        with (folder/row['local']).open(encoding='utf-8-sig',newline='')as h:expert=next(r for r in csv.DictReader(h)if r['']=='O10')
        self.assertAlmostEqual(100*float(expert['f']),2.5353316580536467,places=12)
    def test_published_pairs_preserve_existing_mask_geometry(self):
        from PIL import Image
        folder=ROOT/'data/figure_reference_v1';path=folder/'manifest.json'
        if not path.exists():self.skipTest('Published figure not prepared.')
        d=json.loads(path.read_text());self.assertEqual(len(d['records']),7);self.assertEqual(len(d['bands']),6)
        for row in d['records']:
            image=Image.open(folder/row['image']);mask=Image.open(folder/row['mask']);self.assertEqual(image.size,mask.size)
            self.assertAlmostEqual(100*float((np.asarray(mask)>0).mean()),row['referenceCoveragePct'],places=9);self.assertFalse(row['detectedPriorMatches'])

if __name__=='__main__':unittest.main()
