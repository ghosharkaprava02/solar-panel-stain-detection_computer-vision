"""Photometric pixel features; no image class is converted to a dirty pixel mask."""
import cv2,numpy as np
from pathlib import Path

FEATURE_NAMES=['r','g','b','h','s','v','lab_l','lab_a','lab_b','r_minus_b','g_minus_b','r_minus_g','r_over_sum','b_over_sum','mean_r','mean_g','mean_b','gray_mean_2','gray_std_2','gray_mean_6','gray_std_6','gradient_x','gradient_y']
def working_rgb(rgb,max_side=512):
    h,w=rgb.shape[:2];scale=min(1.,max_side/max(h,w))
    return cv2.resize(rgb,(max(1,round(w*scale)),max(1,round(h*scale))),interpolation=cv2.INTER_AREA)if scale<1 else rgb

def features(rgb):
    rgb=np.ascontiguousarray(rgb,dtype='uint8');x=rgb.astype('float32')/255.;r,g,b=cv2.split(x)
    hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV).astype('float32')/np.array([179,255,255],dtype='float32')
    lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB).astype('float32');lab=(lab-np.array([0,128,128],dtype='float32'))/np.array([255,127,127],dtype='float32')
    mean=cv2.GaussianBlur(x,(0,0),2);gray=cv2.cvtColor(x,cv2.COLOR_RGB2GRAY);stats=[]
    for sigma in [2,6]:
        m=cv2.GaussianBlur(gray,(0,0),sigma);sd=np.sqrt(np.maximum(0,cv2.GaussianBlur(gray*gray,(0,0),sigma)-m*m));stats.extend([m,sd])
    total=np.maximum(r+g+b,.03)
    planes=[r,g,b,*cv2.split(hsv),*cv2.split(lab),r-b,g-b,r-g,r/total,b/total,*cv2.split(mean),*stats,
      np.abs(cv2.Sobel(gray,cv2.CV_32F,1,0,ksize=3))/4,np.abs(cv2.Sobel(gray,cv2.CV_32F,0,1,ksize=3))/4]
    return np.stack(planes,axis=-1).reshape(-1,len(planes)).astype('float32')

def probability(rgb,classifier):
    work=working_rgb(rgb);h,w=work.shape[:2]
    return classifier.predict_proba(features(work))[:,1].reshape(h,w).astype('float32')
