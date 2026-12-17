"""Portable-copy restoration must preserve original sources and frozen geometry."""
import hashlib,io,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
import prepare_desolar as uav
import prepare_soilingnet as soil

def png(a):
    stream=io.BytesIO();Image.fromarray(a).save(stream,format='PNG');return stream.getvalue()
def sha(a):return hashlib.sha256(a).hexdigest()

class FrozenRestorationTests(unittest.TestCase):
    def test_uav_restores_same_native_crop_and_rejects_changed_source(self):
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);rgb=np.arange(7*9*3,dtype='uint8').reshape(7,9,3);label=np.ones((7,9),dtype='uint8');label[2:4,3:5]=2;label[0]=255;im=png(rgb);mask=png(label)
            with zipfile.ZipFile(root/'solarPV.zip','w')as z:z.writestr('photo.png',im);z.writestr('label.png',mask)
            row={'image':'images/x.png','mask':'masks/x.png','sourceImage':'photo.png','sourceMask':'label.png','sourceImageSha256':sha(im),'sourceMaskSha256':sha(mask),'validRectangle':[1,1,8,6],'width':7,'height':5,'positiveClassId':2}
            info={'source':{'sha256':sha((root/'solarPV.zip').read_bytes())},'records':[row]}
            with patch.object(uav,'DATA',root):
                uav.restore_frozen(info);np.testing.assert_array_equal(np.array(Image.open(root/row['image'])),rgb[1:6,1:8]);np.testing.assert_array_equal(np.array(Image.open(root/row['mask']))>0,label[1:6,1:8]==2)
                original=(root/row['image']).read_bytes();(root/row['mask']).unlink();uav.restore_frozen(info);self.assertEqual(original,(root/row['image']).read_bytes());(root/row['mask']).unlink();info['source']['sha256']='changed'
                with self.assertRaises(ValueError):uav.restore_frozen(info)
    def test_source_camera_restores_class_mapping_without_reassigning_split(self):
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);im=png(np.zeros((3,4,3),dtype='uint8'));classes=np.array([[0,1,2,3],[1,1,7,0],[0,2,0,1]],dtype='uint8');label=png(np.repeat(classes[:,:,None],3,axis=2));(root/'photo.png').write_bytes(im);(root/'label.png').write_bytes(label)
            row={'image':'photo.png','label':'label.png','mask':'masks/x.png','panelMask':'panel_masks/x.png','imageSha256':sha(im),'labelSha256':sha(label),'split':'test'};info={'records':[row]}
            with patch.object(soil,'DATA',root):
                soil.restore_frozen(info);np.testing.assert_array_equal(np.array(Image.open(root/row['mask']))>0,classes>=2);np.testing.assert_array_equal(np.array(Image.open(root/row['panelMask']))>0,classes>=1);self.assertEqual(row['split'],'test');(root/row['mask']).unlink();(root/'label.png').write_bytes(b'changed')
                with self.assertRaises(ValueError):soil.restore_frozen(info)

if __name__=='__main__':unittest.main()
