import unittest,cv2,numpy as np,tempfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from geometry import rectify,ordered_corners,project_mask
class GeometryTests(unittest.TestCase):
    def test_perspective_rectification_recovers_known_area_ratio(self):
        panel=np.zeros((160,240,3),dtype='uint8');panel[:,:60,0]=255;panel[:,60:,2]=255
        corners=np.array([[40,30],[330,100],[290,330],[90,270]],dtype='float32')
        src=np.array([[0,0],[239,0],[239,159],[0,159]],dtype='float32');matrix=cv2.getPerspectiveTransform(src,corners)
        photo=cv2.warpPerspective(panel,matrix,(400,400))
        out,g=rectify(photo,corners,False);fraction=float((out[:,:,0]>out[:,:,2]).mean())
        self.assertAlmostEqual(fraction,.25,delta=.012)
        mask=project_mask(out[:,:,0]>out[:,:,2],g,(400,400));self.assertFalse(mask[0,0]);self.assertGreater(int(mask.sum()),100)
        np.testing.assert_allclose(np.asarray(g['homography'])@np.asarray(g['inverseHomography']),np.eye(3),atol=1e-9)
        # The legacy heuristic path must also project its cropped mask to the
        # original dimensions, rather than indexing the source with crop pixels.
        import torch
        from predict import predict_image
        class Positive(torch.nn.Module):
            def forward(self,x):return torch.full((1,1,128,128),10.)
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);Image.fromarray(photo).save(root/'photo.png')
            with patch('predict.automatic_crop',return_value=(panel,corners.tolist())):
                result=predict_image(root/'photo.png',root/'out',bundle=(Positive(),'oracle',.5,'0'*64),mode='auto')
            self.assertEqual(result['coveragePct'],100.);self.assertEqual(Image.open(root/'out/source-overlay.png').size,(400,400));self.assertIn('Heuristic',result['geometry']['assumption'])
    def test_click_order_does_not_change_geometry(self):
        points=[[.1,.1],[.9,.15],[.8,.9],[.15,.8]]
        a=ordered_corners(points,400,300);b=ordered_corners([points[i]for i in [2,0,3,1]],400,300)
        np.testing.assert_allclose(a,b)
    def test_degenerate_and_outside_points_are_rejected(self):
        for p in [[[0,0],[.5,0],[1,0],[.1,0]],[[0,0],[1,0],[1,1],[np.nan,1]],[[0,0],[1,0],[1,1],[-.1,.8]],[[0,0],[1,0],[1,1],[.8,.4]]]:
            with self.subTest(p=p):self.assertRaises(ValueError,ordered_corners,p,400,300)
if __name__=='__main__':unittest.main()
