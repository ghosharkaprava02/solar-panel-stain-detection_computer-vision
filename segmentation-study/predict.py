"""Pixel prediction and an explicit visual inspection policy; no hand drawing."""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ['TORCH_HOME']=str(ROOT/'.cache/torch');os.environ['HF_HOME']=str(ROOT/'.cache/huggingface')
import argparse,json,hashlib
import numpy as np
from PIL import Image,ImageOps
import cv2,torch
from models import build
from geometry import rectify,project_mask
def automatic_crop(rgb):
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY);edges=cv2.Canny(cv2.GaussianBlur(gray,(5,5),0),50,150)
    contours,_=cv2.findContours(edges,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    h,w=rgb.shape[:2]
    for c in sorted(contours,key=cv2.contourArea,reverse=True):
        q=cv2.approxPolyDP(c,.025*cv2.arcLength(c,True),True)
        if len(q)!=4 or not cv2.isContourConvex(q) or cv2.contourArea(q)<.25*w*h:continue
        pts=q[:,0,:].astype('float32');s=pts.sum(axis=1);d=np.diff(pts,axis=1)[:,0]
        ordered=np.array([pts[s.argmin()],pts[d.argmin()],pts[s.argmax()],pts[d.argmax()]],dtype='float32')
        if len(np.unique(ordered,axis=0))<4:continue
        matrix=cv2.getPerspectiveTransform(ordered,np.array([[0,0],[255,0],[255,255],[0,255]],dtype='float32'))
        crop=cv2.warpPerspective(rgb,matrix,(256,256));b=crop[:,:,2].astype(float);r=crop[:,:,0].astype(float)
        if np.median(b-r)<3:continue
        return crop,ordered.tolist()
    return None,None
def load_bundle(detection_profile='balanced'):
    if detection_profile=='uav':
        from real_data_model import load_uav_bundle
        return load_uav_bundle()
    if detection_profile not in ['balanced','sensitive']:raise ValueError('Choose a supported detection profile.')
    run=ROOT/'runs/pilot_v2';selection=json.loads((run/'selection.json').read_text());name=selection['selectedModel'];threshold=next(r['threshold']for r in selection['candidates']if r['model']==name)
    checkpoint=run/name/'best.pt';profile='initial_pilot'
    adaptation=ROOT/'runs/adaptation_v1'
    if (adaptation/'results.json').exists():
        adapted=json.loads((adaptation/'results.json').read_text())
        if adapted['protocol']['selectedArchitecture']!=name or adapted['protocol']['fixedPixelThreshold']!=threshold:raise RuntimeError('Adaptation configuration differs from the selected architecture/threshold.')
        if adapted['selectedEpoch']>0:checkpoint=adaptation/'best.pt'
        profile='clean_negative_adaptation'if adapted['selectedEpoch']>0 else'baseline_retained_after_adaptation'
    input_size=128;pixel_classifier=None;photometric_weight=0.
    improvement=ROOT/'runs/improvement_v2/results.json'
    if improvement.exists():
        candidate=json.loads(improvement.read_text())
        if candidate.get('accepted'):
            checkpoint=ROOT/'runs/improvement_v2/selected.pt';input_size=candidate['selection']['inputSize'];profile='weak_positive_diffuse'
    pixel_run=ROOT/'runs/pixel_model_v1'
    if (pixel_run/'results.json').exists():
        candidate=json.loads((pixel_run/'results.json').read_text())
        if candidate.get('accepted'):
            import joblib
            pixel_classifier=joblib.load(pixel_run/'classifier.joblib');photometric_weight=candidate['selection']['photometricWeight'];threshold=candidate['selection']['threshold'];input_size=128
            checkpoint=run/name/'best.pt';profile='photometric_hybrid'if photometric_weight<1 else'photometric'
    screening=None;screen_run=ROOT/'runs/screening_v1';refinement=ROOT/'runs/refinement_v1/results.json'
    if (screen_run/'results.json').exists():
        screen=json.loads((screen_run/'results.json').read_text())
        if screen.get('accepted'):
            import joblib
            from screening_model import load_encoder
            screening={'encoder':load_encoder(),'classifier':joblib.load(screen_run/'classifier.joblib'),'threshold':screen['selection']['screeningThreshold']}
            with (screen_run/'classifier.joblib').open('rb')as f:screening['headSha256']=hashlib.file_digest(f,'sha256').hexdigest()
            with (ROOT/'.cache/mobilenetv4/model.safetensors').open('rb')as f:screening['encoderSha256']=hashlib.file_digest(f,'sha256').hexdigest()
            checkpoint=run/name/'best.pt';threshold=screen['selection']['pixelThreshold'];input_size=128;pixel_classifier=None;photometric_weight=0.;profile='screening_assisted'
            if detection_profile=='sensitive'and refinement.exists():
                candidate=json.loads(refinement.read_text())
                if candidate.get('accepted'):
                    photometric_weight=candidate['selection']['photometricWeight'];threshold=candidate['selection']['pixelThreshold']
                    if photometric_weight>0:pixel_classifier=joblib.load(ROOT/'runs/pixel_model_v1/classifier.joblib')
                    profile='screening_assisted_hybrid'
    coverage_run=ROOT/'runs/coverage_extension_v1/results.json'
    if detection_profile=='balanced'and screening is not None and coverage_run.exists():
        candidate=json.loads(coverage_run.read_text())
        if candidate.get('accepted'):
            import joblib
            photometric_weight=candidate['selection']['photometricWeight'];threshold=candidate['selection']['pixelThreshold'];profile='coverage_assisted'
            pixel_classifier=joblib.load(ROOT/'runs/coverage_extension_v1/classifier.joblib')if photometric_weight>0 else None
    if detection_profile=='sensitive'and profile!='screening_assisted_hybrid':raise ValueError('The sensitive profile is not available until validation is complete.')
    torch.set_num_threads(4);model=build(name,False);model.load_state_dict(torch.load(checkpoint,weights_only=True));model.eval();model.study_profile=profile;model.study_input_size=input_size;model.study_pixel_classifier=pixel_classifier;model.study_photometric_weight=photometric_weight;model.study_screening=screening;model.study_detection_profile=detection_profile
    model.study_pixel_classifier_path=ROOT/('runs/coverage_extension_v1/classifier.joblib'if profile=='coverage_assisted'else'runs/pixel_model_v1/classifier.joblib')
    with checkpoint.open('rb') as handle:sha=hashlib.file_digest(handle,'sha256').hexdigest()
    return model,name,threshold,sha

def infer_crop(crop,bundle):
    """One canonical native-mask prediction, shared by inference and diagnostics."""
    model,name,threshold,sha=bundle
    input_size=getattr(model,'study_input_size',128)
    x=np.asarray(Image.fromarray(crop).resize((input_size,input_size),Image.Resampling.BILINEAR)).astype('float32')/255
    x=(x-np.array([.485,.456,.406],dtype='float32'))/np.array([.229,.224,.225],dtype='float32')
    with torch.inference_mode():prob=model(torch.from_numpy(x.transpose(2,0,1).copy())[None]).sigmoid()[0,0].numpy()
    classifier=getattr(model,'study_pixel_classifier',None);weight=getattr(model,'study_photometric_weight',0.)
    if classifier is not None:
        from colour_model import probability
        optical=probability(crop,classifier);deep=np.asarray(Image.fromarray(prob).resize((optical.shape[1],optical.shape[0]),Image.Resampling.BILINEAR));prob=weight*optical+(1-weight)*deep
    prob=np.asarray(Image.fromarray(prob).resize((crop.shape[1],crop.shape[0]),Image.Resampling.BILINEAR));raw_mask=prob>=threshold;mask=raw_mask.copy();screening=getattr(model,'study_screening',None);screening_report=None
    if screening is not None:
        from screening_model import score
        dirty_score=score(crop,screening['encoder'],screening['classifier']);suppressed=dirty_score<screening['threshold']
        if suppressed:mask[:]=False
        screening_report={'dirtyScore':dirty_score,'threshold':screening['threshold'],'maskSuppressed':suppressed,'headSha256':screening['headSha256'],'encoderSha256':screening['encoderSha256'],'interpretation':'Image-level screening prediction. Not a reference mask or verified clean-glass measurement.'}
    return {'mask':mask,'rawMask':raw_mask,'screening':screening_report,'inputSize':input_size,'photometricWeight':weight,'pixelClassifier':classifier}

def stability_check(crop,bundle,base=None):
    """Orientation sensitivity, never a calibrated confidence interval."""
    base=base if base is not None else infer_crop(crop,bundle);reference=base['mask'];variants=[]
    transforms=[('identity',lambda a:a),('horizontal_flip',lambda a:a[:,::-1]),('vertical_flip',lambda a:a[::-1]),('rotation_180',lambda a:a[::-1,::-1])]
    for name,transform in transforms:
        result=base if name=='identity'else infer_crop(np.ascontiguousarray(transform(crop)),bundle);aligned=transform(result['mask']);union=int(np.logical_or(aligned,reference).sum());intersection=int(np.logical_and(aligned,reference).sum())
        variants.append({'transform':name,'coveragePct':100*float(aligned.mean()),'rawCoveragePct':100*float(result['rawMask'].mean()),'iouWithOriginal':intersection/union if union else 1.,'maskSuppressed':result['screening']['maskSuppressed']if result['screening']else None})
    coverages=[r['coveragePct']for r in variants];spread=max(coverages)-min(coverages);decisions={r['maskSuppressed']for r in variants};substantial=[r for r in variants if max(r['coveragePct'],coverages[0])>=.5];minimum=min((r['iouWithOriginal']for r in substantial),default=1.)
    disagreement=bool(base['screening']and base['screening']['maskSuppressed']and base['rawMask'].mean()>=.005);reasons=[]
    if spread>5:reasons.append('Coverage changes by more than 5 percentage points across orientations.')
    if len(decisions)>1:reasons.append('The clean/dirty screening decision changes across orientations.')
    if minimum<.5:reasons.append('Predicted stain locations change substantially across orientations.')
    if disagreement:reasons.append('Image screening suppresses a substantial raw dense prediction.')
    return {'status':'review'if reasons else'stable_under_tested_transforms','reviewRecommended':bool(reasons),'reasons':reasons,'transformationRangePct':[min(coverages),max(coverages)],'spreadPP':spread,'minimumSubstantialMaskIoU':minimum,'variants':variants,'interpretation':'Consistency check on four orientations of the same assessed region. Not a confidence interval, error bar, or validation of the true stain area. Stable predictions can all be wrong; the reported primary percentage remains the identity prediction.'}

def predict_image(path,dest,panel_crop=False,cleaning_threshold=10.,bundle=None,*,mode=None,corners=None,check_stability=False):
    if not 0<=cleaning_threshold<=100:raise ValueError('Threshold must be 0..100.')
    path=Path(path);dest=Path(dest);rgb=np.asarray(ImageOps.exif_transpose(Image.open(path)).convert('RGB'));dest.mkdir(parents=True,exist_ok=True)
    if float(np.std(rgb.astype('float32'),axis=(0,1)).mean())<1.:
        report={'status':'abstained','reason':'This image has no usable surface detail. Please upload a clear panel photograph.','manualAnnotationRequired':False};(dest/'prediction.json').write_text(json.dumps(report,indent=2));return report
    selected_mode=mode or ('crop'if panel_crop else'auto');geometry=None
    if selected_mode=='four_points':
        if corners is None:raise ValueError('Select four panel corners before analysing.')
        crop,geometry=rectify(rgb,corners,True);panel_corners=geometry['cornersPixels']
    elif selected_mode in ['image','crop']:crop=rgb;panel_corners=None
    elif selected_mode=='auto':
        crop,panel_corners=automatic_crop(rgb)
        if crop is not None:
            crop,geometry=rectify(rgb,panel_corners,False)
            geometry['assumption']='Heuristic panel corners; physical glass boundaries and area accuracy are not independently validated. '+geometry['assumption']
    else:raise ValueError('Unknown assessment mode.')
    if crop is None:
        report={'status':'abstained','reason':'Automatic panel-region estimate failed. No coverage or cleaning decision returned.','manualAnnotationRequired':False}
        (dest/'prediction.json').write_text(json.dumps(report,indent=2));return report
    bundle=bundle if bundle is not None else load_bundle();model,name,threshold,sha=bundle;inference=infer_crop(crop,bundle)
    mask=inference['mask'];raw_mask=inference['rawMask'];screening_report=inference['screening'];classifier=inference['pixelClassifier'];input_size=inference['inputSize'];weight=inference['photometricWeight'];coverage=100*float(mask.mean())
    overlay=crop.copy();overlay[mask]=(.5*overlay[mask]+.5*np.array([245,85,55])).astype('uint8')
    Image.fromarray(rgb).save(dest/'input.png');Image.fromarray(crop).save(dest/'panel.png');Image.fromarray(raw_mask.astype('uint8')*255).save(dest/'raw-mask.png');Image.fromarray(mask.astype('uint8')*255).save(dest/'mask.png');Image.fromarray(overlay).save(dest/'overlay.png')
    source_mask=project_mask(mask,geometry,(rgb.shape[1],rgb.shape[0]))if geometry else mask
    source_overlay=rgb.copy();source_overlay[source_mask]=(.5*source_overlay[source_mask]+.5*np.array([245,85,55])).astype('uint8');Image.fromarray(source_overlay).save(dest/'source-overlay.png')
    report={'status':'experimental_prediction','model':name,'profile':getattr(model,'study_profile','initial_pilot'),'modelSha256':sha,'pixelThreshold':threshold,
      'coveragePct':coverage,'rawCoveragePct':100*float(raw_mask.mean()),'screeningDisagreement':bool(screening_report and screening_report['maskSuppressed']and raw_mask.mean()>=.005),'detectionProfile':getattr(model,'study_detection_profile','balanced'),'assessmentMode':selected_mode,'stainPixels':int(mask.sum()),'assessedPixels':int(mask.size),'assessedSize':[crop.shape[1],crop.shape[0]],'originalSize':[rgb.shape[1],rgb.shape[0]],
      'coverageBasis':('Automatically estimated planar crop; geometry/whole-glass accuracy not independently validated'if selected_mode=='auto'else'Fraction of the perspective-rectified selected panel region; valid as a planar area ratio only under the recorded geometry assumptions'if geometry else'Entire uploaded image pixel fraction'if selected_mode=='image'else'Supplied cropped-image fraction'),
      'geometry':geometry,'panelCorners':panel_corners,'inferenceInputSize':input_size,'photometricWeight':weight,'screening':screening_report,'visibleStainDetectedAtHalfPercent':coverage>=.5,
      'inspectionPolicy':{'thresholdPct':cleaning_threshold,'flagForCleaningReview':coverage>=cleaning_threshold,'interpretation':'Illustrative visual threshold only, not verified cleaning need or power loss.'},
      'limits':'Validation is limited to the reported datasets and framing; uncertainty calibration, robust full-scene panel extraction and arbitrary-image accuracy remain unresolved.'}
    if hasattr(model,'study_scope'):report['trainingScope']=model.study_scope;report['validationSelection']=model.study_validation_selection
    if classifier is not None:
        with getattr(model,'study_pixel_classifier_path',ROOT/'runs/pixel_model_v1/classifier.joblib').open('rb')as f:report['pixelClassifierSha256']=hashlib.file_digest(f,'sha256').hexdigest()
    signature={k:report.get(k)for k in ['modelSha256','pixelThreshold','inferenceInputSize','photometricWeight','pixelClassifierSha256','profile']}
    if screening_report:signature['screening']={k:screening_report[k]for k in ['headSha256','encoderSha256','threshold']}
    report['profileFingerprint']=hashlib.sha256(json.dumps(signature,sort_keys=True).encode()).hexdigest()
    # Preserve coveragePct as the forced-rule mask count for historical scoring,
    # but never present a suppressed disputed mask as a verified 0% measurement.
    report['reportingPolicyVersion']=2
    report['coverageReportable']=not report['screeningDisagreement']
    report['reportableCoveragePct']=coverage if report['coverageReportable']else None
    report['coverageReportingStatus']='estimate'if report['coverageReportable']else'withheld_due_to_model_disagreement'
    if not report['coverageReportable']:
        report['inspectionPolicy']['flagForCleaningReview']=None
        report['inspectionPolicy']['interpretation']='No threshold decision issued: image screening and dense segmentation disagree. The gated zero is retained only as an internal forced-rule count, not a reportable stain percentage.'
    if check_stability:report['stability']=stability_check(crop,bundle,inference)
    (dest/'prediction.json').write_text(json.dumps(report,indent=2));return report

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--image',required=True);parser.add_argument('--out',default='runs/prediction');parser.add_argument('--panel-crop',action='store_true',help='Legacy alias for --mode crop.');parser.add_argument('--mode',choices=['image','four_points','crop','auto'],default='image');parser.add_argument('--corners',help='Four normalized [x,y] pairs as JSON, required for four_points.');parser.add_argument('--profile',choices=['balanced','sensitive','uav'],default='balanced');parser.add_argument('--cleaning-threshold',type=float,default=10.);parser.add_argument('--check-stability',action='store_true');args=parser.parse_args()
    corners=json.loads(args.corners)if args.corners else None
    print(json.dumps(predict_image(args.image,ROOT/args.out,args.panel_crop,args.cleaning_threshold,load_bundle(args.profile),mode='crop'if args.panel_crop else args.mode,corners=corners,check_stability=args.check_stability),indent=2))
if __name__=='__main__':main()
