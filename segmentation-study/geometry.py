"""Planar four-corner rectification; image-space and surface-area ratios stay distinct."""
import cv2,numpy as np

def ordered_corners(points,width,height,normalized=True):
    p=np.asarray(points,dtype='float64')
    if p.shape!=(4,2)or not np.isfinite(p).all():raise ValueError('Choose four finite corner coordinates.')
    if normalized:
        if np.any(p<0)or np.any(p>1):raise ValueError('Corners must lie inside the image.')
        p=p*np.array([width-1,height-1],dtype='float64')
    if np.any(p<0)or np.any(p[:,0]>width-1)or np.any(p[:,1]>height-1):raise ValueError('Corners must lie inside the image.')
    hull=cv2.convexHull(p.astype('float32')).reshape(-1,2)
    if len(hull)!=4:raise ValueError('Use four distinct outer corners; none may be inside the other three.')
    center=hull.mean(0);order=np.argsort(np.arctan2(hull[:,1]-center[1],hull[:,0]-center[0]));p=hull[order]
    p=np.roll(p,-int(np.argmin(p.sum(1))),axis=0)
    area=abs(cv2.contourArea(p));edges=np.linalg.norm(p-np.roll(p,-1,axis=0),axis=1)
    if area<64 or edges.min()<4:raise ValueError('Selected area is too small or too narrow. Move the corners farther apart.')
    return p.astype('float32')

def rectify(rgb,points,normalized=True,max_side=2048):
    h,w=rgb.shape[:2];p=ordered_corners(points,w,h,normalized)
    width=max(8,round((np.linalg.norm(p[1]-p[0])+np.linalg.norm(p[2]-p[3]))/2))
    height=max(8,round((np.linalg.norm(p[2]-p[1])+np.linalg.norm(p[3]-p[0]))/2))
    scale=min(1.,max_side/max(width,height));width=max(8,round(width*scale));height=max(8,round(height*scale))
    target=np.array([[0,0],[width-1,0],[width-1,height-1],[0,height-1]],dtype='float32')
    matrix=cv2.getPerspectiveTransform(p,target)
    if not np.isfinite(matrix).all()or abs(np.linalg.det(matrix))<1e-12:raise ValueError('These corners do not define a stable perspective transform.')
    crop=cv2.warpPerspective(rgb,matrix,(width,height),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return crop,{'cornersPixels':p.tolist(),'cornersNormalized':(p/np.array([w-1,h-1])).tolist(),'homography':matrix.tolist(),'inverseHomography':np.linalg.inv(matrix).tolist(),'rectifiedSize':[width,height],
      'assumption':'One flat rectangular panel, correct corners and negligible lens distortion. Output aspect ratio is estimated; metric dimensions are not inferred. Uniform rectangle stretching does not change an area fraction.'}

def project_mask(mask,geometry,original_size):
    width,height=original_size;matrix=np.linalg.inv(np.asarray(geometry['homography'],dtype='float64'))
    return cv2.warpPerspective(mask.astype('uint8')*255,matrix,(width,height),flags=cv2.INTER_NEAREST)>0
